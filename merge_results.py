"""Join the ball and pose files into one row per frame (phase 4).

Inputs  (see docs/phase4_data_contract.md):
    <video>_ball.csv   from clean_ball_track.py
    <video>_pose.csv   from pose_video.py
Output:
    <video>_merged.csv   video, frame, t, <all ball columns>, <all pose columns>

The two files must follow the contract. Before merging, every pair is CHECKED, and the merge stops with a
clear message if anything is off (it never patches problems silently):
    - same number of rows, frame numbers 0, 1, 2, ... with no gaps, in both files
    - same video name in both files
    - t values agree (within 1 ms) in both files
    - the expected columns are present

Optional --with-hand-distance adds two derived columns for sanity checking, since a ball being dribbled
should be near a wrist:
    wrist_dist_px   distance in pixels from the ball center to the nearest wrist
    nearest_wrist   "left" or "right" (the player's left/right)
They are empty when the ball or the person is missing.

Examples:
    python merge_results.py --ball results/ball_finetuned/IMG_27_ball.csv --pose results/pose/IMG_27_pose.csv --out results/merged
    python merge_results.py --ball-dir results/ball_finetuned --pose-dir results/pose --out results/merged
"""

import argparse
import csv
from pathlib import Path

BALL_KEYS = ["video", "frame", "t", "ball_source"]
POSE_KEYS = ["video", "frame", "t", "person_found", "lm0_x", "lm32_vis"]
LEFT_WRIST, RIGHT_WRIST = 15, 16  # MediaPipe landmark numbers


class ContractError(Exception):
    pass


def read_rows(path):
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], list(reader)


def check_file(name, path, cols, rows, required):
    missing = [c for c in required if c not in cols]
    if missing:
        raise ContractError(f"{name} file {path} is missing columns: {missing}")
    for i, r in enumerate(rows):
        if int(r["frame"]) != i:
            raise ContractError(
                f"{name} file {path}: row {i} has frame {r['frame']}; frames must run 0, 1, 2, ... with no gaps"
            )


def check_pair(ball_path, ball_cols, ball_rows, pose_path, pose_cols, pose_rows):
    check_file("ball", ball_path, ball_cols, ball_rows, BALL_KEYS)
    check_file("pose", pose_path, pose_cols, pose_rows, POSE_KEYS)
    if len(ball_rows) != len(pose_rows):
        raise ContractError(
            f"row counts differ: ball {len(ball_rows)} vs pose {len(pose_rows)} "
            f"({Path(ball_path).name} vs {Path(pose_path).name}); both must equal the video's frame count"
        )
    if ball_rows and ball_rows[0]["video"] != pose_rows[0]["video"]:
        raise ContractError(f"video names differ: {ball_rows[0]['video']} vs {pose_rows[0]['video']}")
    worst = 0.0
    for i, (b, p) in enumerate(zip(ball_rows, pose_rows)):
        d = abs(float(b["t"]) - float(p["t"]))
        worst = max(worst, d)
        if d > 0.001:
            raise ContractError(f"t differs at frame {i}: ball {b['t']} vs pose {p['t']} (more than 1 ms)")
    return worst


def hand_distance(ball, pose):
    """Pixel distance from the ball center to the nearest wrist, or (None, None)."""
    if ball["ball_source"] == "missing" or pose["person_found"] not in ("True", "true", "1"):
        return None, None
    try:
        cx, cy = float(ball["ball_cx"]), float(ball["ball_cy"])
        width, height = cx / float(ball["ball_cx_n"]), cy / float(ball["ball_cy_n"])
        best = None
        for side, idx in (("left", LEFT_WRIST), ("right", RIGHT_WRIST)):
            wx, wy = pose[f"lm{idx}_x"], pose[f"lm{idx}_y"]
            if wx == "" or wy == "":
                continue
            d = ((cx - float(wx) * width) ** 2 + (cy - float(wy) * height) ** 2) ** 0.5
            if best is None or d < best[0]:
                best = (d, side)
        return best if best else (None, None)
    except (ValueError, ZeroDivisionError, KeyError):
        return None, None


def merge_pair(ball_path, pose_path, out_dir, with_hand_distance):
    ball_cols, ball_rows = read_rows(ball_path)
    pose_cols, pose_rows = read_rows(pose_path)
    worst_dt = check_pair(ball_path, ball_cols, ball_rows, pose_path, pose_cols, pose_rows)

    ball_extra = [c for c in ball_cols if c not in ("video", "frame", "t")]
    pose_extra = [c for c in pose_cols if c not in ("video", "frame", "t")]
    fields = ["video", "frame", "t"] + ball_extra + pose_extra
    if with_hand_distance:
        fields += ["wrist_dist_px", "nearest_wrist"]

    video = ball_rows[0]["video"] if ball_rows else Path(ball_path).name.replace("_ball.csv", "")
    out_path = Path(out_dir) / f"{video}_merged.csv"
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    counts = {"detected": 0, "interpolated": 0, "missing": 0}
    person = both = 0
    with open(out_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for b, p in zip(ball_rows, pose_rows):
            row = {"video": b["video"], "frame": b["frame"], "t": b["t"]}
            row.update({c: b[c] for c in ball_extra})
            row.update({c: p[c] for c in pose_extra})
            counts[b["ball_source"]] = counts.get(b["ball_source"], 0) + 1
            has_person = p["person_found"] in ("True", "true", "1")
            person += has_person
            both += has_person and b["ball_source"] != "missing"
            if with_hand_distance:
                d, side = hand_distance(b, p)
                row["wrist_dist_px"] = "" if d is None else round(d, 1)
                row["nearest_wrist"] = "" if side is None else side
            w.writerow(row)

    n = len(ball_rows)
    print(f"{video}: {n} frames | ball: {counts} | person found {person} ({100 * person / max(n, 1):.0f}%) | "
          f"both ball and person {both} ({100 * both / max(n, 1):.0f}%) | max |dt| {worst_dt * 1000:.2f} ms "
          f"-> {out_path}")
    return out_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--ball", help="one <video>_ball.csv")
    ap.add_argument("--pose", help="the matching <video>_pose.csv")
    ap.add_argument("--ball-dir", help="folder of *_ball.csv files")
    ap.add_argument("--pose-dir", help="folder of *_pose.csv files")
    ap.add_argument("--out", default="results/merged", help="output folder")
    ap.add_argument("--with-hand-distance", action="store_true", help="add wrist_dist_px and nearest_wrist")
    args = ap.parse_args()

    pairs = []
    if args.ball and args.pose:
        pairs.append((Path(args.ball), Path(args.pose)))
    elif args.ball_dir and args.pose_dir:
        for b in sorted(Path(args.ball_dir).glob("*_ball.csv")):
            p = Path(args.pose_dir) / b.name.replace("_ball.csv", "_pose.csv")
            if p.exists():
                pairs.append((b, p))
            else:
                print(f"skipping {b.name}: no matching pose file ({p.name})")
    else:
        raise SystemExit("give --ball and --pose, or --ball-dir and --pose-dir")
    if not pairs:
        raise SystemExit("nothing to merge")

    failed = 0
    for b, p in pairs:
        try:
            merge_pair(b, p, args.out, args.with_hand_distance)
        except ContractError as e:
            failed += 1
            print(f"NOT MERGED {b.name}: {e}")
    if failed:
        raise SystemExit(f"{failed} of {len(pairs)} pairs failed the checks")


if __name__ == "__main__":
    main()
