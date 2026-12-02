"""Pre-fill ball bounding boxes with a pretrained model, for correcting in Roboflow.

Reads the labeling subset (frames/to_label/labeling_subset.csv, train and val rows) and writes a standard YOLO dataset:

    <out>/data.yaml
    <out>/train/images/*.jpg   <out>/train/labels/*.txt
    <out>/val/images/*.jpg     <out>/val/labels/*.txt
    <out>/prefill_report.csv   (per image: boxes found, best confidence, review priority)

- One class: 0 = ball.
- Frames where the model finds no ball get NO label file, so they stay "unannotated" in
  Roboflow and show up in the to-do queue. After review, a frame with no ball in view
  (out_of_frame) is saved with no box.
- The TEST split is deliberately skipped: test labels are drawn by hand.

Example:
    python prefill_labels.py
    python prefill_labels.py --model yolo26m.pt --conf 0.25 --imgsz 1280
"""

import argparse
import csv
import shutil
from pathlib import Path

from ultralytics import YOLO

SPORTS_BALL = 32
SPLITS = ["train", "val"]  # never "test"


def priority(n_boxes, best):
    """What to look at first when reviewing."""
    if n_boxes == 0:
        return "1-draw"  # model found nothing: draw the ball or confirm it is out of frame
    if n_boxes > 1:
        return "2-check-extra-boxes"  # delete boxes on background balls / other objects
    if best < 0.5:
        return "3-check-low-conf"
    return "4-quick-check"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--images", default="frames/to_label", help="folder containing train/ and val/")
    ap.add_argument("--out", default="frames/prefill")
    ap.add_argument("--model", default="yolo26m.pt")
    ap.add_argument("--imgsz", type=int, default=1280)
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--limit", type=int, default=0, help="only the first N images per split (for testing)")
    ap.add_argument("--device", default=None)
    args = ap.parse_args()

    src, out = Path(args.images), Path(args.out)
    model = YOLO(args.model)
    report = []

    # use the subset list, not the folder: to_label can hold leftovers from earlier rebuilds
    listed = {}
    with open(src / "labeling_subset.csv", newline="") as f:
        for row in csv.DictReader(f):
            listed.setdefault(row["split"], set()).add(Path(row["file"]).name)

    for split in SPLITS:
        imgs = sorted(p for p in (src / split).glob("*.jpg") if p.name in listed.get(split, set()))
        if args.limit:
            imgs = imgs[: args.limit]
        if not imgs:
            print(f"warning: no images in {src / split}")
            continue
        (out / split / "images").mkdir(parents=True, exist_ok=True)
        (out / split / "labels").mkdir(parents=True, exist_ok=True)
        print(f"{split}: {len(imgs)} images")

        def predict_each():
            # one image at a time: passing the whole list made the model batch them all
            # at once and run out of memory
            for p in imgs:
                yield model.predict(
                    source=str(p),
                    classes=[SPORTS_BALL],
                    imgsz=args.imgsz,
                    conf=args.conf,
                    device=args.device,
                    verbose=False,
                )[0]

        for i, (path, res) in enumerate(zip(imgs, predict_each())):
            shutil.copy2(path, out / split / "images" / path.name)
            boxes = res.boxes
            n = 0 if boxes is None else len(boxes)
            best = float(boxes.conf.max()) if n else 0.0
            if n:
                lines = [f"0 {x:.6f} {y:.6f} {w:.6f} {h:.6f}" for x, y, w, h in boxes.xywhn.tolist()]
                (out / split / "labels" / f"{path.stem}.txt").write_text("\n".join(lines) + "\n")
            report.append([split, path.name, n, round(best, 3), priority(n, best)])
            if (i + 1) % 100 == 0:
                print(f"  {i + 1}/{len(imgs)}")

    (out / "data.yaml").write_text("path: .\ntrain: train/images\nval: val/images\nnames:\n  0: ball\n")
    with open(out / "prefill_report.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["split", "image", "boxes", "best_conf", "review_priority"])
        w.writerows(sorted(report, key=lambda r: (r[4], r[0], r[1])))

    from collections import Counter

    c = Counter(r[4] for r in report)
    print("\nReview queue:")
    for k in sorted(c):
        print(f"  {k:<22}{c[k]:>5}")
    print(f"\nwrote {out}  (upload this folder to Roboflow as YOLOv8 format)")


if __name__ == "__main__":
    main()
