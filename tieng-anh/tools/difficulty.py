"""Difficulty of a lesson, 1 to 5 stars, from its words: the share of different words that are not in
common_words.txt (about 1000 words children learn first). Names and sounds (Aaah, Grrr) do not count.

Usage: python difficulty.py [lesson id]      prints the level and the words that count as hard
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMON = set((HERE / "common_words.txt").read_text(encoding="utf-8").split())
STEPS = (0.08, 0.16, 0.24, 0.34)   # under 8% hard words: 1 star ... 34% and more: 5 stars
SOUND = re.compile(r"^(?:a+r*g*h+|g+r+|h*m+|o+h+|u+h+|h+u+h+|n+|y|w+o+w+|yaha|unh|(?:ha)+|(?:la)+|bum(?:da)?|ding|dongs?|blub|beep|e+w+|(?:ho)+|e+k+|whe+|h[ae]+h|u+m+|o+p+)$")


def is_common(w):
    """In the list itself, or a regular form of a word in it (cats, washed, stopping, happier, quickly)."""
    tries = {w}
    for end, adds in (("ies", ["y"]), ("ied", ["y"]), ("ier", ["y"]), ("iest", ["y"]), ("ily", ["y"]), ("es", ["", "e"]), ("s", [""]),
                      ("ed", ["", "e"]), ("ing", ["", "e"]), ("er", ["", "e"]), ("est", ["", "e"]), ("ly", [""])):
        if w.endswith(end) and len(w) > len(end) + 1:
            stem = w[:-len(end)]
            tries |= {stem + a for a in adds}
            if len(stem) > 2 and stem[-1] == stem[-2]:
                tries.add(stem[:-1])
    return bool(tries & COMMON)


def hard_words(texts):
    """(hard words, number of different words)"""
    words, names, lower = set(), set(), set()
    for t in texts:
        t = re.sub(r"\b(Mr|Mrs|Ms|Dr)\.", r"\1", t.replace("’", "'"))
        t = re.sub(r"\b([A-Z][a-z]*)([a-z])-\2([a-z]+)\b", r"\1\2\3", t)   # a name called out long: Geo-orge -> George
        for m in re.finditer(r"[A-Za-z]+(?:'[a-z]+)?", t):
            w = m.group()
            first = not re.search(r"[A-Za-z][^.!?]*$", t[:m.start()])  # first word of a sentence: its capital says nothing
            base = re.sub(r"n't$|'.*$", "", w.lower())   # didn't -> did, machine's -> machine
            base = {"ca": "can", "wo": "will"}.get(base, base) if w.lower().endswith("n't") else base
            if w[0].islower():
                lower.add(base)
            elif not first:
                names.add(base)
            words.add(base)
    words = {w for w in words if w not in names - lower and not SOUND.match(w)}
    return sorted(w for w in words if not is_common(w)), len(words)


def level(texts):
    hard, n = hard_words(texts)
    return 1 + sum(len(hard) / max(n, 1) >= s for s in STEPS)


if __name__ == "__main__":
    from build_index import LESSONS, read_lesson
    for p in sorted(LESSONS.glob("*.js")):
        if p.name == "index.js" or (len(sys.argv) > 1 and p.stem != sys.argv[1]):
            continue
        texts = [x["t"] for x in read_lesson(p)["lines"]]
        hard, n = hard_words(texts)
        print(f"{p.stem}: {level(texts)} stars, {len(hard)} hard of {n} words ({len(hard) / max(n, 1):.0%})\n  " + ", ".join(hard))
