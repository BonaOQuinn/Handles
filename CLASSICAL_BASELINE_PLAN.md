# Classical baseline: step by step (for Brian)

**Due: the project is due Monday Dec 7. Aim to send results Sunday night.** About 3 hours of work.

## What you are doing, in plain words

Our two deep models (YOLO) find the basketball using what they learned from data. The course also
wants a **classical** method, with no learning, to compare against. Ours is simple: *find the
orange-brown, round blob.* The code is already written in `classical_baseline.py`. Your job is to
choose good settings, score it once on the test set, look at where it fails, and write it up.

You do **not** need to write the detector. You do need to understand it, because you will explain it.

**How it works:** shrink the image, blur it, convert to HSV color, keep pixels in the ball's color
range, clean up the mask, find blobs, keep the roundest blob of a sensible size.

## Rules (do not break these)

1. Choose settings using **valid** images only. Never use test to choose anything.
2. Score **test once**. The script refuses a second run. If something goes wrong, message Bona.
3. Do not edit test labels, `eval_detector.py` or `map_eval.py`.
4. Do not commit pictures, the dataset or model files.

If you use a coding agent, give it this whole file and tell it to stop at every **STOP**.

---

## Step 1: Get the code (10 min)

```bash
git fetch
git checkout classical-baseline
pip install ultralytics opencv-python numpy
```
You should now see `classical_baseline.py`, `eval_detector.py` and `map_eval.py`.

## Step 2: Find your data (5 min)

Use the same version 2 dataset you downloaded for the test score, probably
`C:/Users/brian/data/ball_v2`. It must contain `train`, `valid` and `test` folders.
Below, replace `DATA` with that path.

## Step 3: First run with default settings (5 min)

```bash
python classical_baseline.py valid --data DATA
```
You get precision, recall, F1, mean IoU and mAP. Expect an F1 of roughly **0.7**. Write it down.

- **Precision:** of the boxes it drew, how many were on the ball.
- **Recall:** of the balls, how many it found.
- **F1:** one number combining the two. **We pick settings by F1.**
- **IoU:** how tightly a box fits (1.0 is perfect). A box counts as correct at 0.5 or more.

## Step 4: Try one setting at a time (10 min)

```bash
python classical_baseline.py tune --data DATA
```
It takes about a minute and saves `results/classical/val_sweep.csv`. **That file is our
"hyperparameter sensitivity" result for the report.** For each setting, note which value gave the
best F1.

| Setting | What it does |
|---|---|
| `h_hi` | upper limit of the ball's hue; lower is stricter |
| `s_min` | how colorful a pixel must be; higher removes wood floor and skin |
| `v_min` | how bright a pixel must be |
| `blur` | smoothing before the color step |
| `kernel` | size of the clean-up step that removes specks and fills the ball's seams |
| `min_area` | smallest blob allowed |
| `min_circ` | how round a blob must be |

## Step 5: Combine the best values (30 to 45 min)

Settings interact, so try combinations on valid. Example:
```bash
python classical_baseline.py valid --data DATA --set s_min=110 kernel=11
python classical_baseline.py valid --data DATA --set s_min=110 kernel=11 h_hi=14
```
Keep a small table of what you tried and the F1. Stop after about 10 tries, or when F1 stops
improving by more than 0.01.

## Step 6: Look at the pictures (20 min)

Freeze your best combination (use your own values):
```bash
python classical_baseline.py freeze --set s_min=110 kernel=11 h_hi=14
python classical_baseline.py show --data DATA --split valid
```
Open `results/classical/examples/`. Each picture shows the image on the left (green = true box,
red = detector) and the color mask on the right (white = pixels it thinks are ball-colored).
The mask shows **why** it fails: skin or wood also white, the ball too dark, hands splitting the ball.

**STOP.** Send Bona your settings, the valid F1 and two pictures before scoring test.

## Step 7: Score the test set, once (5 min)

```bash
python classical_baseline.py test --data DATA
```
It saves `results/classical/test.json` and `test_images.csv`. Whatever the number is, that is the
result. A low score is fine and expected: it shows what deep learning adds.

## Step 8: Test examples (15 min)

```bash
python classical_baseline.py show --data DATA --split test
```
Pick 2 successes and 3 failures. For each failure write one sentence on the cause, using the mask.

## Step 9: Write it up (45 min)

Fill in the blanks. Change anything that is not true of what you did.

**Method paragraph**
> As a classical baseline we detect the ball by color and shape. Each image is resized to a longest
> side of 960 pixels, smoothed with a Gaussian filter, and converted to HSV. Pixels with hue between
> [h_lo] and [h_hi], saturation above [s_min] and value above [v_min] are kept. The mask is cleaned by
> morphological opening and closing with an elliptical [kernel]-pixel kernel. For each external
> contour we require an area between [min_area] and [max_area] of the image and a convex-hull
> circularity of at least [min_circ]. The single contour with the highest score (circularity times the
> fraction of its enclosing circle that it fills) is reported. Settings were chosen on the validation
> set by F1; the test set was scored once.

**Results paragraph**
> On the 349 test images the classical method reached precision [P], recall [R], F1 [F1], mean IoU
> [IoU], mAP@50 [m50] and mAP@50-95 [m95], compared with F1 0.983 for the pretrained and 0.989 for the
> fine-tuned detector. On validation, the setting with the largest effect was [name]: F1 ranged from
> [low] to [high]. It fails mainly when [cause 1] and [cause 2].

**References (check each one online before using it)**
- A. R. Smith, "Color gamut transform pairs," SIGGRAPH, 1978. (HSV color)
- S. Suzuki and K. Abe, "Topological structural analysis of digitized binary images by border following," 1985. (contours)
- J. Serra, *Image Analysis and Mathematical Morphology*, Academic Press, 1982. (clean-up step)
- G. Bradski, "The OpenCV library," Dr. Dobb's Journal, 2000.

**Limit to mention:** validation boxes were first drawn by a pretrained model and then corrected.

## Step 10: Share it (10 min)

```bash
git add results/classical/settings.json results/classical/val_sweep.csv results/classical/test.json results/classical/test_images.csv
git commit -m "Classical baseline results"
git push
```

## What to send Bona

- [ ] The six test numbers (precision, recall, F1, IoU, mAP@50, mAP@50-95)
- [ ] Your final settings and which setting mattered most
- [ ] 2 success and 3 failure pictures, with one sentence each
- [ ] The two paragraphs and your checked references

## If something breaks

| Problem | Fix |
|---|---|
| `git checkout classical-baseline` fails | Ask Bona whether the branch was pushed |
| `No module named ...` | Run the `pip install` line in Step 1 again |
| `--data is required` or a path error | Use the full path with forward slashes |
| `test.json already exists` | Test was already scored. Do not delete it; message Bona |
| F1 is near 0 | A setting is too strict. Run `show` and look at the mask |

**Not needed:** the Kalman-filter tracker mentioned in the sprint plan was optional. Skip it.
