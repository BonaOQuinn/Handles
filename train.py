"""Fine-tune a YOLO detector on the single-class basketball dataset.

The defaults are the settings used for the report's model (run `yolo26m_v1`), except that the
training cell asked for batch 8 and the saved model records batch 4 (GPU memory); the default
here is 4. Training was run on a Google Colab T4 GPU (about 100 minutes). It is impractically
slow on a CPU.

Expects a YOLOv8-format export with train/ valid/ (and optionally test/) folders.

Example:
    python train.py --data path/to/ball_dataset
"""

import argparse
from pathlib import Path


def write_data_yaml(data_dir, out_dir):
    """Write a data.yaml with absolute paths (the export's relative paths often fail)."""
    data_dir = Path(data_dir).resolve()
    lines = [f"path: {data_dir.as_posix()}", "train: train/images", "val: valid/images"]
    if (data_dir / "test" / "images").is_dir():
        lines.append("test: test/images")
    lines += ["names:", "  0: ball"]
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "data_abs.yaml"
    path.write_text("\n".join(lines) + "\n")
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--data", required=True, help="dataset folder containing train/ and valid/")
    ap.add_argument("--model", default="yolo26m.pt", help="starting weights (downloaded if missing)")
    ap.add_argument("--epochs", type=int, default=50)
    ap.add_argument("--patience", type=int, default=15)
    ap.add_argument("--imgsz", type=int, default=1280)
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--device", default=None, help="e.g. 0 for the first GPU, or cpu")
    ap.add_argument("--out", default="runs/finetune")
    ap.add_argument("--name", default="yolo26m_v1")
    args = ap.parse_args()

    from ultralytics import YOLO

    out = Path(args.out).resolve()
    data_yaml = write_data_yaml(args.data, out)
    model = YOLO(args.model)
    model.train(data=str(data_yaml), epochs=args.epochs, patience=args.patience, imgsz=args.imgsz,
                batch=args.batch, seed=args.seed, device=args.device, project=str(out), name=args.name)
    print("best weights:", model.trainer.best)
    print("curves      :", Path(model.trainer.save_dir) / "results.png")


if __name__ == "__main__":
    main()
