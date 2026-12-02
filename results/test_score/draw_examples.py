"""Draw GT (green) and fine-tuned predictions (red) on test images. Read-only on data.
Usage: python draw_examples.py <weights> <dataset_root> <out_dir>
Selection: 6 random (seed 0), 6 worst for the fine-tuned model, all 3 null-label images.
Predictions use the same settings as the scoring run: conf 0.25, imgsz 1280.
"""
import csv, random, sys
from pathlib import Path
import cv2
from ultralytics import YOLO

weights, root, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
img_dir, lab_dir = root / "test" / "images", root / "test" / "labels"
out.mkdir(parents=True, exist_ok=True)
model = YOLO(weights)

def iou(a, b):
    iw = max(0, min(a[2], b[2]) - max(a[0], b[0])); ih = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = iw * ih; u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - i
    return i / u if u else 0

def gt_boxes(p, w, h):
    f = lab_dir / f"{p.stem}.txt"
    res = []
    for l in (f.read_text().splitlines() if f.exists() else []):
        s = l.split()
        if len(s) == 5:
            x, y, bw, bh = map(float, s[1:])
            res.append(((x-bw/2)*w, (y-bh/2)*h, (x+bw/2)*w, (y+bh/2)*h))
    return res

rows = list(csv.DictReader(open("ft_test_images.csv")))
names = [r["image"] for r in rows]
null = [r["image"] for r in rows if int(r["gt_boxes"]) == 0]
bad = [r for r in rows if int(r["fp"]) + int(r["fn"]) > 0]
# worst first: misses and false boxes, ranked by error count, then by lowest overlap
def best_iou(name):
    p = img_dir / name; im = cv2.imread(str(p)); h, w = im.shape[:2]
    r = model.predict(str(p), conf=0.25, imgsz=1280, verbose=False)[0]
    g = gt_boxes(p, w, h)
    return max([iou(b, gb) for b in r.boxes.xyxy.tolist() for gb in g] or [0])
bad.sort(key=lambda r: (-(int(r["fp"]) + int(r["fn"])), best_iou(r["image"])))
worst = [r["image"] for r in bad[:6]]
random.seed(0)
rand = random.sample(names, 6)
groups = {"random": rand, "worst": worst, "null": null[:3]}
for g, lst in groups.items():
    for n in lst:
        p = img_dir / n; im = cv2.imread(str(p)); h, w = im.shape[:2]
        for b in gt_boxes(p, w, h):
            cv2.rectangle(im, tuple(int(v) for v in b[:2]), tuple(int(v) for v in b[2:]), (0, 200, 0), 3)
        r = model.predict(str(p), conf=0.25, imgsz=1280, verbose=False)[0]
        for b, c in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist()):
            cv2.rectangle(im, tuple(int(v) for v in b[:2]), tuple(int(v) for v in b[2:]), (0, 0, 255), 2)
            cv2.putText(im, f"{c:.2f}", (int(b[0]), max(15, int(b[1]) - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        dest = out / f"{g}_{n.split('_jpg')[0]}.jpg"
        cv2.imwrite(str(dest), im)
        print(g, n, "->", dest.name)
