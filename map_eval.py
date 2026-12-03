"""mAP@50 and mAP@50-95 for a ball detector, computed the same way for any model.

Predictions are collected down to a very low confidence, ranked over the whole split, and matched
greedily to ground truth at each IoU threshold. AP uses 101-point interpolation (COCO style).
Precision / recall / F1 at --op-conf (IoU 0.5) are printed too, as a cross-check against
eval_detector.py. Polygon labels are converted to their bounding box.

Use --coco for a pretrained COCO model (keeps only class 32, "sports ball").

Example:
    python map_eval.py --weights models/yolo26m_v1_best.pt --images <data>/test/images --out-json ft.json
"""

import argparse
import json
from pathlib import Path

from eval_detector import IMG_EXT, SPORTS_BALL, iou, match, xywh_to_xyxy

THRESHOLDS = [round(0.5 + 0.05 * i, 2) for i in range(10)]


def read_boxes(path):
    """YOLO label file -> list of xyxy (normalized). Handles boxes and polygons."""
    boxes = []
    if not path.exists():
        return boxes
    for line in path.read_text().splitlines():
        v = [float(x) for x in line.split()[1:]]
        if len(v) == 4:
            boxes.append(xywh_to_xyxy(tuple(v)))
        elif len(v) >= 6:  # polygon: x1 y1 x2 y2 ...
            xs, ys = v[0::2], v[1::2]
            boxes.append((min(xs), min(ys), max(xs), max(ys)))
    return boxes


def average_precision(gt, preds, thr):
    """gt: {image: [boxes]}; preds: [(conf, image, box)]. 101-point interpolated AP."""
    n_gt = sum(len(b) for b in gt.values())
    if n_gt == 0:
        return float("nan")
    used = {k: [False] * len(v) for k, v in gt.items()}
    tp = fp = 0
    curve = []  # (recall, precision)
    for _, img, box in sorted(preds, key=lambda p: -p[0]):
        best, best_i = 0.0, None
        for i, g in enumerate(gt.get(img, [])):
            if not used[img][i]:
                o = iou(box, g)
                if o > best:
                    best, best_i = o, i
        if best_i is not None and best >= thr:
            used[img][best_i] = True
            tp += 1
        else:
            fp += 1
        curve.append((tp / n_gt, tp / (tp + fp)))
    envelope, running = [], 0.0
    for r, p in reversed(curve):
        running = max(running, p)
        envelope.append((r, running))
    envelope.reverse()
    total, j = 0.0, 0
    for k in range(101):
        r = k / 100
        while j < len(envelope) and envelope[j][0] < r - 1e-12:
            j += 1
        total += envelope[j][1] if j < len(envelope) else 0.0
    return total / 101


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--images", required=True)
    ap.add_argument("--coco", action="store_true")
    ap.add_argument("--imgsz", type=int, default=1280)
    ap.add_argument("--min-conf", type=float, default=0.001)
    ap.add_argument("--op-conf", type=float, default=0.25)
    ap.add_argument("--device", default=None)
    ap.add_argument("--out-json")
    args = ap.parse_args()

    from ultralytics import YOLO

    img_dir = Path(args.images)
    lab_dir = img_dir.parent / "labels"
    images = sorted(p for p in img_dir.iterdir() if p.suffix.lower() in IMG_EXT)
    model = YOLO(args.weights)
    gt, preds = {}, []
    tp = fp = fn = 0
    ious = []
    for p in images:
        gt[p.name] = read_boxes(lab_dir / f"{p.stem}.txt")
        res = model.predict(source=str(p), conf=args.min_conf, imgsz=args.imgsz, device=args.device,
                            classes=[SPORTS_BALL] if args.coco else None, verbose=False)[0]
        found = []
        if res.boxes is not None and len(res.boxes):
            for c, b in zip(res.boxes.conf.tolist(), res.boxes.xywhn.tolist()):
                found.append((c, xywh_to_xyxy(tuple(b))))
        preds += [(c, p.name, b) for c, b in found]
        t, f, m = match(gt[p.name], [x for x in found if x[0] >= args.op_conf], 0.5)
        tp, fp, fn = tp + len(t), fp + f, fn + m
        ious += t

    aps = [average_precision(gt, preds, t) for t in THRESHOLDS]
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    out = {
        "weights": Path(args.weights).name, "split": img_dir.parent.name, "images": len(images),
        "imgsz": args.imgsz, "mAP50": round(aps[0], 4), "mAP50_95": round(sum(aps) / len(aps), 4),
        "precision": round(prec, 4), "recall": round(rec, 4),
        "f1": round(2 * prec * rec / (prec + rec), 4) if prec + rec else 0.0,
        "mean_iou": round(sum(ious) / len(ious), 4) if ious else 0.0, "tp": tp, "fp": fp, "fn": fn,
        "op_conf": args.op_conf, "min_conf": args.min_conf,
    }
    print(json.dumps(out))
    if args.out_json:
        Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out_json).write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
