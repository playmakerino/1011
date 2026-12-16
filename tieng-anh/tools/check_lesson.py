"""Find words too many or too few in a lesson's text, and spoken lines that are in no lesson line.

Usage:
  python check_lesson.py <lesson id> [...]      check these lessons
  python check_lesson.py --all                  check every lesson
  python check_lesson.py --apply <lesson id>    write the fixes of the last check into lessons/<id>.js

How: the sound is heard again by speech-to-text (words.py) and its words are paired with the lesson's words, in order and
by time (timing.match). Every place where the two differ is cut out of the sound and sent to Gemini with both texts; it
writes what it hears and picks one. A fix is kept only when Gemini agrees with the new hearing word for word: two
listeners against the lesson's text. The rest is listed as "unsure" for a person to hear.
Kinds of place:
  words    a line whose text and the hearing differ (a word too many, too few or another word)
  missing  spoken words between two lines, in no line (a line left out)
  silent   a line of which (almost) nothing was heard (a line too many, or the hearing missed it)
The sound and the hearing are kept in tools/cache (not in git): checking again costs nothing.
Output: tools/cache/<id>.check.json and a short list on screen. --apply keeps the lines' order: a "missing" line is
put in its place by time (the learner's progress, kept by line number, moves on by one for every line put in before it).
"""
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from timing import match, norm, alike
from words import spoken_words

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(__file__).resolve().parent / "cache"
MODELS = ["gemini-3.1-pro-preview", "gemini-3.8-flash"]
FILLER = set("uh um oh ah hmm mm huh ha hah aw ow ooh eh mhm uh-huh hm whoa wow yay ew argh ugh".split())


def load(lesson_id):
    text = (ROOT / "lessons" / f"{lesson_id}.js").read_text(encoding="utf-8").strip()
    return json.loads(text[len("LESSONS.push("):].rstrip(";").rstrip(")"))


def save(lesson):
    (ROOT / "lessons" / f"{lesson['id']}.js").write_text(
        "LESSONS.push(" + json.dumps(lesson, ensure_ascii=False, indent=1) + ");\n", encoding="utf-8")


def sound(vid):
    CACHE.mkdir(exist_ok=True)
    have = next(CACHE.glob(vid + ".audio.*"), None)
    if have:
        return have
    ytdlp = shutil.which("yt-dlp") or sys.exit("yt-dlp not found")
    subprocess.run([ytdlp, "-f", "bestaudio[ext=m4a]/bestaudio", "-o", str(CACHE / (vid + ".audio.%(ext)s")),
                    "https://www.youtube.com/watch?v=" + vid], capture_output=True, text=True, encoding="utf-8",
                   stdin=subprocess.DEVNULL)
    return next(CACHE.glob(vid + ".audio.*"), None) or sys.exit("Could not download the sound of " + vid)


def heard(vid):
    f = CACHE / (vid + ".scribe.json")
    if not f.exists():
        f.write_text(json.dumps(spoken_words(sound(vid))), encoding="utf-8")
    return [tuple(w) for w in json.loads(f.read_text(encoding="utf-8"))]


def real(word):
    w = norm(word)
    return bool(w) and w not in FILLER and not re.fullmatch(r"(a{2,}h*|ah+|o+h*|u+h*|m+|h+m+|e+h*|w+o+a*h*)", w)


def places(lesson, words):
    """Every place where the lesson's text and the hearing differ."""
    lines = lesson["lines"]
    tokens, span, owner = [], [], []
    for n, L in enumerate(lines):
        for x in L["t"].replace(" | ", " ").split():
            tokens.append(x); span.append((L["s"], L["e"])); owner.append(n)
    pair = match(tokens, span, words)
    used = {j for j in pair if j is not None}
    out = []
    for n, L in enumerate(lines):
        idx = [k for k in range(len(tokens)) if owner[k] == n]
        got = [pair[k] for k in idx if pair[k] is not None]
        inside = [j for j, w in enumerate(words) if w[0] >= L["s"] - 0.05 and w[1] <= L["e"] + 0.05]
        extra = [j for j in inside if j not in used and real(words[j][2])]
        unmatched = [tokens[k] for k in idx if pair[k] is None and real(tokens[k])]
        other = [(tokens[k], words[pair[k]][2]) for k in idx if pair[k] is not None and alike(norm(tokens[k]), norm(words[pair[k]][2])) > 0.25]
        if len(got) < max(1, len(idx) / 2):
            out.append({"kind": "silent", "line": n, "s": L["s"], "e": L["e"], "lesson": L["t"],
                        "heard": " ".join(words[j][2] for j in inside)})
        elif extra or unmatched or other:
            lo = min(got + extra); hi = max(got + extra)
            out.append({"kind": "words", "line": n, "s": L["s"], "e": L["e"], "lesson": L["t"],
                        "heard": " ".join(words[j][2] for j in range(lo, hi + 1))})
    # spoken words in no line, in runs
    covered = lambda w: any(L["s"] - 0.05 <= (w[0] + w[1]) / 2 <= L["e"] + 0.05 for L in lines)
    start = lesson.get("from", 0)
    run = []
    def flush():
        if len([j for j in run if real(words[j][2])]) >= 2:
            s, e = words[run[0]][0], words[run[-1]][1]
            out.append({"kind": "missing", "line": None, "s": round(s, 2), "e": round(e, 2), "lesson": "",
                        "heard": " ".join(words[j][2] for j in run)})
        run.clear()
    end_spoken = max(L["e"] for L in lines) + 20   # the song over the credits is not wanted
    for j, w in enumerate(words):
        if j in used or covered(w) or w[0] < start or w[0] > end_spoken:
            if run: flush()
            continue
        if run and w[0] - words[run[-1]][1] > 0.8:
            flush()
        run.append(j)
    if run: flush()
    return sorted(out, key=lambda p: p["s"])


def clip(src, s, e, dst):
    subprocess.run([shutil.which("ffmpeg"), "-v", "error", "-y", "-ss", f"{max(0, s):.2f}", "-to", f"{e:.2f}", "-i", str(src),
                    "-vn", "-ac", "1", "-b:a", "96k", str(dst)], check=True)
    return dst


def gemini():
    from google import genai
    key = re.search(r"^GEMINI_API_KEY=(\S+)", Path("D:/keys/.env.gemini").read_text(encoding="utf-8-sig"), re.M).group(1).strip("\"'")
    return genai.Client(api_key=key)


def call(client, prompt, audio):
    from google.genai import types
    part = types.Part.from_bytes(data=Path(audio).read_bytes(), mime_type="audio/mpeg")
    err = ""
    for model in MODELS:
        for _ in range(2):
            try:
                r = client.models.generate_content(model=model, contents=[prompt, part], config=types.GenerateContentConfig(
                    response_mime_type="application/json", http_options=types.HttpOptions(timeout=120000)))
                return json.loads(r.text) | {"model": model}
            except Exception as ex:   # busy or timed out: once more, then the next model
                err = str(ex)[:120]
                time.sleep(3)
    return {"error": err}


def ask(client, show, audio, a, b):
    """First heard with no text to lean on (shown a text, Gemini tends to copy it), then, if that settles nothing,
    with both texts to choose from."""
    rule = ("word for word as said (keep wanna, gonna, gotta; no sound effects, nothing in brackets). "
            "A word cut off at the very start or end of the clip does not count. ")
    blind = call(client, f"This is a short clip from the children's cartoon \"{show}\". Write exactly the English words spoken in it, "
                 + rule + "Answer with JSON only: {\"heard\": \"<the words, or empty if none>\", \"singing\": true if the words are sung}", audio)
    if "error" in blind or same(blind.get("heard", ""), a) or same(blind.get("heard", ""), b):
        return blind
    pick = call(client, f"This is a short clip from the children's cartoon \"{show}\". Two people wrote down the English words spoken in it, "
                + rule + f"\nA: {a or '(no words: nothing is said, or only singing or noises)'}\nB: {b}\n"
                "Answer with JSON only: {\"pick\": \"A\" or \"B\" or \"neither\", \"heard\": \"<the words you hear>\"}", audio)
    return blind | {"pick": pick.get("pick"), "picked_heard": pick.get("heard"), "error2": pick.get("error")} if "error" not in pick else blind


SPELL = {"mom": "mum", "ok": "okay", "brekkie": "brecky", "breaky": "brecky"}


def toks(text):
    return [SPELL.get(norm(x), norm(x)) for x in re.split(r"[\s-]+", text) if real(x)]


def same(a, b):
    return toks(a) == toks(b)


def near(a, b):
    """0..1, how alike two texts are, word by word."""
    import difflib
    return difflib.SequenceMatcher(None, toks(a), toks(b)).ratio()


def verdict(p):
    """Three hearings: Scribe, Gemini on its own (blind) and Gemini choosing between the two texts.
    ok = the lesson is right; fix = the lesson is wrong and the new text is sure; drop = a line nobody hears;
    unsure = for a person to hear."""
    g = p["gemini"]
    if "error" in g:
        return "unsure"
    h, a, b = g.get("heard", ""), p["lesson"], p["scribe"]
    if p["kind"] == "missing":
        if g.get("singing") or not toks(h) or g.get("pick") == "A":
            return "ok"
        whole = re.search(r"[.!?][\"”]?$", b.strip()) and b.strip()[:1].isupper()   # a piece of a sentence belongs to a line next to it: for a person
        short = len(toks(b)) <= 12   # a long run is mostly talk in the background (a TV, a crowd), left out on purpose
        return "fix" if whole and short and (same(h, b) or (g.get("pick") == "B" and near(h, b) >= 0.5)) else "unsure"
    if same(h, a):
        return "ok"
    if p["kind"] == "silent":
        return "unsure"   # singing and quiet lines are often missed by both hearings: a person decides
    if same(h, b):
        return "fix"
    if g.get("pick") == "A" and near(h, a) >= near(h, b):
        return "ok"
    if g.get("pick") == "B" and near(h, b) > near(h, a):
        return "fix"
    return "unsure"


def check(lesson_id, client):
    lesson = load(lesson_id)
    words = heard(lesson["yt"])
    src = sound(lesson["yt"])
    found = places(lesson, words)
    tmp = CACHE / "clip.mp3"
    for p in found:
        p["scribe"] = p.pop("heard")
        p["gemini"] = ask(client, lesson.get("show", lesson["title"]), clip(src, p["s"] - 0.15, p["e"] + 0.15, tmp), p["lesson"], p["scribe"])
        p["verdict"] = verdict(p)
    (CACHE / f"{lesson_id}.check.json").write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
    show(lesson_id, found)
    return found


def show(lesson_id, found):
    n = {v: sum(p["verdict"] == v for p in found) for v in ("ok", "fix", "drop", "unsure")}
    print(f"{lesson_id}: {len(found)} places: " + ", ".join(f"{v} {c}" for v, c in n.items()))
    for p in found:
        if p["verdict"] != "ok":
            g = p["gemini"]
            print(f"  {p['verdict']:6} {p['kind']:7} {p['s']:7.2f}  lesson: {p['lesson']!r}")
            print(f"{'':24}scribe: {p['scribe']!r}")
            print(f"{'':24}gemini: {g.get('heard', g.get('error'))!r}" + (f"  choice {g['pick']}" if g.get("pick") else ""))


def apply(lesson_id):
    lesson = load(lesson_id)
    found = json.loads((CACHE / f"{lesson_id}.check.json").read_text(encoding="utf-8"))
    lines = lesson["lines"]
    mum = any("Mum" in L["t"] for L in lines)   # a British or Australian show: Scribe writes "Mom"
    common = set((Path(__file__).resolve().parent / "common_words.txt").read_text(encoding="utf-8").split())
    def mumify(t):
        return re.sub(r"\b(Mom|mom)(my|s)?\b", lambda m: ("Mum" if m.group(1) == "Mom" else "mum") + (m.group(2) or ""), t) if mum else t
    def text(p):   # a new line: Scribe's words, with its punctuation (Gemini often writes none)
        t = mumify(re.sub(r"\s+", " ", p["scribe"]).strip())
        return t[0].upper() + t[1:] if t else t
    def edit(lesson_text, p):
        """The lesson's line changed only where the words differ: its punctuation and capitals are kept."""
        import difflib
        A, B = lesson_text.split(), mumify(p["scribe"]).split()
        ia = [k for k, x in enumerate(A) if real(x)]
        ib = [k for k, x in enumerate(B) if real(x)]
        key = lambda x: SPELL.get(norm(x), norm(x))
        out, last = [], 0
        for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, [key(A[k]) for k in ia], [key(B[k]) for k in ib]).get_opcodes():
            if op == "equal":
                out += A[ia[a1]:ia[a2 - 1] + 1] if a2 > a1 else []
            else:
                gone = A[ia[a1]:ia[a2 - 1] + 1] if a2 > a1 else []
                new = [B[k] for k in ib[b1:b2]]
                if new and gone and re.search(r"[.!?,]$", gone[-1]) and not re.search(r"[.!?,]$", new[-1]):
                    new[-1] += gone[-1][-1]           # keep the line's own ending
                elif not new and gone and out and re.search(r"[.!?]$", gone[-1]) and not re.search(r"[.!?,]$", out[-1]):
                    out[-1] += gone[-1][-1]
                out += new
            # fillers and noises of the lesson between real words stay
        out = A[:ia[0]] + out + A[ia[-1] + 1:] if ia else out   # the lesson's own noises before and after stay too
        t = " ".join(out)
        t = re.sub(r"([,]) ([A-Z][a-z']*)", lambda m: m.group(1) + " " + (m.group(2).lower() if m.group(2).lower() in common and m.group(2) not in ("I", "Mum", "Dad", "Mummy", "Daddy", "Mom", "Mr", "Mrs", "Ms") else m.group(2)), t)
        return t[0].upper() + t[1:] if t and lesson_text[:1].isupper() else t
    drop, changed, added = set(), 0, []
    for p in found:
        if p["verdict"] == "fix" and p["kind"] == "words":
            if toks(text(p)):
                lines[p["line"]]["t"] = edit(lines[p["line"]]["t"], p); changed += 1
            else:
                drop.add(p["line"])
        elif p["verdict"] == "drop":
            drop.add(p["line"])
        elif p["verdict"] == "fix" and p["kind"] == "missing":
            added.append({"s": round(p["s"] - 0.12, 2), "e": round(p["e"] + 0.25, 2), "t": text(p), "added": True})
    lines = [L for n, L in enumerate(lines) if n not in drop] + added
    lines.sort(key=lambda L: L["s"])
    for a, b in zip(lines, lines[1:]):   # a new line must not reach into its neighbours
        if a["e"] > b["s"]:
            if b.get("added"): b["s"] = a["e"]
            else: a["e"] = b["s"]
    for L in lines:
        L.pop("added", None)
    lesson["lines"] = lines
    save(lesson)
    print(f"{lesson_id}: {changed} lines changed, {len(drop)} dropped, {len(added)} added")


def main():
    args = sys.argv[1:]
    if args[:1] == ["--judge"]:   # judge the saved hearings again (after a change to verdict), costs nothing
        for i in args[1:]:
            f = CACHE / f"{i}.check.json"
            found = json.loads(f.read_text(encoding="utf-8"))
            for p in found:
                p["verdict"] = verdict(p)
            f.write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
            show(i, found)
        return
    if args[:1] == ["--apply"]:
        for i in args[1:]:
            apply(i)
        import build_index
        build_index.main()
        return
    ids = sorted(p.stem for p in (ROOT / "lessons").glob("*.js") if p.stem != "index") if args == ["--all"] else args
    client = gemini()
    for i in ids:
        check(i, client)


if __name__ == "__main__":
    main()
