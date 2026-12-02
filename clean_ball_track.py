"""Turn raw ball detections into one clean ball track per video (phase 4, ball side).

Input : <video>_detections.csv from ball_benchmark.py   (video, frame, timestamp_s, track_id, conf, x1..y2)
Output: results/<video>_ball.csv, one row for EVERY frame of the video:

    video, frame, t, ball_source, ball_segment, src_track_id, ball_conf,
    ball_x1, ball_y1, ball_x2, ball_y2, ball_cx, ball_cy, ball_w, ball_h,
    ball_cx_n, ball_cy_n          (normalized 0-1, only if the frame size is known)

ball_source is one of:
    detected      the model saw the ball in this frame
    interpolated  a short gap (<= --max-interp frames) filled in between two detections
    missing       no ball (out of frame, hidden, or lost). Left empty on purpose, never guessed.

What it does, in order:
 1. Size filter. The player's ball is large; background balls and false hits are small. The clip's
    dominant track sets a reference size S (the larger of box width and height, so a ball cut by the
    frame edge still counts), and boxes smaller than --min-size * S (or bigger than --max-size * S)
    are dropped.
 2. One box per frame. If several remain, pick by confidence and closeness to the previous ball
    position. This ignores the tracker's own IDs, which fragment a lot.
 3. Segments. A new ball_segment starts after a long gap (--link-gap frames, the ball probably left
    the frame) or a big jump. Phase 5 should treat segments as separate dribble sequences.
 4. Short gaps are interpolated and marked as such.

Example:
    python clean_ball_track.py det/IMG_27_detections.csv --video pre_train_videos/IMG_27.MOV --out results
    python clean_ball_track.py --detections-dir det --videos-dir pre_train_videos --out results
"""

import argparse
import csv
import statistics as st
from collections import defaultdict
from pathlib import Path

FIELDS = [
    "video", "frame", "t", "ball_source", "ball_segment", "src_track_id", "ball_conf",
    "ball_x1", "ball_y1", "ball_x2", "ball_y2", "ball_cx", "ball_cy", "ball_w", "ball_h",
    "ball_cx_n", "ball_cy_n",
]


def load_detections(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            x1, y1, x2, y2 = (float(r[k]) for k in ("x1", "y1", "x2", "y2"))
            rows.append({
                "frame": int(r["frame"]),
                "tid": int(r["track_id"]) if r["track_id"] not in ("", None) else None,
                "conf": float(r["conf"]),
                "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                "w": x2 - x1, "h": y2 - y1, "s": max(x2 - x1, y2 - y1),  # size: a ball cut by the frame edge is narrow but still tall
                "cx": (x1 + x2) / 2, "cy": (y1 + y2) / 2,
            })
    return rows


def reference_width(rows):
    """Median size of the dominant track: the one with the most (confidence-weighted) frames."""
    by_tid = defaultdict(list)
    for r in rows:
        if r["tid"] is not None:
            by_tid[r["tid"]].append(r)
    if not by_tid:  # no tracker ids at all: use every confident box
        ws = [r["s"] for r in rows if r["conf"] >= 0.5] or [r["s"] for r in rows]
        return st.median(ws) if ws else 0.0
    best = max(by_tid.values(), key=lambda rs: sum(r["conf"] for r in rs))
    return st.median(r["s"] for r in best)


def pick_one_per_frame(rows, ref_w, min_size, max_size):
    kept = [r for r in rows if min_size * ref_w <= r["s"] <= max_size * ref_w]
    by_frame = defaultdict(list)
    for r in kept:
        by_frame[r["frame"]].append(r)
    chosen, prev = {}, None
    for f in sorted(by_frame):
        cands = by_frame[f]
        if len(cands) == 1 or prev is None:
            pick = max(cands, key=lambda r: r["conf"])
        else:
            def cost(r):  # low is good: confident and close to where the ball just was
                d = ((r["cx"] - prev["cx"]) ** 2 + (r["cy"] - prev["cy"]) ** 2) ** 0.5
                return (1 - r["conf"]) + min(d / (3 * ref_w), 1.0)
            pick = min(cands, key=cost)
        chosen[f] = pick
        prev = pick
    return chosen, len(rows) - len(kept)


def lerp(a, b, t):
    return a + (b - a) * t


def build_track(chosen, total, ref_w, link_gap, max_interp, jump_w):
    """One row per frame: detected / interpolated / missing, with segment ids."""
    out = [None] * total
    det_frames = sorted(f for f in chosen if f < total)
    segment, prev_f = 0, None
    seg_of = {}
    for f in det_frames:
        if prev_f is not None:
            gap = f - prev_f
            p, c = chosen[prev_f], chosen[f]
            jump = ((c["cx"] - p["cx"]) ** 2 + (c["cy"] - p["cy"]) ** 2) ** 0.5
            if gap > link_gap or (gap > 1 and jump > jump_w * ref_w * gap):
                segment += 1
        seg_of[f] = segment
        prev_f = f
    for f in det_frames:
        r = chosen[f]
        out[f] = dict(source="detected", segment=seg_of[f], tid=r["tid"], conf=r["conf"],
                      x1=r["x1"], y1=r["y1"], x2=r["x2"], y2=r["y2"])
    # interpolate short gaps inside one segment
    for a, b in zip(det_frames, det_frames[1:]):
        gap = b - a - 1
        if 0 < gap <= max_interp and seg_of[a] == seg_of[b]:
            ra, rb = chosen[a], chosen[b]
            for k in range(1, gap + 1):
                t = k / (gap + 1)
                out[a + k] = dict(
                    source="interpolated", segment=seg_of[a], tid=None, conf=None,
                    x1=lerp(ra["x1"], rb["x1"], t), y1=lerp(ra["y1"], rb["y1"], t),
                    x2=lerp(ra["x2"], rb["x2"], t), y2=lerp(ra["y2"], rb["y2"], t),
                )
    return out


def write_track(path, video, track, fps, width, height):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for frame, r in enumerate(track):
            row = {"video": video, "frame": frame, "t": round(frame / fps, 4)}
            if r is None:
                row["ball_source"] = "missing"
            else:
                cx, cy = (r["x1"] + r["x2"]) / 2, (r["y1"] + r["y2"]) / 2
                row.update({
                    "ball_source": r["source"], "ball_segment": r["segment"],
                    "src_track_id": "" if r["tid"] is None else r["tid"],
                    "ball_conf": "" if r["conf"] is None else round(r["conf"], 4),
                    "ball_x1": round(r["x1"], 1), "ball_y1": round(r["y1"], 1),
                    "ball_x2": round(r["x2"], 1), "ball_y2": round(r["y2"], 1),
                    "ball_cx": round(cx, 1), "ball_cy": round(cy, 1),
                    "ball_w": round(r["x2"] - r["x1"], 1), "ball_h": round(r["y2"] - r["y1"], 1),
                })
                if width and height:
                    row["ball_cx_n"] = round(cx / width, 5)
                    row["ball_cy_n"] = round(cy / height, 5)
            w.writerow(row)


def video_info(video_path):
    import cv2
    cap = cv2.VideoCapture(str(video_path))
    info = (int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), cap.get(cv2.CAP_PROP_FPS) or 60.0,
            int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    cap.release()
    return info


def process(det_path, video_path, out_dir, args):
    rows = load_detections(det_path)
    name = Path(det_path).name.replace("_detections.csv", "")
    if video_path and Path(video_path).exists():
        total, fps, width, height = video_info(video_path)
    else:
        total = max(r["frame"] for r in rows) + 1 if rows else 0
        fps, width, height = args.fps, None, None
        print(f"  (no video for {name}: frame count guessed as {total}, no normalized coordinates)")
    ref_w = reference_width(rows)
    chosen, dropped = pick_one_per_frame(rows, ref_w, args.min_size, args.max_size)
    track = build_track(chosen, total, ref_w, args.link_gap, args.max_interp, args.jump)
    out_path = Path(out_dir) / f"{name}_ball.csv"
    write_track(out_path, name, track, fps, width, height)

    src = [("missing" if r is None else r["source"]) for r in track]
    segs = {r["segment"] for r in track if r is not None}
    print(f"{name}: {total} frames | detected {src.count('detected')} "
          f"({100 * src.count('detected') / max(total, 1):.0f}%), interpolated {src.count('interpolated')}, "
          f"missing {src.count('missing')} | segments {len(segs)} | dropped {dropped} small/odd boxes "
          f"(ref size {ref_w:.0f}px) -> {out_path}")
    return {"video": name, "frames": total, "detected": src.count("detected"),
            "interpolated": src.count("interpolated"), "missing": src.count("missing"), "segments": len(segs)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("detections", nargs="*", help="one or more *_detections.csv files")
    ap.add_argument("--detections-dir", help="folder of *_detections.csv files")
    ap.add_argument("--video", help="the video for a single detections file (gives frame count and size)")
    ap.add_argument("--videos-dir", help="folder with the videos, matched by name (IMG_27.MOV for IMG_27)")
    ap.add_argument("--out", default="results")
    ap.add_argument("--fps", type=float, default=60.0, help="used only when no video is given")
    ap.add_argument("--min-size", type=float, default=0.5, help="drop boxes narrower than this x the reference width")
    ap.add_argument("--max-size", type=float, default=3.0, help="drop boxes wider than this x the reference width")
    ap.add_argument("--link-gap", type=int, default=90, help="a gap longer than this many frames starts a new segment")
    ap.add_argument("--max-interp", type=int, default=10, help="longest gap (frames) to fill by interpolation")
    ap.add_argument("--jump", type=float, default=1.5,
                    help="new segment if the ball moves more than this x width per frame across a gap")
    args = ap.parse_args()

    files = [Path(p) for p in args.detections]
    if args.detections_dir:
        files += sorted(Path(args.detections_dir).glob("*_detections.csv"))
    if not files:
        raise SystemExit("no detections files given")
    Path(args.out).mkdir(parents=True, exist_ok=True)

    for det in files:
        name = det.name.replace("_detections.csv", "")
        video = args.video
        if not video and args.videos_dir:
            matches = [p for p in Path(args.videos_dir).glob(f"{name}.*") if p.suffix.lower() in
                       {".mov", ".mp4", ".m4v", ".avi", ".mkv"}]
            video = str(matches[0]) if matches else None
        process(det, video, args.out, args)


if __name__ == "__main__":
    main()
