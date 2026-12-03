"""Gate 1 data checks for the test set. Read-only: never modifies any file."""
import hashlib, re, sys, collections
from pathlib import Path

root = Path(sys.argv[1])
IMG = {".jpg", ".jpeg", ".png"}

def base(name):  # strip Roboflow's ".rf.<hash>" suffix and extension
    s = Path(name).stem
    return re.sub(r"_(jpg|jpeg|png)\.rf\.[0-9a-f]+$", "", s)

def imgs(split):
    return sorted(p for p in (root / split / "images").iterdir() if p.suffix.lower() in IMG)

test = imgs("test")
lab_dir = root / "test" / "labels"
labs = sorted(lab_dir.glob("*.txt"))
print(f"1. test images: {len(test)}   (brief expected 180)")
stems = {p.stem for p in test}
missing = [p.name for p in test if not (lab_dir / f"{p.stem}.txt").exists()]
orphan = [l.name for l in labs if l.stem not in stems]
empty = [l.name for l in labs if not l.read_text().strip()]
print(f"2. label files: {len(labs)}; images without label file: {len(missing)}; label files without image: {len(orphan)}; empty label files (null): {len(empty)}")
bad, multi, boxes = [], [], 0
for l in labs:
    rows = [r.split() for r in l.read_text().splitlines() if r.strip()]
    if len(rows) > 1: multi.append((l.name, len(rows)))
    boxes += len(rows)
    for r in rows:
        try:
            ok = len(r) == 5 and r[0] == "0" and all(0 <= float(x) <= 1 for x in r[1:])
        except ValueError:
            ok = False
        if not ok:
            bad.append((l.name, len(r), " ".join(r)[:60])); break
print(f"3. total boxes: {boxes}; files breaking the 5-number/class 0/0-1 rule: {len(bad)}; files with >1 box: {len(multi)}")
for b in bad[:20]: print("   BAD:", b)
for m in multi[:20]: print("   MULTI:", m)
c = collections.Counter(re.match(r"(IMG_\d+)", p.name).group(1) for p in test)
print("4. images per video:", dict(sorted(c.items())), "(brief expected 6 videos x 30)")
bases = [base(p.name) for p in test]
print(f"   unique frame names in test: {len(set(bases))} of {len(bases)} images")
dups = [k for k, v in collections.Counter(bases).items() if v > 1]
print(f"   frame names appearing more than once in test: {len(dups)}", dups[:5])
for s in ("train", "valid"):
    o = set(bases) & {base(p.name) for p in imgs(s)}
    print(f"5. leakage vs {s} (frame-name overlap): {len(o)}", sorted(o)[:5])
h = lambda p: hashlib.md5(p.read_bytes()).hexdigest()
th = {h(p) for p in test}
for s in ("train", "valid"):
    print(f"   leakage vs {s} (identical image bytes): {len(th & {h(p) for p in imgs(s)})}")
