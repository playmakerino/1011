"""Thong nhat cach goi trong cac file dich tay. py -I fix_terms.py <manual_dir> <cu>=<moi> ..."""
import glob, os, sys

d, pairs = sys.argv[1], [a.split("=", 1) for a in sys.argv[2:]]
for p in sorted(glob.glob(os.path.join(d, "tr_*.out.json"))):
    s = t = open(p, encoding="utf-8").read()
    for old, new in pairs:
        t = t.replace(old, new)
    if t != s:
        open(p, "w", encoding="utf-8").write(t)
        print("fixed", os.path.basename(p))
