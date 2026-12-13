"""Tim tren mgtv.com. py -I mgtv_search.py <tu khoa>"""
import json, sys, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
q = urllib.parse.quote(sys.argv[1])
url = f"https://mobileso.bz.mgtv.com/pc/search/v2?q={q}&pn=1&pc=10"
r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))
def walk(x, depth=0):
    if isinstance(x, dict):
        t = x.get("title") or x.get("name")
        u = x.get("url") or x.get("jumpUrl")
        if t and u:
            print(str(t)[:60], "|", u)
        for v in x.values():
            walk(v, depth + 1)
    elif isinstance(x, list):
        for v in x:
            walk(v, depth + 1)
walk(r)
