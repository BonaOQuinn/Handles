"""Classical (no deep learning) basketball detector: colour threshold + shape filtering.

Pipeline for each image:
  resize -> Gaussian blur -> BGR to HSV -> keep ball-coloured pixels -> clean the mask
  (morphology) -> find blobs (contours) -> keep roughly round blobs of a sensible size
  -> report the single best one, with a score from its roundness.

Commands (run them in this order):
  tune   try settings one at a time on VALID, write results/classical/val_sweep.csv
  valid  score one set of settings on VALID
  freeze save your chosen settings to results/classical/settings.json
  test   score the frozen settings on TEST, once
  show   save example pictures (green = hand-drawn box, red = detector)

Examples:
  python classical_baseline.py tune  --data C:/Users/brian/data/ball_v2
  python classical_baseline.py valid --data <data> --set h_hi=22 s_min=90
  python classical_baseline.py freeze --set h_hi=22 s_min=90
  python classical_baseline.py test  --data <data>
  python classical_baseline.py show  --data <data> --split test
"""

import argparse
import csv
import json
import math
from pathlib import Path

import cv2
import numpy as np

from eval_detector import IMG_EXT, match
from map_eval import THRESHOLDS, average_precision, read_boxes

OUT = Path("results/classical")

DEFAULTS = {
    "work_size": 960,    # longest image side while processing
    "blur": 5,           # Gaussian blur kernel (odd number; 1 = no blur)
    "h_lo": 3,           # hue range of the ball (OpenCV hue is 0..179; orange is about 5..20)
    "h_hi": 18,
    "s_min": 80,         # minimum saturation (how colourful)
    "v_min": 40,         # minimum brightness
    "kernel": 7,         # morphology kernel size (cleans specks and fills seams)
    "min_area": 0.002,   # smallest blob, as a fraction of the image area
    "max_area": 0.20,    # largest blob
    "min_circ": 0.45,    # minimum circularity (1.0 = perfect circle)
}

SWEEP = {  # one setting is changed at a time, all others stay at their default
    "h_hi": [14, 18, 22, 28],
    "s_min": [50, 80, 110, 140],
    "v_min": [20, 40, 70],
    "blur": [1, 5, 9],
    "kernel": [3, 7, 11, 15],
    "min_area": [0.0005, 0.002, 0.006],
    "min_circ": [0.25, 0.45, 0.65],
}


def load_split(data, split, work_size):
    img_dir = Path(data) / split / "images"
    lab_dir = Path(data) / split / "labels"
    items = []
    for p in sorted(q for q in img_dir.iterdir() if q.suffix.lower() in IMG_EXT):
        img = cv2.imread(str(p))
        scale = work_size / max(img.shape[:2])
        if scale < 1:
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        items.append((p.name, img, read_boxes(lab_dir / f"{p.stem}.txt")))
    return items


def ball_mask(img, s):
    if s["blur"] > 1:
        img = cv2.GaussianBlur(img, (int(s["blur"]), int(s["blur"])), 0)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (int(s["h_lo"]), int(s["s_min"]), int(s["v_min"])), (int(s["h_hi"]), 255, 255))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(s["kernel"]), int(s["kernel"])))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)   # remove small specks
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)  # fill the ball's dark seams


def detect(img, s):
    """Return [(score, (x1, y1, x2, y2) normalized)] with at most one detection."""
    h, w = img.shape[:2]
    contours, _ = cv2.findContours(ball_mask(img, s), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best = None
    for c in contours:
        area = cv2.contourArea(c)
        if not s["min_area"] * w * h <= area <= s["max_area"] * w * h:
            continue
        hull = cv2.convexHull(c)  # the hull ignores bites taken out by fingers
        per = cv2.arcLength(hull, True)
        circ = 4 * math.pi * cv2.contourArea(hull) / (per * per) if per else 0
        if circ < s["min_circ"]:
            continue
        (_, _), r = cv2.minEnclosingCircle(hull)
        fill = area / (math.pi * r * r) if r else 0  # how much of its circle the blob fills
        score = circ * min(fill, 1.0)
        if best is None or score > best[0]:
            x, y, bw, bh = cv2.boundingRect(c)
            best = (score, (x / w, y / h, (x + bw) / w, (y + bh) / h))
    return [best] if best else []


def evaluate(items, s):
    gt, preds, ious, rows = {}, [], [], []
    tp = fp = fn = 0
    for name, img, boxes in items:
        found = detect(img, s)
        gt[name] = boxes
        preds += [(c, name, b) for c, b in found]
        t, f, m = match(boxes, found, 0.5)
        tp, fp, fn = tp + len(t), fp + f, fn + m
        ious += t
        rows.append([name, len(boxes), len(found), len(t), f, m])
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    aps = [average_precision(gt, preds, t) for t in THRESHOLDS]
    return {
        "images": len(items), "precision": round(prec, 4), "recall": round(rec, 4),
        "f1": round(2 * prec * rec / (prec + rec), 4) if prec + rec else 0.0,
        "mean_iou": round(sum(ious) / len(ious), 4) if ious else 0.0,
        "mAP50": round(aps[0], 4), "mAP50_95": round(sum(aps) / len(aps), 4),
        "tp": tp, "fp": fp, "fn": fn,
    }, rows


def settings_from(args, base):
    s = dict(base)
    for pair in args.set or []:
        key, value = pair.split("=")
        if key not in DEFAULTS:
            raise SystemExit(f"unknown setting '{key}'. Choose from: {', '.join(DEFAULTS)}")
        s[key] = float(value) if "." in value else int(value)
    return s


def frozen_settings():
    path = OUT / "settings.json"
    if not path.exists():
        raise SystemExit("run 'freeze' first: test is only scored with frozen settings")
    return json.loads(path.read_text())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("command", choices=["tune", "valid", "freeze", "test", "show"])
    ap.add_argument("--data", help="dataset folder with train/ valid/ test/")
    ap.add_argument("--set", nargs="*", help="override settings, e.g. h_hi=22 s_min=90")
    ap.add_argument("--split", default="valid", help="for 'show': valid or test")
    ap.add_argument("--limit", type=int, default=0, help="only the first N images (quick try)")
    args = ap.parse_args()
    if args.command == "test" and (args.limit or args.set):
        raise SystemExit("'test' takes no --limit or --set: it scores the whole test set, once, with the "
                         "frozen settings. Use 'valid' to try things out.")
    OUT.mkdir(parents=True, exist_ok=True)

    if args.command == "freeze":
        s = settings_from(args, DEFAULTS)
        (OUT / "settings.json").write_text(json.dumps(s, indent=2))
        print("frozen:", s)
        return
    if not args.data:
        raise SystemExit("--data is required")

    if args.command == "test":
        if (OUT / "test.json").exists():
            raise SystemExit("test.json already exists: the test set is scored once. Ask your partner first.")
        s = frozen_settings()
        result, rows = evaluate(load_split(args.data, "test", s["work_size"]), s)
        (OUT / "test.json").write_text(json.dumps({**result, "settings": s}, indent=2))
        with open(OUT / "test_images.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["image", "gt_boxes", "pred_boxes", "tp", "fp", "fn"])
            w.writerows(rows)
        print(json.dumps(result, indent=2))
        return

    if args.command == "show":
        s = frozen_settings() if (OUT / "settings.json").exists() else settings_from(args, DEFAULTS)
        items = load_split(args.data, args.split, s["work_size"])
        good, bad = [], []
        for name, img, boxes in items:
            found = detect(img, s)
            t, f, m = match(boxes, found, 0.5)
            (good if boxes and not f and not m else bad).append((name, img, boxes, found))
        ex = OUT / "examples"
        ex.mkdir(exist_ok=True)
        for label, group in (("ok", good), ("fail", bad)):
            step = max(1, len(group) // 6)
            for name, img, boxes, found in group[::step][:6]:
                h, w = img.shape[:2]
                out = img.copy()
                for b in boxes:
                    cv2.rectangle(out, (int(b[0] * w), int(b[1] * h)), (int(b[2] * w), int(b[3] * h)), (0, 200, 0), 3)
                for _, b in found:
                    cv2.rectangle(out, (int(b[0] * w), int(b[1] * h)), (int(b[2] * w), int(b[3] * h)), (0, 0, 255), 3)
                mask = cv2.cvtColor(ball_mask(img, s), cv2.COLOR_GRAY2BGR)
                cv2.imwrite(str(ex / f"{label}_{name.split('_jpg')[0]}.jpg"), np.hstack([out, mask]))
        print(f"{args.split}: {len(good)} correct, {len(bad)} with errors. Pictures (image | colour mask) in {ex}")
        return

    base = settings_from(args, DEFAULTS)
    items = load_split(args.data, "valid", base["work_size"])
    if args.limit:
        items = items[: args.limit]
    if args.command == "valid":
        result, _ = evaluate(items, base)
        print(base)
        print(json.dumps(result, indent=2))
        return

    # tune
    rows = []
    for key, values in SWEEP.items():
        for v in values:
            result, _ = evaluate(items, {**base, key: v})
            rows.append({"changed": key, "value": v, **result})
            print(f"{key:>9} = {v:<7} F1 {result['f1']:.3f}  P {result['precision']:.3f}  "
                  f"R {result['recall']:.3f}  mAP50 {result['mAP50']:.3f}")
    with open(OUT / "val_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"\nsaved {OUT / 'val_sweep.csv'}")


if __name__ == "__main__":
    main()
