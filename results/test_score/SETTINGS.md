# Test-score settings (fixed before scoring; do not change)

- Date: 2026-12-01
- Fine-tuned weights: `C:\Users\brian\Downloads\best.pt` (run `yolo26m_v1`, trained on Roboflow version 1 train split; per checkpoint: epochs=50, patience=15, imgsz=1280, batch=4, seed=0)
- Pretrained baseline: `yolo26m.pt` with `--coco` (COCO class 32 "sports ball" only)
- Roboflow workspace/project: `bona-o-quinn` / `ball-tracking-dataset`
- Dataset version: 2 (exported 2026-12-02 03:27 GMT per its README), local copy `C:\Users\brian\data\ball_v2`
- Test images: all **349** in `test/images` (brief expected 180; the project owner explicitly chose to use all of them)
- Scoring flags: `--conf 0.25 --iou 0.5 --imgsz 1280`
- `eval_detector.py` last commit: `bf0699b` (unmodified, no local changes)
- Hardware: CPU only (no GPU)
- Gate 0: test labels confirmed finished and frozen; chosen run confirmed. The IMG_39 agreement check was **not** done (corrected after scoring; an earlier version of this line said it was).
