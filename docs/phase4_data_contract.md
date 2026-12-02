# Phase 4 data contract: ball + pose, frame by frame

Both halves of phase 4 write one CSV per video. They are joined on `(video, frame)`. If either side
changes a column name or a rule below, tell the other person first.

## Files (one set per video, in `results/`, not committed to git)

| File | Written by | Rows |
|---|---|---|
| `<video>_ball.csv` | `clean_ball_track.py` (ball side) | one row for **every** frame |
| `<video>_pose.csv` | `pose_video.py` (pose side) | one row for **every** frame |
| `<video>_merged.csv` | merge script (both) | one row for **every** frame |

`<video>` is the clip name without extension, for example `IMG_27`.

## Conventions (both sides must follow these)

1. **Frames** are numbered from **0** in the original video, every frame, none skipped.
   The number of rows equals the video's frame count (`cv2.CAP_PROP_FRAME_COUNT`).
2. **Time:** `t = frame / fps` in seconds, rounded to 4 decimals. `fps` comes from the video file.
3. **Orientation:** frames are exactly as OpenCV decodes them. The clips are portrait (about 2160 wide
   and 3840 tall); do not rotate or crop.
4. **Left and right** mean the **player's** left and right (MediaPipe's meaning). On a front-facing
   camera the player's left appears on the **right** side of the image.
5. **Coordinates:** pixels are in the **original** frame. Columns ending in `_n` are normalized to 0..1
   (x divided by width, y divided by height). Pose landmarks are normalized only.
6. **A frame with no result still gets a row.** Ball: `ball_source = missing` and empty ball columns.
   Pose: `person_found = False` and empty landmark columns. Never drop rows.
7. **Never guess silently.** Anything filled in (not seen by the model) must be marked as such.

## Ball file: `<video>_ball.csv`

Columns, in this order:

`video, frame, t, ball_source, ball_segment, src_track_id, ball_conf, ball_x1, ball_y1, ball_x2, ball_y2, ball_cx, ball_cy, ball_w, ball_h, ball_cx_n, ball_cy_n`

| Column | Meaning |
|---|---|
| `ball_source` | `detected` (the model saw the ball), `interpolated` (a gap of at most 10 frames filled in between two detections), or `missing` (no ball) |
| `ball_segment` | counts up (0, 1, 2, ...) after a long gap or a jump; one number per stretch where the ball was followed |
| `src_track_id` | the tracker's own ID for that box. It fragments a lot, so do not rely on it. Empty for interpolated frames |
| `ball_conf` | the model's confidence, 0..1. Empty for interpolated frames. Use it to ignore weak detections |
| `ball_x1..y2` | box corners, original-frame pixels |
| `ball_cx, ball_cy, ball_w, ball_h` | box center and size, pixels |
| `ball_cx_n, ball_cy_n` | box center, normalized 0..1 |

How the ball files were produced:
- Model: `yolo26m_v1` fine-tuned `best.pt`, confidence 0.15, image size 1280, every frame (stride 1), ByteTrack.
- Cleanup (`clean_ball_track.py`): boxes smaller than 0.5 times or larger than 3 times the clip's main ball
  size are dropped (background balls, false hits); one box per frame is chosen by confidence and closeness
  to the previous position; gaps of up to 10 frames are interpolated; a new segment starts after a gap
  longer than 90 frames or a large jump.
- No hand-drawn ground truth exists for these clips, so a `detected` box is **not** guaranteed to be on
  the ball. Check `ball_conf`.

## Pose file: `<video>_pose.csv` (spec for the pose side)

Columns, in this order:

`video, frame, t, person_found`, then for each landmark `i` from 0 to 32: `lm{i}_x, lm{i}_y, lm{i}_z, lm{i}_vis`

| Column | Meaning |
|---|---|
| `person_found` | `True` if MediaPipe found a person in this frame |
| `lm{i}_x`, `lm{i}_y` | landmark position, normalized 0..1 (x across the width, y down the height) |
| `lm{i}_z` | MediaPipe's depth value (relative to the hips; smaller is closer to the camera) |
| `lm{i}_vis` | MediaPipe's visibility score, 0..1 |

- 33 landmarks, numbered as in MediaPipe Pose (0 nose, 11 left shoulder, 12 right shoulder, 13 left elbow,
  14 right elbow, 15 left wrist, 16 right wrist, 23 left hip, 24 right hip, 25 left knee, 26 right knee,
  27 left ankle, 28 right ankle, 29 left heel, 30 right heel, 31 left foot index, 32 right foot index).
- Use MediaPipe's **video** running mode with the frame timestamp in milliseconds (it must keep increasing).
- Downscaling frames before pose is fine (about 1280 on the long side) as long as the aspect ratio is kept,
  because the output is normalized.
- Keep one person. If several are found, pick the largest, or the one closest to the ball.

## Merged file: `<video>_merged.csv`

One row per frame: `video, frame, t`, then all the ball columns (from `ball_source` on), then all the
pose columns (from `person_found` on). Merge on `(video, frame)`.

## Checks before anything is called done

- [ ] Row count equals the video's frame count, in every file.
- [ ] `frame` runs 0, 1, 2, ... with no gaps, and `t` rises by 1/fps.
- [ ] For one frame, draw the pose and the ball box on the saved image: both sit where they should.
- [ ] On IMG_27, the ball keeps one segment for the whole clip.
- [ ] No row is dropped for a missing ball or missing person.

## Known limits

- The ball can be missing (out of frame, hidden) or wrong (one wrong box was seen in a spot check on
  IMG_01, near the end, when the ball is right at the camera).
- `ball_segment` rarely goes above 0 with the current settings, so treat runs of `ball_source = missing`
  as the signal that the ball was lost.
