# Brief for the coding agent: score the fine-tuned ball detector on the test set

**Read this whole file before doing anything.** You are helping a student who has not tested a
machine-learning model before. Your human partner (called "the reviewer" below) must review your work
at every **REVIEW GATE**. Do not continue past a gate until the reviewer has said so in their own words.

## Fill in before starting (the project owner fills these in)

| Item | Value |
|---|---|
| Fine-tuned weights (`best.pt`) | Google Drive: `My Drive / handles / finetune / yolo26m_v1 / weights / best.pt` (in Colab: `/content/drive/MyDrive/handles/finetune/yolo26m_v1/weights/best.pt`). The reviewer must be given access to this file; download it to a local folder outside the repo if scoring locally. |
| Roboflow workspace / project | `bona-o-quinn` / `ball-tracking-dataset` |
| Dataset version that contains the 349 test images | `2` (Roboflow dataset version 2; use `.version(2)`) |
| Run folder name of the chosen training run | `yolo26m_v1` (50 epochs, trained on Roboflow dataset version 1: 750 train / 150 val images) |

If any value is still a `<FILL IN>`, stop and ask the reviewer.

## Getting the model file from Google Drive (do this first)

The trained model lives in the project owner's Google Drive and has been **shared with the reviewer's
Google account**. It appears in the reviewer's Drive under **Shared with me**, as a folder named
`finetune` or `yolo26m_v1` (the owner may have shared either one). The reviewer connects **their own
agent to Google Drive** so the agent can find and download it. Do this:

1. **The reviewer connects Google Drive to their agent** (the agent app's connectors / integrations
   settings), signing in with the **same Google account the folder was shared with**. The reviewer
   completes the sign-in and any permission screens themselves. The agent must never ask for, receive or
   store a password or token.
2. **The agent searches Drive** for a folder named `yolo26m_v1` or `finetune` in the **Shared with me**
   area (not My Drive), and lists the folder's contents. It should find `weights/best.pt`,
   `results.csv` and `args.yaml`. If nothing is found, **stop**: tell the reviewer to open Drive in a
   browser, check **Shared with me**, and ask the project owner to re-share. Do not search other
   people's files or other folders.
3. **Check it is the right model before downloading.** Read `args.yaml` and confirm it says
   `model: yolo26m.pt`, `epochs: 50`, `imgsz: 1280`, and `name: yolo26m_v1`. Confirm `results.csv`
   has 50 epochs. `best.pt` should be about **44 MB** (44,085,657 bytes). If anything differs, stop and
   tell the reviewer.
4. **Download only `best.pt`** to a folder **outside the git repo** (for example `~/models/yolo26m_v1/`).
   Record the file size and its SHA-256 checksum (`certutil -hashfile best.pt SHA256` on Windows) in
   `results/test_score/SETTINGS.md` later (Step 3).
5. **Read-only.** Do not edit, move, rename, delete or re-share anything in Drive. If the agent's Drive
   connection cannot download a binary file, the reviewer downloads `best.pt` manually from the Drive
   website (right-click, Download) and tells the agent where it is.

The agent then uses the **local path of the downloaded `best.pt`** wherever this brief says
`<BEST_PT_PATH>`.

## What we are trying to do, in plain words

We trained a model (YOLO26-medium, fine-tuned) to find a basketball in an image. We want to know how
good it really is. To find out fairly we show it **349 images it has never seen**, whose ball boxes were
**drawn by hand by people**, and we compare the model's boxes with the hand-drawn ones. This is the
**test score**. We also score the original, non-fine-tuned model in exactly the same way, so we can say
whether fine-tuning helped.

## Words you and the reviewer need

- **Ground truth (GT)**: the hand-drawn box. We treat it as the right answer.
- **IoU** (overlap): how much a predicted box overlaps the GT box, from 0 (none) to 1 (identical).
  We count a prediction as correct if IoU is at least 0.5.
- **TP / FP / FN**: true positive = a correct box. False positive = a box where there is no ball (or a
  wrong place). False negative = a ball the model missed.
- **Precision** = TP / (TP + FP): of the boxes the model drew, how many were right.
- **Recall** = TP / (TP + FN): of the real balls, how many it found.
- **F1**: one number combining precision and recall.
- **Test set**: images used once, at the end. **If the settings or the model are changed after looking
  at the test score, the score stops being fair.** That is why the rules below are strict.

## Hard rules (never break these)

1. **Run the final scoring once.** Do not change the model, thresholds, image size or labels after you
   have seen a test score. If you find a bug and must rerun, write down what the bug was and tell the
   reviewer; do not quietly rerun until the numbers look better.
2. **Never edit, relabel, add or delete test labels or images.** If a label looks wrong, list it for
   the reviewer; do not fix it.
3. **Never change `eval_detector.py`'s scoring logic.** If you think it has a bug, stop and report it.
4. **Settings are fixed in advance:** `--conf 0.25 --iou 0.5 --imgsz 1280`. Do not tune them on test data.
5. **Do not commit, push, merge, force-push or delete anything** without the reviewer's explicit yes,
   given after they have seen the exact files and the `git diff --stat`.
6. **Never put secrets in files.** The Roboflow API key must come from the environment or Colab Secrets.
7. **Never commit** images, videos, model weights (`*.pt`), the dataset folder, or `results/` items
   larger than a few hundred KB.
8. **If anything is unexpected, stop and ask.** Do not work around it.

---

## STEP 0: Check the starting conditions (REVIEW GATE 0)

Ask the reviewer to confirm each of these in writing before you do anything else:

- [ ] The test labels are **finished and frozen** (nobody is still drawing or editing them).
- [ ] The agreement check on the 30 test images the project owner picked has been done (or the project owner has said it is skipped).
- [ ] The Roboflow dataset version above includes the 349 test images.
- [ ] The weights path above is the run the project owner chose.
- [ ] `eval_detector.py` is in the repo (`git pull` first). If it is missing, stop and tell the reviewer.

**STOP. Show the reviewer this checklist and wait for their answer.**

## STEP 1: Get the data and the code

1. `git pull`. Confirm `eval_detector.py` exists and read it fully before using it.
2. Download the test images and labels from Roboflow dataset version `<N>` in **YOLOv8** format.
   Either: (a) the reviewer downloads the zip from the Roboflow website and unzips it into a new folder
   outside the repo, or (b) use the Roboflow Python package with the API key stored in an environment
   variable or Colab Secret. Do not paste the key into a file or the chat.
3. Put it in a folder such as `~/data/ball_v<N>/` (outside the git repo).

## STEP 2: Check the data before using it (REVIEW GATE 1)

Write a short script `results/test_score/check_data.py` and run it. It must print:

1. Number of images in `test/images`. **Expected: 349.**
2. Number of label files in `test/labels`, and number of images **without** a label file. (Images with
   no label file are treated as "no ball in view". Compare this number with how many images the labelers
   marked as null in Roboflow. If it is very different, something is wrong.)
3. For every label file: every line has 5 numbers, class id is 0, all coordinates are between 0 and 1,
   and there is at most 1 box per image. List any file that breaks a rule.
4. Images per video (the part of the filename before `_f`). **Expected: 6 videos (IMG_39 to IMG_44) with
   IMG_39: 69, IMG_40: 48, IMG_41: 60, IMG_42: 54, IMG_43: 44, IMG_44: 74 (total 349).**
5. **Leakage check:** the set of test file names must not overlap with `train` or `valid` file names.
   Roboflow adds `.rf.<hash>` to exported file names, so strip everything from `.rf.` onward before
   comparing. Expected overlap: 0.

**STOP. Show the reviewer the printed output. Do not continue until they say the numbers look right.**
If a number is not what is expected, say so plainly; do not explain it away.

## STEP 3: Fix the settings in writing

Create `results/test_score/SETTINGS.md` containing: the weights path, the Roboflow version number,
`conf=0.25`, `iou=0.5`, `imgsz=1280`, the date, and the git commit hash of `eval_detector.py`
(`git log -1 --format=%h -- eval_detector.py`). Show it to the reviewer. From now on these do not change.

## STEP 4: Score both models, once

Use a GPU if you can (Colab T4); on a CPU this takes roughly 10 to 20 minutes for both models. Run exactly:

```bash
python eval_detector.py --weights <BEST_PT_PATH> --images <DATA>/test/images \
    --conf 0.25 --iou 0.5 --imgsz 1280 \
    --out-json results/test_score/ft_test.json --out-csv results/test_score/ft_test_images.csv

python eval_detector.py --weights yolo26m.pt --coco --images <DATA>/test/images \
    --conf 0.25 --iou 0.5 --imgsz 1280 \
    --out-json results/test_score/pre_test.json --out-csv results/test_score/pre_test_images.csv
```

`--coco` makes the original model keep only COCO's "sports ball" class. Copy the full printed output
into `results/test_score/run_log.txt`. Do not rerun to "see if it changes."

## STEP 5: Look at the pictures (REVIEW GATE 2)

Numbers can hide mistakes (for example a label file that is in the wrong format). Write a small script
`results/test_score/draw_examples.py` that saves images with the **GT box in green** and the
**fine-tuned model's boxes in red**, for:

- 6 randomly chosen test images (use a fixed random seed and state it),
- the 6 images with the worst result for the fine-tuned model (missed ball or false box),
- 3 images that have no ball in the label.

Save them to `results/test_score/examples/`. **STOP. Ask the reviewer to open at least 10 of these and
tell you whether (a) the green boxes sit on the ball and (b) the red boxes look sensible.** If the green
boxes are in the wrong place, the scoring is not trustworthy: stop and report.

## STEP 6: Per-video breakdown and failure list

From the two `_images.csv` files, make a table by video (IMG_39 to IMG_44): images, images with a ball,
balls found, false boxes, for both models. Then list the file names where the fine-tuned model missed the
ball (FN) or drew a wrong box (FP). Save as `per_video.csv` and `failures.csv`. Group the failures by what
you see in the pictures (blur, ball hidden, ball at the edge, a second ball, wrong object) when you look
at them with the reviewer; do not guess from the numbers alone.

## STEP 7: Write the report (REVIEW GATE 3)

Create `results/test_score/REPORT.md` with these sections, in plain language a student can follow:

1. **What was tested** (model, data, 349 images from 6 videos, settings).
2. **Results table**: precision, recall, F1, mean IoU of matches, ball-found rate, false-alarm rate, for
   the pretrained and the fine-tuned model, side by side.
3. **Per-video table.**
4. **What the numbers mean**, in two or three sentences. Say clearly whether fine-tuning helped, hurt or
   made no clear difference. Differences of a point or two on 349 images are **noise**; say so.
5. **Where it fails**, with a few example file names.
6. **Limits and cautions**: only 6 videos and 349 images; images in one video are similar to each
   other; the scores measure image-level detection, **not** tracking quality; settings were fixed in
   advance and the test was run once (or: list every rerun and why).
7. **Anything surprising or unresolved.**

**STOP. Give the reviewer the report and wait. They must read it, check it against the output and
pictures, and say what to change.** Do not soften bad results and do not round up good ones.

## STEP 8: Commit only what the reviewer approves (REVIEW GATE 4)

1. Create a **new branch** `test-score-results`. Never commit to `main`.
2. Stage only small text files: `REPORT.md`, `SETTINGS.md`, `run_log.txt`, `ft_test.json`, `pre_test.json`,
   `per_video.csv`, `failures.csv`, `check_data.py`, `draw_examples.py`. (The example pictures stay out of
   git unless the reviewer says otherwise, since they show people.)
3. Run `git status` and `git diff --cached --stat` and show them to the reviewer.
4. **Only after the reviewer says "yes, commit"**: commit with a clear message. **Only after they say
   "yes, push"**: `git push -u origin test-score-results`. Do not open or merge a pull request, and do
   not force-push. The project owner reviews and merges.

## If something goes wrong

- Counts do not match, a script crashes, or the numbers look impossible (for example a perfect 1.0, or 0.0):
  stop, show the reviewer the exact output, and wait. Do not patch around it.
- A perfect or near-perfect score is a **warning sign**, not good news. Check for leakage (test images also
  in train) and for labels that came from the same model.
