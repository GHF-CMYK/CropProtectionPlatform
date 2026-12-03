"""Central configuration.

Environment variable names are preserved from the legacy backend so existing
deployments keep working. Settings are resolved lazily through
`get_settings()` instead of at import time.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import List
from urllib.parse import quote

try:  # optional during very early bootstrap
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


BASE_DIR = Path(__file__).resolve().parents[2]  # backend/
PROJECT_ROOT = BASE_DIR.parent

DEFAULT_ALLOWED_ORIGINS = (
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "http://127.0.0.1:5173",
    "http://localhost:5173",
)


def _load_env_files() -> None:
    if load_dotenv is None:
        return
    for path in (PROJECT_ROOT / ".env", BASE_DIR / ".env"):
        if path.exists():
            load_dotenv(path, override=False)


def _str(name: str, default: str = "") -> str:
    return str(os.getenv(name, default) or default).strip()


def _int(name: str, default: int) -> int:
    raw = _str(name, str(default))
    try:
        return int(raw)
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    raw = _str(name, str(default))
    try:
        return float(raw)
    except ValueError:
        return default


def _bool(name: str, default: bool = False) -> bool:
    raw = _str(name, "")
    if not raw:
        return default
    return raw.lower() in {"1", "true", "yes", "on"}


def _path(name: str, default: str) -> Path:
    value = _str(name, default)
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = BASE_DIR / path
    return path.resolve()


def _database_url() -> str:
    """Resolve the main application database URL.

    `DATABASE_URL` wins when set; otherwise build a MySQL URL from the
    individual `MYSQL_*` variables so passwords with special characters do
    not need manual percent-encoding.
    """
    explicit = _str("DATABASE_URL", "")
    if explicit:
        return explicit
    host = _str("MYSQL_HOST", "127.0.0.1")
    port = _int("MYSQL_PORT", 3306)
    user = quote(_str("MYSQL_USER", "root"), safe="")
    password = quote(_str("MYSQL_PASSWORD", ""), safe="")
    database = quote(_str("MYSQL_DATABASE", "plant"), safe="")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}?charset=utf8mb4"


def _origins(name: str) -> List[str]:
    raw = _str(name, "")
    if not raw:
        return list(DEFAULT_ALLOWED_ORIGINS)
    items: List[str] = []
    for chunk in raw.split(","):
        origin = chunk.strip()
        if origin and origin not in items:
            items.append(origin)
    return items or list(DEFAULT_ALLOWED_ORIGINS)


@dataclass(frozen=True)
class Settings:
    base_dir: Path
    project_root: Path

    app_env: str
    api_title: str
    api_version: str
    api_host: str
    api_port: int
    allowed_origins: List[str]

    database_url: str
    database_connect_timeout: int
    # SQLite paths are only used by the one-off legacy import commands.
    auth_db_path: Path
    legacy_auth_db_path: Path
    knowledge_db_path: Path
    auto_legacy_migrate: bool
    auth_session_hours: int
    password_min_length: int
    login_rate_limit_per_minute: int

    bootstrap_admin_username: str
    bootstrap_admin_password: str
    bootstrap_user_username: str
    bootstrap_user_password: str
    allow_insecure_default_users: bool

    models_dir: Path
    default_model_name: str
    class_names_path: Path
    model_input_width: int
    model_input_height: int
    top_k: int
    confidence_threshold: float
    iou_threshold: float

    annotation_datasets_root: Path
    default_annotation_dataset_name: str

    augment_script_path: Path
    augmentation_algorithms_dir: Path
    active_augmentation_script_record: Path
    augment_copies: int
    augment_train_ratio: float
    augment_seed: int
    allow_script_upload: bool

    train_script_path: Path
    training_runs_dir: Path
    training_python_path: str
    training_base_model: str
    training_epochs: int
    training_imgsz: int
    training_workers: int
    training_patience: int
    training_device: str
    training_env_check: bool

    ai_api_url: str
    ai_api_base_url: str
    ai_api_chat_path: str
    ai_api_key: str
    ai_api_model: str
    ai_api_timeout: int
    ai_api_max_image_bytes: int
    ai_api_image_detail: str

    max_upload_bytes: int
    max_zip_members: int
    max_zip_uncompressed_bytes: int

    logs_dir: Path
    jobs_poll_interval: float
    training_job_timeout_seconds: int
    augmentation_job_timeout_seconds: int
    augmentation_sync_timeout_seconds: int


def _build_settings() -> Settings:
    _load_env_files()
    auth_db_path = _path("AUTH_DB_PATH", "plant_auth.db")
    return Settings(
        base_dir=BASE_DIR,
        project_root=PROJECT_ROOT,
        app_env=_str("APP_ENV", "development"),
        api_title=_str("API_TITLE", "Plant Disease Detection API"),
        api_version=_str("API_VERSION", "1.0.0"),
        api_host=_str("API_HOST", "127.0.0.1"),
        api_port=_int("API_PORT", 7800),
        allowed_origins=_origins("ALLOWED_ORIGINS"),
        database_url=_database_url(),
        database_connect_timeout=_int("DATABASE_CONNECT_TIMEOUT", 30),
        auth_db_path=auth_db_path,
        legacy_auth_db_path=_path("LEGACY_AUTH_DB_PATH", str(auth_db_path)),
        knowledge_db_path=_path("KNOWLEDGE_DB_PATH", "data/knowledge_base.db"),
        auto_legacy_migrate=_bool("AUTO_LEGACY_MIGRATE", True),
        auth_session_hours=_int("AUTH_SESSION_HOURS", 168),
        password_min_length=_int("PASSWORD_MIN_LENGTH", 4),
        login_rate_limit_per_minute=_int("LOGIN_RATE_LIMIT_PER_MINUTE", 0),
        bootstrap_admin_username=_str("BOOTSTRAP_ADMIN_USERNAME", "root"),
        bootstrap_admin_password=_str("BOOTSTRAP_ADMIN_PASSWORD", ""),
        bootstrap_user_username=_str("BOOTSTRAP_USER_USERNAME", "root_user"),
        bootstrap_user_password=_str("BOOTSTRAP_USER_PASSWORD", ""),
        allow_insecure_default_users=_bool("ALLOW_INSECURE_DEFAULT_USERS", False),
        models_dir=_path("MODELS_DIR", "models"),
        default_model_name=_str("DEFAULT_MODEL_NAME", "best.onnx"),
        class_names_path=_path("CLASS_NAMES_PATH", "class_names.json"),
        model_input_width=_int("MODEL_INPUT_WIDTH", 640),
        model_input_height=_int("MODEL_INPUT_HEIGHT", 640),
        top_k=_int("TOP_K", 3),
        confidence_threshold=_float("CONFIDENCE_THRESHOLD", 0.10),
        iou_threshold=_float("IOU_THRESHOLD", 0.45),
        annotation_datasets_root=_path("ANNOTATION_DATASETS_ROOT", "annotation_datasets"),
        default_annotation_dataset_name=_str("DEFAULT_ANNOTATION_DATASET_NAME", "default"),
        augment_script_path=_path("AUGMENT_SCRIPT_PATH", "augment_yolo.py"),
        augmentation_algorithms_dir=_path("AUGMENTATION_ALGORITHMS_DIR", "augmentation_algorithms"),
        active_augmentation_script_record=_path(
            "ACTIVE_AUGMENTATION_SCRIPT_RECORD", "data/active_augmentation_script.txt"
        ),
        augment_copies=_int("AUGMENT_COPIES", 3),
        augment_train_ratio=_float("AUGMENT_TRAIN_RATIO", 0.8),
        augment_seed=_int("AUGMENT_SEED", 42),
        allow_script_upload=_bool("ALLOW_SCRIPT_UPLOAD", True),
        train_script_path=_path("TRAIN_SCRIPT_PATH", "train_yolo.py"),
        training_runs_dir=_path("TRAINING_RUNS_DIR", "training_runs"),
        training_python_path=_str("TRAINING_PYTHON_PATH", ""),
        training_base_model=_str("TRAINING_BASE_MODEL", "yolov8n.pt"),
        training_epochs=_int("TRAINING_EPOCHS", 30),
        training_imgsz=_int("TRAINING_IMGSZ", 640),
        training_workers=_int("TRAINING_WORKERS", 0),
        training_patience=_int("TRAINING_PATIENCE", 20),
        training_device=_str("TRAINING_DEVICE", ""),
        training_env_check=_bool("TRAINING_ENV_CHECK", True),
        ai_api_url=_str("AI_API_URL", ""),
        ai_api_base_url=_str("AI_API_BASE_URL", ""),
        ai_api_chat_path=_str("AI_API_CHAT_PATH", "/v1/chat/completions"),
        ai_api_key=_str("AI_API_KEY", ""),
        ai_api_model=_str("AI_API_MODEL", ""),
        ai_api_timeout=_int("AI_API_TIMEOUT", 25),
        ai_api_max_image_bytes=_int("AI_API_MAX_IMAGE_BYTES", 6 * 1024 * 1024),
        ai_api_image_detail=_str("AI_API_IMAGE_DETAIL", "auto"),
        max_upload_bytes=_int("MAX_UPLOAD_BYTES", 512 * 1024 * 1024),
        max_zip_members=_int("MAX_ZIP_MEMBERS", 20_000),
        max_zip_uncompressed_bytes=_int("MAX_ZIP_UNCOMPRESSED_BYTES", 2 * 1024 * 1024 * 1024),
        logs_dir=_path("LOGS_DIR", str(PROJECT_ROOT / "logs")),
        jobs_poll_interval=_float("JOBS_POLL_INTERVAL", 1.0),
        training_job_timeout_seconds=_int("TRAINING_JOB_TIMEOUT_SECONDS", 12 * 3600),
        augmentation_job_timeout_seconds=_int("AUGMENTATION_JOB_TIMEOUT_SECONDS", 30 * 60),
        augmentation_sync_timeout_seconds=_int("AUGMENTATION_SYNC_TIMEOUT_SECONDS", 30 * 60),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return _build_settings()


def resolve_training_python(settings: Settings | None = None) -> str:
    """Pick an interpreter that can import onnx/torch/ultralytics."""
    settings = settings or get_settings()
    if settings.training_python_path:
        return settings.training_python_path

    candidates = (
        settings.base_dir / ".venv-train",
        settings.project_root / ".venv-train",
        settings.base_dir / ".venv",
        settings.project_root / ".venv",
    )
    for venv_root in candidates:
        exe = venv_root / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if not exe.exists():
            continue
        try:
            completed = subprocess.run(
                [str(exe), "-c", "import onnx, torch, ultralytics"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=12,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if completed.returncode == 0:
            return str(exe)

    python312 = shutil.which("python3.12")
    if python312:
        return python312
    return sys.executable
