"""Visualize detections.

images : draw hand-labeled boxes (green) and a model's boxes (red) on a dataset split, and save
         some correct examples and some failures.
track  : draw a cleaned ball track (<video>_ball.csv from clean_ball_track.py) on its video.
         Detected positions are green, interpolated (filled-in) positions are orange.

Pictures and videos show people: do not publish them without permission.

Examples:
    python visualize.py images --weights best.pt --data path/to/dataset --split test
    python visualize.py images --weights yolo26m.pt --coco --data path/to/dataset
    python visualize.py track --video clip.mov --ball results/ball/clip_ball.csv --out clip_track.mp4
"""

import argparse
import csv
from pathlib import Path

import cv2

GREEN, RED, ORANGE = (0, 200, 0), (0, 0, 255), (0, 165, 255)


def draw(img, box, color, thickness):
    cv2.rectangle(img, (int(box[0]), int(box[1])), (int(box[2]), int(box[3])), color, thickness)


def run_images(args):
    from ultralytics import YOLO

    from eval_detector import IMG_EXT, SPORTS_BALL, match, xywh_to_xyxy
    from map_eval import read_boxes

    img_dir = Path(args.data) / args.split / "images"
    lab_dir = Path(args.data) / args.split / "labels"
    images = sorted(p for p in img_dir.iterdir() if p.suffix.lower() in IMG_EXT)
    if args.limit:
        images = images[: args.limit]
    model = YOLO(args.weights)
    ok, bad = [], []
    for p in images:
        gts = read_boxes(lab_dir / f"{p.stem}.txt")
        res = model.predict(str(p), conf=args.conf, imgsz=args.imgsz, verbose=False,
                            classes=[SPORTS_BALL] if args.coco else None)[0]
        preds = [(c, xywh_to_xyxy(tuple(b))) for c, b in zip(res.boxes.conf.tolist(), res.boxes.xywhn.tolist())]
        _, false_boxes, missed = match(gts, preds, 0.5)
        (bad if false_boxes or missed else ok).append((p, gts, preds))

    out = Path(args.out or "results/visuals")
    out.mkdir(parents=True, exist_ok=True)
    for label, group in (("ok", ok), ("fail", bad)):
        step = max(1, len(group) // args.examples)
        for p, gts, preds in group[::step][: args.examples]:
            img = cv2.imread(str(p))
            h, w = img.shape[:2]
            scale = lambda b: (b[0] * w, b[1] * h, b[2] * w, b[3] * h)
            for g in gts:
                draw(img, scale(g), GREEN, 5)
            for c, b in preds:
                draw(img, scale(b), RED, 3)
                cv2.putText(img, f"{c:.2f}", (int(b[0] * w), max(30, int(b[1] * h) - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, RED, 2)
            cv2.imwrite(str(out / f"{label}_{p.name.split('_jpg')[0]}.jpg"), img)
    print(f"{args.split}: {len(ok)} correct, {len(bad)} with errors; examples saved in {out}")


def run_track(args):
    with open(args.ball, newline="") as f:
        track = {int(r["frame"]): r for r in csv.DictReader(f)}
    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    writer, idx = None, 0
    while True:
        ok, frame = cap.read()
        if not ok or (args.limit and idx >= args.limit):
            break
        r = track.get(idx)
        if r and r["ball_source"] != "missing":
            box = [float(r[k]) for k in ("ball_x1", "ball_y1", "ball_x2", "ball_y2")]
            draw(frame, box, GREEN if r["ball_source"] == "detected" else ORANGE, 8)
        scale = min(1.0, 1280 / max(frame.shape[:2]))
        frame = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        state = r["ball_source"] if r else "no data"
        cv2.putText(frame, f"frame {idx}  {state}", (16, 36), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
        if writer is None:
            out = Path(args.out or "results/visuals/track.mp4")
            out.parent.mkdir(parents=True, exist_ok=True)
            writer = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps,
                                     (frame.shape[1], frame.shape[0]))
        writer.write(frame)
        idx += 1
    cap.release()
    if writer is None:
        raise SystemExit("could not read the video")
    writer.release()
    print(f"wrote {idx} frames")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    im = sub.add_parser("images")
    im.add_argument("--weights", required=True)
    im.add_argument("--data", required=True)
    im.add_argument("--split", default="test")
    im.add_argument("--coco", action="store_true", help="pretrained COCO model: sports ball class only")
    im.add_argument("--conf", type=float, default=0.25)
    im.add_argument("--imgsz", type=int, default=1280)
    im.add_argument("--examples", type=int, default=6)
    im.add_argument("--limit", type=int, default=0)
    im.add_argument("--out")
    tr = sub.add_parser("track")
    tr.add_argument("--video", required=True)
    tr.add_argument("--ball", required=True)
    tr.add_argument("--limit", type=int, default=0)
    tr.add_argument("--out")
    args = ap.parse_args()
    run_images(args) if args.mode == "images" else run_track(args)


if __name__ == "__main__":
    main()
