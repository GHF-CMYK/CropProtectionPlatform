from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import uuid
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Deque, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from ..core.config import get_settings, resolve_training_python
from ..core.errors import AppError, BadRequest, Forbidden, NotFound
from ..core.ids import ulid
from ..db.models import ModelAsset, User
from ..db.repositories.models import AppSettingRepository, ModelAssetRepository
from ..db.repositories.users import UserRepository
from ..schemas.models import ModelTrainData, ModelTrainTaskData
from . import dataset_service, model_registry_service
from .runtime import clear_inference_cache, get_inference_service
from .storage import asset_paths, dataset_store

TRAIN_PROGRESS_PREFIX = "__TRAIN_PROGRESS__"

TRAINING_TASKS: Dict[str, Dict[str, object]] = {}
TRAINING_TASKS_LOCK = threading.Lock()
ACTIVE_TRAINING_TASK_ID: Optional[str] = None


def current_timestamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _safe_model_stem(name: Optional[str], fallback: str) -> str:
    raw = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name or "").strip())
    raw = re.sub(r"\.onnx$", "", raw, flags=re.IGNORECASE).strip("._")
    if raw:
        return raw
    fallback_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", fallback).strip("._")
    return fallback_stem or "trained_model"


def _unique_model_name(db: Session, stem: str) -> str:
    repo = ModelAssetRepository(db)
    candidate = f"{stem}.onnx"
    index = 1
    while repo.get_by_name(candidate) is not None:
        index += 1
        candidate = f"{stem}-{index}.onnx"
    return candidate


# --------------------------------------------------------------------------- #
# task registry (in-memory, same semantics as legacy)
# --------------------------------------------------------------------------- #
def set_train_task_state(task_id: str, **changes: object) -> None:
    with TRAINING_TASKS_LOCK:
        task = TRAINING_TASKS.get(task_id)
        if not task:
            return
        timestamp = current_timestamp()
        changes.setdefault("updated_at", timestamp)
        next_status = str(changes.get("status") or task.get("status") or "")
        if next_status == "running" and not task.get("started_at") and "started_at" not in changes:
            changes["started_at"] = timestamp
        task.update(changes)


def ensure_no_active_training_task() -> None:
    global ACTIVE_TRAINING_TASK_ID
    with TRAINING_TASKS_LOCK:
        if not ACTIVE_TRAINING_TASK_ID:
            return
        task = TRAINING_TASKS.get(ACTIVE_TRAINING_TASK_ID)
        if task and str(task.get("status") or "") in {"queued", "running"}:
            dataset_name = str(task.get("dataset_name") or "当前数据集")
            raise AppError(
                f"已有训练任务正在执行：{dataset_name}（task_id={ACTIVE_TRAINING_TASK_ID}）。"
                "请等待当前训练完成后再试。",
                status_code=409,
            )
        ACTIVE_TRAINING_TASK_ID = None


def _parse_timestamp(value: object) -> Optional[datetime]:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.astimezone()


def estimate_task_timing(task: Dict[str, object]) -> Tuple[Optional[int], Optional[str]]:
    status = str(task.get("status") or "")
    if status == "completed":
        return 0, str(task.get("updated_at") or "") or current_timestamp()
    if status != "running":
        return None, None

    progress = max(0.0, min(float(task.get("progress") or 0.0), 1.0))
    current_epoch = int(task["current_epoch"]) if task.get("current_epoch") is not None else None
    started_at = _parse_timestamp(task.get("started_at"))
    updated_at = _parse_timestamp(task.get("updated_at")) or datetime.now().astimezone()
    if not started_at or progress <= 0.0 or progress >= 1.0:
        return None, None
    if current_epoch is not None and current_epoch <= 0:
        return None, None

    elapsed = max(1.0, (updated_at - started_at).total_seconds())
    eta_seconds = max(0, int(round(elapsed * (1.0 - progress) / progress)))
    finish_at = (updated_at + timedelta(seconds=eta_seconds)).isoformat(timespec="seconds")
    return eta_seconds, finish_at


def build_train_task_data(task: Dict[str, object]) -> ModelTrainTaskData:
    result = task.get("result")
    if isinstance(result, dict):
        result = ModelTrainData(**result)
    eta_seconds, estimated_finish_at = estimate_task_timing(task)
    return ModelTrainTaskData(
        task_id=str(task.get("task_id") or ""),
        dataset_name=str(task.get("dataset_name") or ""),
        status=str(task.get("status") or "queued"),
        progress=max(0.0, min(float(task.get("progress") or 0.0), 1.0)),
        stage=str(task.get("stage") or "queued"),
        message=str(task.get("message") or ""),
        current_epoch=int(task["current_epoch"]) if task.get("current_epoch") is not None else None,
        total_epochs=int(task["total_epochs"]) if task.get("total_epochs") is not None else None,
        created_at=str(task.get("created_at")) if task.get("created_at") else None,
        started_at=str(task.get("started_at")) if task.get("started_at") else None,
        updated_at=str(task.get("updated_at")) if task.get("updated_at") else None,
        eta_seconds=eta_seconds,
        estimated_finish_at=estimated_finish_at,
        error=str(task.get("error")) if task.get("error") else None,
        result=result if isinstance(result, ModelTrainData) else None,
    )


def get_train_task_data(task_id: str, user: User) -> ModelTrainTaskData:
    with TRAINING_TASKS_LOCK:
        task = TRAINING_TASKS.get(task_id)
        if not task:
            raise NotFound(f"训练任务不存在：{task_id}")
        if user.role != "admin" and int(task.get("owner_user_id") or -1) != int(user.id):
            raise Forbidden("你没有权限查看这个训练任务。")
        snapshot = dict(task)
    return build_train_task_data(snapshot)


# --------------------------------------------------------------------------- #
# training execution
# --------------------------------------------------------------------------- #
def run_training_command(
    python_executable: str,
    command: List[str],
    progress_callback: Optional[Callable[[Dict[str, object]], None]] = None,
) -> None:
    settings = get_settings()
    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")

    if settings.training_env_check:
        try:
            check = subprocess.run(
                [python_executable, "-c", "import onnx, torch, ultralytics"],
                capture_output=True,
                text=True,
                timeout=15,
                env=env,
            )
        except Exception as exc:
            raise AppError(f"训练环境检查失败：{exc}", status_code=500) from exc
        if check.returncode != 0:
            raise AppError(
                f"训练环境检查失败：{check.stderr.strip() or '无法导入 ultralytics/torch/onnx'}",
                status_code=500,
            )

    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
        cwd=str(settings.base_dir),
    )
    tail: Deque[str] = deque(maxlen=40)
    try:
        if process.stdout is not None:
            for raw_line in process.stdout:
                line = raw_line.strip()
                if not line:
                    continue
                tail.append(line)
                if progress_callback and line.startswith(TRAIN_PROGRESS_PREFIX):
                    try:
                        payload = json.loads(line[len(TRAIN_PROGRESS_PREFIX):])
                    except ValueError:
                        continue
                    if isinstance(payload, dict):
                        progress_callback(payload)
    finally:
        if process.stdout is not None:
            process.stdout.close()

    return_code = process.wait()
    if return_code != 0:
        detail = "\n".join(tail).strip() or "模型训练失败，请查看后端日志。"
        if "Can not load face" in detail or "unknown file format" in detail:
            detail = "训练完成后的指标绘图失败，已关闭训练绘图后请重新启动训练。"
        raise AppError(detail, status_code=500)


def ensure_training_split(
    db: Session,
    dataset_name: str,
    user: User,
    train_ratio: float,
    seed: int,
) -> Tuple[str, List[str], Dict[str, Path], int, int, Optional[Path]]:
    key, classes, layout = dataset_service.load_classes(db, dataset_name, user)
    dataset = dataset_service.get_dataset(db, key)
    owner = None
    if dataset is not None:
        owner = UserRepository(db).get(dataset.owner_id)
    writable = dataset_service.can_write(user, dataset, owner)
    if writable:
        dataset_store.ensure_structure(key, classes)

    raw_pairs = dataset_store.seed_raw_if_needed(layout)
    if not raw_pairs:
        raise BadRequest(f"数据集“{key}”没有可用于训练的源图片。")

    train_pairs = dataset_store.collect_pairs(layout["images_train"], layout["labels_train"])
    val_pairs = dataset_store.collect_pairs(layout["images_val"], layout["labels_val"])
    if train_pairs and val_pairs:
        return key, classes, layout, len(train_pairs), len(val_pairs), None

    source_pairs = raw_pairs if raw_pairs else (train_pairs + val_pairs)
    if writable:
        train_count, val_count = dataset_store.write_train_val_pairs(
            source_pairs,
            layout,
            train_ratio=train_ratio,
            seed=seed,
            duplicate_single_to_val=True,
        )
        return key, classes, layout, train_count, val_count, None

    temp_root = Path(tempfile.mkdtemp(prefix=f"train_{key}_"))
    _, temp_layout = dataset_store.ensure_structure_at(key, temp_root / key, classes)
    train_count, val_count = dataset_store.write_train_val_pairs(
        source_pairs,
        temp_layout,
        train_ratio=train_ratio,
        seed=seed,
        duplicate_single_to_val=True,
    )
    return key, classes, temp_layout, train_count, val_count, temp_root


def _read_training_metrics(run_dir: Path) -> Dict[str, Optional[float]]:
    empty = {"precision": None, "recall": None, "map50": None, "map50_95": None}
    results_path = run_dir / "results.csv"
    if not results_path.exists():
        return empty
    try:
        with results_path.open("r", encoding="utf-8", newline="") as handle:
            rows = [row for row in csv.DictReader(handle) if row]
    except Exception:
        return empty
    if not rows:
        return empty

    def parse(value: object) -> Optional[float]:
        if value in (None, ""):
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    last = rows[-1]
    return {
        "precision": parse(last.get("metrics/precision(B)")),
        "recall": parse(last.get("metrics/recall(B)")),
        "map50": parse(last.get("metrics/mAP50(B)")),
        "map50_95": parse(last.get("metrics/mAP50-95(B)")),
    }


def _build_quality_advice(metrics: Dict[str, Optional[float]]) -> Tuple[str, List[str]]:
    map50 = metrics.get("map50")
    map50_95 = metrics.get("map50_95")
    precision = metrics.get("precision")
    recall = metrics.get("recall")

    if map50 is None:
        return (
            "训练已完成，但暂时没有读到可用的验证指标，建议先用几张真实图片做预测验证。",
            [
                "确认训练运行目录下已生成 results.csv，并检查验证集是否正常参与训练。",
                "优先用几张未参与训练的真实图片做预测，观察检测框和类别是否稳定。",
            ],
        )

    if map50 >= 0.9:
        summary = "当前模型的 mAP50 很高，整体检测效果已经比较理想。"
        advice = [
            "可以先用几张真实业务图片做抽检，确认没有明显过拟合。",
            "如果线上场景复杂，可继续补充边缘样本后再做一次训练对比。",
        ]
    elif map50 >= 0.75:
        summary = "当前模型的 mAP50 表现较好，已经具备较强可用性。"
        advice = [
            "建议增加一些复杂背景、遮挡或低光照图片，进一步提升泛化能力。",
            "如果误检偏多，优先检查标签质量和相似类别是否容易混淆。",
        ]
    elif map50 >= 0.5:
        summary = "当前模型有一定识别能力，但还有明显提升空间。"
        advice = [
            "优先补充更多高质量标注样本，尤其是容易误判的类别。",
            "可以尝试增加训练轮数，或提升输入尺寸后再训练一轮对比。",
        ]
    else:
        summary = "当前模型的 mAP50 偏低，暂时不建议直接投入正式使用。"
        advice = [
            "先检查数据集标注是否准确、类别是否均衡，以及训练/验证集划分是否合理。",
            "建议补充样本数量、清理错误标签，并在更高 imgsz 或更多 epochs 下重新训练。",
        ]

    if precision is not None and recall is not None and precision - recall > 0.15:
        advice.append("当前 precision 明显高于 recall，说明漏检可能偏多，建议补充更多目标形态样本。")
    elif precision is not None and recall is not None and recall - precision > 0.15:
        advice.append("当前 recall 明显高于 precision，说明误检可能偏多，建议进一步清理标签并提高样本区分度。")

    if map50_95 is not None and map50 is not None and (map50 - map50_95) > 0.25:
        advice.append("mAP50 与 mAP50-95 差距较大，说明框定位精度还有提升空间，可尝试提高输入尺寸或优化标注框。")

    return summary, advice


def train_model_and_export(
    db: Session,
    user: User,
    dataset_name: str,
    base_model: str,
    requested_model_name: Optional[str],
    epochs: int,
    imgsz: int,
    train_ratio: float,
    progress_callback: Optional[Callable[[Dict[str, object]], None]] = None,
) -> ModelTrainData:
    settings = get_settings()
    key, classes, layout, train_count, val_count, temp_root = ensure_training_split(
        db, dataset_name, user, train_ratio=train_ratio, seed=settings.augment_seed
    )

    train_script = settings.train_script_path
    if not train_script.exists():
        raise AppError(f"训练脚本不存在：{train_script}", status_code=500)

    models_dir = settings.models_dir
    models_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    stem = _safe_model_stem(requested_model_name, f"{key}_{stamp}")
    model_name = _unique_model_name(db, stem)
    final_stem = Path(model_name).stem
    directory = asset_paths.new_asset_dir(models_dir)
    onnx_path = directory / f"{final_stem}.onnx"
    labels_path = directory / f"{final_stem}.labels.json"
    meta_path = directory / f"{final_stem}.meta.json"

    training_runs_dir = settings.training_runs_dir
    training_runs_dir.mkdir(parents=True, exist_ok=True)
    run_name = f"{final_stem}_run"

    python_executable = settings.training_python_path or resolve_training_python(settings)
    command = [
        python_executable,
        str(train_script),
        "--dataset", str(layout["dataset_dir"] / "dataset.yaml"),
        "--classes-file", str(layout["dataset_dir"] / "classes.txt"),
        "--dataset-name", key,
        "--base-model", base_model,
        "--epochs", str(epochs),
        "--imgsz", str(imgsz),
        "--workers", str(settings.training_workers),
        "--patience", str(settings.training_patience),
        "--project", str(training_runs_dir),
        "--name", run_name,
        "--output-model", str(onnx_path),
        "--labels-output", str(labels_path),
        "--metadata-output", str(meta_path),
    ]
    if settings.training_device.strip():
        command.extend(["--device", settings.training_device.strip()])

    try:
        run_training_command(python_executable, command, progress_callback=progress_callback)

        if not onnx_path.exists() or onnx_path.stat().st_size == 0:
            raise AppError(f"训练已结束，但没有生成 ONNX 文件：{onnx_path}", status_code=500)

        if not labels_path.exists():
            labels_path.write_text(json.dumps(classes, ensure_ascii=False, indent=2), encoding="utf-8")

        metadata: Dict[str, object] = {}
        if meta_path.exists():
            try:
                loaded = json.loads(meta_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    metadata = loaded
            except ValueError:
                metadata = {}

        run_dir = Path(str(metadata.get("run_dir") or (training_runs_dir / run_name)))
        metrics = _read_training_metrics(run_dir)
        summary, advice = _build_quality_advice(metrics)

        asset = ModelAsset(
            id=ulid(),
            name=model_name,
            display_name=final_stem,
            owner_id=user.id,
            visibility="public" if user.role == "admin" else "private",
            source="training",
            storage_dir=str(directory),
            onnx_filename=onnx_path.name,
            labels_filename=labels_path.name,
            meta_filename=meta_path.name,
            size_bytes=onnx_path.stat().st_size,
        )
        ModelAssetRepository(db).add(asset)
        db.commit()

        if user.role == "admin":
            AppSettingRepository(db).set(model_registry_service.PLATFORM_DEFAULT_KEY, asset.id)

        try:
            get_inference_service().ensure_model_ready(model_name)
        except RuntimeError as exc:
            raise AppError(str(exc), status_code=500) from exc

        available_models = model_registry_service.build_models_data(db, user).available_models
        return ModelTrainData(
            dataset_name=key,
            model_name=model_name,
            base_model=base_model,
            epochs=epochs,
            imgsz=imgsz,
            train_count=train_count,
            val_count=val_count,
            classes=classes,
            onnx_path=str(onnx_path),
            labels_path=str(labels_path),
            run_dir=str(run_dir),
            precision=metrics.get("precision"),
            recall=metrics.get("recall"),
            map50=metrics.get("map50"),
            map50_95=metrics.get("map50_95"),
            training_summary=summary,
            training_advice=advice,
            current_model=model_name,
            available_models=available_models,
        )
    finally:
        if temp_root:
            shutil.rmtree(temp_root, ignore_errors=True)


def start_training_task(
    db: Session,
    user: User,
    dataset_name: str,
    base_model: str,
    requested_model_name: Optional[str],
    epochs: int,
    imgsz: int,
    train_ratio: float,
) -> ModelTrainTaskData:
    global ACTIVE_TRAINING_TASK_ID

    ensure_no_active_training_task()
    key = dataset_service.ensure_access(db, dataset_name, user, allow_auto_create=False)
    task_id = uuid.uuid4().hex
    created_at = current_timestamp()
    state: Dict[str, object] = {
        "task_id": task_id,
        "dataset_name": key,
        "status": "queued",
        "progress": 0.0,
        "stage": "queued",
        "message": "训练任务已创建，等待启动。",
        "current_epoch": 0,
        "total_epochs": max(1, int(epochs)),
        "created_at": created_at,
        "started_at": None,
        "updated_at": created_at,
        "error": None,
        "result": None,
        "owner_user_id": int(user.id),
        "owner_username": str(user.username),
    }
    with TRAINING_TASKS_LOCK:
        TRAINING_TASKS[task_id] = state
        ACTIVE_TRAINING_TASK_ID = task_id

    user_id = int(user.id)
    username = str(user.username)

    def handle_progress(payload: Dict[str, object]) -> None:
        progress_value = payload.get("progress")
        current_epoch = payload.get("current_epoch")
        total_epochs_payload = payload.get("total_epochs")
        set_train_task_state(
            task_id,
            status="running",
            progress=max(0.0, min(float(progress_value or 0.0), 1.0)),
            stage=str(payload.get("stage") or "training"),
            message=str(payload.get("message") or "训练进行中。"),
            current_epoch=int(current_epoch) if current_epoch is not None else None,
            total_epochs=(
                int(total_epochs_payload) if total_epochs_payload is not None else max(1, int(epochs))
            ),
            error=None,
        )

    def worker() -> None:
        global ACTIVE_TRAINING_TASK_ID
        from ..db.session import get_session_factory

        worker_db = get_session_factory()()
        try:
            worker_user = UserRepository(worker_db).get(user_id)
            if worker_user is None:
                set_train_task_state(
                    task_id,
                    status="failed",
                    stage="failed",
                    message="用户不存在。",
                    error="用户不存在。",
                )
                return
            set_train_task_state(
                task_id,
                status="running",
                message="正在准备训练数据和运行环境。",
                stage="preparing",
                current_epoch=0,
                total_epochs=max(1, int(epochs)),
                error=None,
            )
            result = train_model_and_export(
                worker_db,
                worker_user,
                key,
                base_model,
                requested_model_name,
                epochs,
                imgsz,
                train_ratio,
                progress_callback=handle_progress,
            )
            set_train_task_state(
                task_id,
                status="completed",
                message=f"数据集 {result.dataset_name} 训练完成，模型已导出。",
                stage="completed",
                current_epoch=result.epochs,
                total_epochs=result.epochs,
                error=None,
                result=result.model_dump(),
            )
        except AppError as exc:
            set_train_task_state(
                task_id, status="failed", stage="failed", message=exc.message, error=exc.message
            )
        except Exception as exc:  # noqa: BLE001 - task boundary
            detail = str(exc) or "模型训练失败"
            set_train_task_state(
                task_id, status="failed", stage="failed", message=detail, error=detail
            )
        finally:
            worker_db.close()
            with TRAINING_TASKS_LOCK:
                if ACTIVE_TRAINING_TASK_ID == task_id:
                    ACTIVE_TRAINING_TASK_ID = None

    threading.Thread(target=worker, name=f"train-task-{task_id}", daemon=True).start()
    return build_train_task_data(dict(state))


def sync_train(
    db: Session,
    user: User,
    payload,
) -> ModelTrainData:
    settings = get_settings()
    dataset_name = payload.dataset_name
    base_model = (payload.base_model or settings.training_base_model).strip()
    model_name = (payload.model_name or "").strip() or None
    epochs = payload.epochs if payload.epochs is not None else settings.training_epochs
    imgsz = payload.imgsz if payload.imgsz is not None else settings.training_imgsz
    train_ratio = (
        payload.train_ratio if payload.train_ratio is not None else settings.augment_train_ratio
    )

    if not str(dataset_name or "").strip():
        raise BadRequest("训练时必须填写数据集名称。")
    if not base_model:
        raise BadRequest("训练时必须选择基础模型。")
    if epochs < 1:
        raise BadRequest("训练轮数至少要为 1。")
    if imgsz < 32:
        raise BadRequest("训练图片尺寸至少要为 32。")
    if not 0.1 <= train_ratio <= 0.95:
        raise BadRequest("训练集比例必须在 0.1 到 0.95 之间。")

    return train_model_and_export(
        db, user, dataset_name, base_model, model_name, epochs, imgsz, train_ratio
    )
