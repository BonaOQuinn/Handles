"""Score a ball detector against YOLO-format labels, the same way for any model.

Works for both a fine-tuned model (one class: ball = 0) and a pretrained COCO model
(use --coco: it keeps only COCO class 32, "sports ball", and treats it as the ball).
Using one scoring function for both makes the comparison fair.

Per image: ground truth is 0 or 1 ball box (read from <labels>/<image>.txt). A prediction is a
true positive if it overlaps an unmatched ground-truth box with IoU >= --iou (greedy, highest
confidence first). Extra predictions are false positives; unmatched ground truth are misses.

Example:
    python eval_detector.py --weights runs/detect/train/weights/best.pt --images ds/valid/images
    python eval_detector.py --weights yolo26m.pt --coco --images ds/valid/images
"""

import argparse
import csv
import json
from pathlib import Path

from ultralytics import YOLO

SPORTS_BALL = 32  # COCO class index
IMG_EXT = {".jpg", ".jpeg", ".png"}


def xywh_to_xyxy(b):
    x, y, w, h = b
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def iou(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    iw = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    ih = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = iw * ih
    union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / union if union > 0 else 0.0


def read_labels(path):
    if not path.exists():
        return []
    boxes = []
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) >= 5:
            boxes.append(xywh_to_xyxy(tuple(map(float, parts[1:5]))))
    return boxes


def match(gts, preds, thr):
    """preds: list of (conf, xyxy). Returns (tp_ious, n_fp, n_fn)."""
    unmatched = list(range(len(gts)))
    tp_ious, fp = [], 0
    for conf, box in sorted(preds, key=lambda p: -p[0]):
        best, best_i = 0.0, None
        for i in unmatched:
            v = iou(box, gts[i])
            if v > best:
                best, best_i = v, i
        if best_i is not None and best >= thr:
            unmatched.remove(best_i)
            tp_ious.append(best)
        else:
            fp += 1
    return tp_ious, fp, len(unmatched)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--images", required=True, help="folder of images, e.g. dataset/valid/images")
    ap.add_argument("--labels", help="folder of .txt labels (default: sibling 'labels' folder)")
    ap.add_argument("--coco", action="store_true", help="pretrained COCO model: keep only class 32")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--iou", type=float, default=0.5)
    ap.add_argument("--imgsz", type=int, default=1280)
    ap.add_argument("--device", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out-csv", help="write a per-image result file (find the failures)")
    ap.add_argument("--out-json", help="write the summary numbers")
    args = ap.parse_args()

    img_dir = Path(args.images)
    lab_dir = Path(args.labels) if args.labels else img_dir.parent / "labels"
    images = sorted(p for p in img_dir.iterdir() if p.suffix.lower() in IMG_EXT)
    if args.limit:
        images = images[: args.limit]
    model = YOLO(args.weights)

    tp = fp = fn = 0
    ious = []
    n_with_gt = found = n_empty = false_alarm = 0
    rows = []
    for p in images:
        gts = read_labels(lab_dir / f"{p.stem}.txt")
        res = model.predict(
            source=str(p),
            conf=args.conf,
            imgsz=args.imgsz,
            classes=[SPORTS_BALL] if args.coco else None,
            device=args.device,
            verbose=False,
        )[0]
        preds = []
        if res.boxes is not None and len(res.boxes):
            for c, b in zip(res.boxes.conf.tolist(), res.boxes.xywhn.tolist()):
                preds.append((c, xywh_to_xyxy(tuple(b))))
        t, f, m = match(gts, preds, args.iou)
        tp += len(t)
        fp += f
        fn += m
        ious += t
        if gts:
            n_with_gt += 1
            found += 1 if t else 0
        else:
            n_empty += 1
            false_alarm += 1 if preds else 0
        rows.append([p.name, len(gts), len(preds), len(t), f, m])

    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    summary = {
        "weights": args.weights,
        "images": len(images),
        "images_with_ball": n_with_gt,
        "images_without_ball": n_empty,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "mean_iou_of_matches": round(sum(ious) / len(ious), 4) if ious else 0.0,
        "ball_found_rate": round(found / n_with_gt, 4) if n_with_gt else None,
        "false_alarm_rate_on_empty": round(false_alarm / n_empty, 4) if n_empty else None,
        "tp": tp, "fp": fp, "fn": fn,
        "conf": args.conf, "iou_threshold": args.iou, "imgsz": args.imgsz,
    }
    for k, v in summary.items():
        print(f"{k:<28}{v}")
    if args.out_csv:
        with open(args.out_csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["image", "gt_boxes", "pred_boxes", "tp", "fp", "fn"])
            w.writerows(rows)
    if args.out_json:
        Path(args.out_json).write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
