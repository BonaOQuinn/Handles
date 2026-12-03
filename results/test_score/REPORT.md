# Test-score report: fine-tuned vs pretrained ball detector

Date: 2026-12-01. Settings are in `SETTINGS.md`; raw output is in `run_log.txt`.

## 1. What was tested
- **Fine-tuned model:** `best.pt` from run `yolo26m_v1` (YOLO26-medium fine-tuned on Roboflow version 1: 750 train, 150 valid images; per the checkpoint: 50 epochs max, patience 15, imgsz 1280, batch 4, seed 0).
- **Pretrained model:** `yolo26m.pt` keeping only COCO class 32 ("sports ball").
- **Data:** Roboflow version 2 test split, **349 images** from 6 videos (IMG_39 to IMG_44). The brief expected 180 images (30 per video); the project owner chose to use all 349. The labels were confirmed finished and frozen. 346 images have one ball box and 3 are labeled "no ball".
- **Settings, fixed in advance:** `--conf 0.25 --iou 0.5 --imgsz 1280`, run on CPU. A prediction counts as correct if it overlaps the hand-drawn box with IoU of at least 0.5.

## 2. Results

| Metric | Pretrained | Fine-tuned |
|---|---|---|
| Precision | 0.9799 | 0.9856 |
| Recall | 0.9855 | 0.9913 |
| F1 | 0.9827 | 0.9885 |
| Mean IoU of matches | 0.9113 | 0.9071 |
| Ball-found rate (346 images with a ball) | 0.9855 | 0.9913 |
| False-alarm rate on the 3 no-ball images | 0.3333 (1 of 3) | 0.6667 (2 of 3) |
| True positives / false positives / misses | 341 / 7 / 5 | 343 / 5 / 3 |

## 3. Per video

| Video | Images | With ball | Pretrained: found / false boxes / missed | Fine-tuned: found / false boxes / missed |
|---|---|---|---|---|
| IMG_39 | 69 | 69 | 67 / 5 / 2 | 67 / 2 / 2 |
| IMG_40 | 48 | 48 | 48 / 0 / 0 | 48 / 0 / 0 |
| IMG_41 | 60 | 60 | 60 / 0 / 0 | 60 / 0 / 0 |
| IMG_42 | 54 | 54 | 54 / 0 / 0 | 54 / 0 / 0 |
| IMG_43 | 44 | 44 | 44 / 0 / 0 | 44 / 0 / 0 |
| IMG_44 | 74 | 71 | 68 / 2 / 3 | 70 / 3 / 1 |

## 4. What the numbers mean
Both models score very high on this test set. The fine-tuned model is ahead by 2 more balls found, 2 fewer false boxes and 0.6 points of F1 out of 349 images, while its matches overlap the labels slightly less well (0.907 vs 0.911). **That difference is noise.** On this data fine-tuning made no clear difference. The test set does not show a benefit, and it was also too easy to show one: in four of the six videos (206 images) both models were perfect.

## 5. Where it fails
All errors come from IMG_39 and IMG_44. For the fine-tuned model (5 images, listed in `failures.csv`):
- **Ball cut off at the frame edge:** IMG_39_f000536 (missed) and IMG_39_f000544 (ball split into two small boxes).
- **Motion blur with a loose label:** IMG_44_f000320 (the label box is wider than the blurred ball).
- **Ball mostly hidden, labeled "no ball":** IMG_44_f000160 and IMG_44_f000184. The model boxed a blurred, partly visible ball. These are borderline labeling calls, not clear model errors.

These groups come from looking at the pictures. They are small groups of one or two images, so treat them as examples, not as patterns.

## 6. Limits and cautions
- Only 6 videos and 349 images, and neighbouring frames in one video are similar to each other, so the images are not independent.
- The test set has **349 images, not the planned 180**. Counts per video are uneven (44 to 74).
- Only **3 images have no ball**, so the false-alarm rate rests on 3 images and says very little. Two of the fine-tuned model's false boxes are on borderline-null frames.
- No agreement check between two labelers was done. The test labels were not independently verified, so labeling consistency is unmeasured. An earlier version of this report said the check had been done, which was incorrect.
- The scores measure image-level detection, **not tracking quality**.
- The pretrained model scored almost as well as the fine-tuned one, which usually means the test frames are easy (a large, clear ball in simple scenes). The test therefore says little about harder footage.
- No leakage was found: no test frame appears in train or valid, by frame name or by identical image bytes. I cannot verify from outside Colab what the original training run saw; the checkpoint records version 1 (which has no test split).
- The checkpoint says `batch=4`, while the notebook says `batch=8`. This does not affect scoring.
- Settings were fixed in advance and each model was scored **once**. There were no reruns.

## 7. Anything surprising or unresolved
- The untrained COCO model nearly matches the fine-tuned one. I looked at 14 pictures; the label boxes look hand-drawn, not machine-generated, which argues against labels coming from a model. That is an impression from a small sample, not proof.
- 36 train label files and 1 valid file contain polygon outlines, not boxes. Training used them as they were (Ultralytics converts them to boxes); the test labels contain none.
- `run_log.txt` is unedited and includes progress-bar text from the `yolo26m.pt` download.
