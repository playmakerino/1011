"""Liet ke cac cau dich tay dang de trong. py -I empties.py <workdir> [--json out.json]
In: <chunk> <id> max=<n> <zh>"""
import glob, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
work = sys.argv[1]
rows = []
for p in sorted(glob.glob(os.path.join(work, "manual", "tr_*.in.json"))):
    tag = os.path.basename(p)[:-8]
    out = p.replace(".in.json", ".out.json")
    if not os.path.exists(out):
        continue
    ins, outs = json.load(open(p, encoding="utf-8")), json.load(open(out, encoding="utf-8"))
    for it, v in zip(ins, outs):
        if not v.strip():
            rows.append({"chunk": tag, "id": it["id"], "max": it["max"], "zh": it["zh"]})
for r in rows:
    print(r["chunk"], r["id"], f"max={r['max']}", r["zh"])
if "--json" in sys.argv:
    json.dump(rows, open(sys.argv[sys.argv.index("--json") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
