"""Fixture training script: emulates train_yolo.py without torch."""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path


def emit(stage: str, progress: float, epoch: int, total: int, message: str) -> None:
    payload = {
        "stage": stage,
        "progress": progress,
        "current_epoch": epoch,
        "total_epochs": total,
        "message": message,
    }
    print(f"__TRAIN_PROGRESS__{json.dumps(payload, ensure_ascii=False)}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--classes-file", required=True)
    parser.add_argument("--dataset-name", required=True)
    parser.add_argument("--base-model", default="yolov8n.pt")
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--patience", type=int, default=20)
    parser.add_argument("--project", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--output-model", required=True)
    parser.add_argument("--labels-output", required=True)
    parser.add_argument("--metadata-output", required=True)
    parser.add_argument("--device", default="")
    args = parser.parse_args()

    total = max(1, int(args.epochs))
    emit("training", 0.2, 0, total, "fake training started")
    time.sleep(1.5)
    emit("training", 0.7, 1, total, "fake epoch finished")

    output = Path(args.output_model)
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(__file__).with_name("dummy.onnx"), output)

    classes = [
        line.strip()
        for line in Path(args.classes_file).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    Path(args.labels_output).write_text(
        json.dumps(classes, ensure_ascii=False), encoding="utf-8"
    )

    run_dir = Path(args.project) / args.name
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "results.csv").write_text(
        "epoch,metrics/precision(B),metrics/recall(B),metrics/mAP50(B),metrics/mAP50-95(B)\n"
        "1,0.900,0.800,0.850,0.600\n",
        encoding="utf-8",
    )
    Path(args.metadata_output).write_text(
        json.dumps(
            {
                "run_dir": str(run_dir),
                "imgsz": int(args.imgsz),
                "classes": classes,
                "base_model": args.base_model,
                "dataset_name": args.dataset_name,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    emit("completed", 1.0, total, total, "fake training completed")


if __name__ == "__main__":
    main()
