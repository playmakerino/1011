"""Rebuild lessons/index.js (the library list) from every lessons/<id>.js. The card picture is
lessons/<id>.jpg when there is one, else the YouTube thumbnail.

Usage: python build_index.py        (make_lesson.py runs it at the end)
"""
import json
from pathlib import Path

from difficulty import level

ROOT = Path(__file__).resolve().parent.parent
LESSONS = ROOT / "lessons"


def read_lesson(path):
    text = path.read_text(encoding="utf-8").strip()
    return json.loads(text[len("LESSONS.push("):].rstrip(";").rstrip(")"))


def thumbnail(lesson):
    """Picture for the library card: lessons/<id>.jpg if there is one, else YouTube's own."""
    if (LESSONS / f"{lesson['id']}.jpg").exists():
        return f"{lesson['id']}.jpg"
    return f"https://i.ytimg.com/vi/{lesson['yt']}/hqdefault.jpg"


def main():
    # keep the first "added" time of known lessons, so editing a lesson does not move it to the top
    old = {}
    idx = LESSONS / "index.js"
    if idx.exists():
        t = idx.read_text(encoding="utf-8").strip()
        old = {x["id"]: x["added"] for x in json.loads(t[t.index("["):].rstrip(";"))}
    items = []
    for path in sorted(LESSONS.glob("*.js")):
        if path.name == "index.js":
            continue
        L = read_lesson(path)
        lines = L["lines"]
        items.append({
            "id": L["id"],
            "show": L.get("show") or L["title"],
            "title": L["title"],
            "n": len(lines),
            "minutes": round((lines[-1]["e"] - (lines[0]["s"] if lines[0]["s"] > 300 else 0)) / 60) if lines else 0,  # a late start: the second story of a video
            "level": level([x["t"] for x in lines]),  # difficulty, 1 to 5 stars, from the words (difficulty.py)
            "thumb": thumbnail(L),
            "added": old.get(L["id"], path.stat().st_mtime_ns // 1_000_000),
        })
    items.sort(key=lambda x: -x["added"])  # newest first
    (LESSONS / "index.js").write_text(
        "const LESSON_INDEX = " + json.dumps(items, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    for it in items:
        print(f'{it["id"]:32} {it["n"]:4} lines  {it["minutes"]:3} min  {it["level"]} stars  thumb={it["thumb"]}')


if __name__ == "__main__":
    main()
