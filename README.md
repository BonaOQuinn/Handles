# HandleWork: basketball detection and tracking from a phone camera

We compare three ball detectors (a classical color-and-shape method, a COCO-pretrained
YOLO26-medium, and the same model fine-tuned on our frames) and turn video detections into one ball
position per frame.

## Setup

Python 3.11 or newer (we used 3.14 on Windows).

```bash
python -m venv env
env\Scripts\activate            # macOS/Linux: source env/bin/activate
pip install -r requirements.txt
```
All commands are run from the repository folder. The pretrained weights `yolo26m.pt` download
automatically on first use.

## Data and weights (not in this repository)

The videos and images show real people, so they are not public.

- **Dataset:** Roboflow export, version 2, YOLOv8 format, with `train/` (750), `valid/` (150) and
  `test/` (349 images) folders. Below it is written `DATA`.
- **Fine-tuned weights:** `best.pt` from run `yolo26m_v1` (about 44 MB), SHA-256
  `4d13c3953bc9530005f3de1e00e168c54ea19a20e8d46e1e2c1a3d3c6bf247a1`. Below it is `BEST`.

Ask the authors for both. The splits were made by whole video.

## Scripts

| Step | Script |
|---|---|
| **Training** | `train.py` |
| **Evaluation** | `eval_detector.py` (precision, recall, F1, IoU), `map_eval.py` (mAP) |
| **Visualization** | `visualize.py` |
| Classical baseline | `classical_baseline.py` |
| Video tracking | `ball_benchmark.py`, `clean_ball_track.py` |
| Dataset preparation | `sample_frames.py`, `frame_picker.py`, `select_subset.py`, `prefill_labels.py` |
| Pose demo (future work) | `main.py` (webcam) |

Every script lists its options with `--help`.

## Reproducing the results

### 1. Train (GPU)
```bash
python train.py --data DATA
```

### 2. Test set: pretrained and fine-tuned
```bash
python eval_detector.py --weights BEST --images DATA/test/images
python eval_detector.py --weights yolo26m.pt --coco --images DATA/test/images
python map_eval.py --weights BEST --images DATA/test/images
python map_eval.py --weights yolo26m.pt --coco --images DATA/test/images
```
`--coco` keeps only COCO class 32, "sports ball". Defaults: confidence 0.25, IoU 0.5, image size
1280. The saved outputs of our runs are in `results/test_score/` and `results/map/`.

### 3. Image-size study (validation)
Run `map_eval.py` on `DATA/valid/images` with `--imgsz 640`, `960` and `1280`.

### 4. Classical baseline
```bash
python classical_baseline.py tune --data DATA
python classical_baseline.py freeze --set s_min=110 h_hi=14
python classical_baseline.py test --data DATA
```
`test` refuses to run if `results/classical/test.json` already exists, because the test set is
scored once. To reproduce in a fresh copy, remove that file first.

### 5. Video tracking and cleanup
```bash
python ball_benchmark.py VIDEOS --model BEST --stride 1 --no-video --out runs/tracking
python clean_ball_track.py --detections-dir runs/tracking/<run folder> --videos-dir VIDEOS --out results/ball
```
`VIDEOS` is a folder of clips. `clean_ball_track.py` writes one row per frame, marking each as
detected, interpolated or missing.

### 6. Look at the results
```bash
python visualize.py images --weights BEST --data DATA --split test
python visualize.py track --video VIDEOS/clip.mov --ball results/ball/clip_ball.csv --out clip_track.mp4
```

## Notes on interpreting the numbers

- Validation boxes were initialized from the pretrained model's predictions and then corrected, so
  validation scores are optimistic. Compare models on the test set.
- Test labels were drawn by hand by one annotator.
- Detection rates on unlabeled videos are not accuracy.
