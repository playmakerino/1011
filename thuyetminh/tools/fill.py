"""Dien/sua cau trong ban dich tay. py -I fill.py <workdir> <chunk vd tr_360> <id>=<cau> ..."""
import json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
work, tag = sys.argv[1], sys.argv[2]
p = os.path.join(work, "manual", f"{tag}.out.json")
ins = json.load(open(os.path.join(work, "manual", f"{tag}.in.json"), encoding="utf-8"))
outs = json.load(open(p, encoding="utf-8"))
for a in sys.argv[3:]:
    i, text = a.split("=", 1)
    i = int(i)
    if len(text) > ins[i]["max"]:
        raise SystemExit(f"id {i}: {len(text)} > max {ins[i]['max']}: {text}")
    outs[i] = text
    print(i, ins[i]["zh"], "->", text)
json.dump(outs, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
