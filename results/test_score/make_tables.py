"""Build per_video.csv and failures.csv from the two per-image result CSVs (no rescoring)."""
import csv, re, collections
def load(f): return list(csv.DictReader(open(f)))
ft, pre = load("ft_test_images.csv"), load("pre_test_images.csv")
vid = lambda r: re.match(r"(IMG_\d+)", r["image"]).group(1)
def agg(rows):
    d = collections.defaultdict(lambda: dict(images=0, with_ball=0, found=0, fp=0, fn=0))
    for r in rows:
        a = d[vid(r)]; a["images"] += 1
        if int(r["gt_boxes"]): a["with_ball"] += 1; a["found"] += 1 if int(r["tp"]) else 0
        a["fp"] += int(r["fp"]); a["fn"] += int(r["fn"])
    return d
A, B = agg(pre), agg(ft)
with open("per_video.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["video", "images", "images_with_ball", "pre_found", "pre_false_boxes", "pre_missed", "ft_found", "ft_false_boxes", "ft_missed"])
    for v in sorted(A):
        w.writerow([v, A[v]["images"], A[v]["with_ball"], A[v]["found"], A[v]["fp"], A[v]["fn"], B[v]["found"], B[v]["fp"], B[v]["fn"]])
pre_by = {r["image"]: r for r in pre}
with open("failures.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["image", "video", "gt_boxes", "ft_pred_boxes", "ft_fp", "ft_fn", "type", "pretrained_fp", "pretrained_fn", "cause_from_looking"])
    for r in ft:
        if int(r["fp"]) or int(r["fn"]):
            t = "+".join(x for x, k in (("FP", "fp"), ("FN", "fn")) if int(r[k]))
            p = pre_by[r["image"]]
            w.writerow([r["image"].split("_jpg")[0], vid(r), r["gt_boxes"], r["pred_boxes"], r["fp"], r["fn"], t, p["fp"], p["fn"], ""])
