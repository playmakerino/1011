"""Add a YouTube video as a lesson: lessons/<id>.js with one dictation line per spoken line, then rebuild
the library list (build_index.py). No video is downloaded: the page plays it from YouTube.

Usage:
  python make_lesson.py <youtube link or id> [--from SECONDS] [--id ID] [--show "SHOW"] [--title "TITLE"] [--srt FILE] [--force]
  python make_lesson.py --tidy <lesson id>     apply the line rules below to an existing lesson (keeps hand edits)

  --from   lines that start before this time are dropped (the opening song)
  --id     lesson id / file name (default: made from the title)
  --show   the show it belongs to: the library lists shows, then their episodes (default: a show of its own)
  --title  title of the episode, e.g. "S1E2: Hospital" (default: the YouTube title)
  --srt    use this subtitle file instead of downloading the English subtitles
  --force  overwrite an existing lesson (hand edits in it are lost)

Subtitles written by people are used when the video has them (YouTube's automatic ones repeat words and have
no punctuation), else the words heard by speech-to-text, which mishears names and songs: read the printed lines.
The sound is always downloaded (to a temp folder) and sent to speech-to-text (words.py, costs a little credit),
because the start and end of every line come from the time of each spoken word (timing.py), not from the subtitles.
Steps: drop sound tags ([ ... ], music notes), speaker labels ("Dad:"), duplicate cues; merge cues that share
a time range; join a cue with the next when the line is not finished (no . ! ? at the end) and the gap is short;
drop lines that are only noises (Aaah, Nnnn, Hmm), one casual word (Yeah, Huh, Okay) or character names
(Topsy!, Hi, Kerry.); lines over 8 words are cut at a comma, else left whole (to cut one yourself put " | " in the text and run --tidy).
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from timing import time_lines
from words import spoken_words


def ts(s):
    h, m, rest = s.split(":")
    sec, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def read_srt(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.strip().splitlines()
        if len(lines) < 2 or "-->" not in lines[1]:
            continue
        a, b = [ts(x.strip()) for x in lines[1].split("-->")]
        body = " ".join(lines[2:])
        body = re.sub(r"\[[^\]]*\]", " ", body)          # sound tags
        sung = "♪" in body
        body = body.replace("♪", " ")
        if sung and body.strip():  # a sung line stands alone
            body = body.strip() + "."
        body = re.sub(r"^\s*[A-Z][a-z]+\s*:\s*", "", body)  # speaker label ("Dad:", "Both:")
        body = re.sub(r"\s+", " ", body).strip()
        if body:
            cues.append([a, b, body])
    return cues


NOISE = re.compile(r"^(a+h*|n+|h+m+|m+|o+h*|u+h+|huh|g+r+|y|blub)$", re.I)  # Aaah, Nnnn, Hmm, Mmm, Ooh, Uh-huh, Grrr


def is_noise(text):
    words = re.findall(r"[A-Za-z]+", text)
    return not words or all(NOISE.match(w) for w in words)


def build(cues):
    # same time range: duplicates dropped, different text joined
    merged = []
    for a, b, t in cues:
        if merged and abs(merged[-1][0] - a) < 0.01 and abs(merged[-1][1] - b) < 0.01:
            if t != merged[-1][2] and t not in merged[-1][2]:
                merged[-1][2] += " " + t
            continue
        merged.append([a, b, t])
    merged = [c for c in merged if not is_noise(c[2])]
    # unfinished line + next line close in time -> one line
    out = []
    for a, b, t in merged:
        if out:
            pa, pb, pt = out[-1]
            # no end mark (a cut-off "--" counts as one), next cue close behind, and not too long together
            if not re.search(r"[.!?\"”]$|--$", pt) and a - pb < 0.6 and b - pa < 12:
                out[-1] = [pa, b, pt + " " + t]
                continue
        out.append([a, b, t])
    return out


# Lines made only of these carry nothing to learn ("Yeah!", "Ooh, wow!", "Oh, okay."): dropped. Real words alone stay ("Freeze!").
CASUAL = {"yeah", "yes", "yep", "yup", "no", "nope", "huh", "what", "okay", "ok", "oh", "ooh", "wow", "whoa", "hey",
          "hi", "hello", "hooray", "yay", "ha", "haha", "yaha", "aw", "ah", "um", "uh", "hmm", "eh", "oops", "ouch", "woof", "bye"}
def words(text):
    return re.findall(r"[A-Za-z0-9']+", text)


def is_casual(text):
    """Only exclamations and small talk: "Yeah!", "Ooh, wow!", "Oh, okay." """
    w = [x.lower() for x in words(text)]
    return bool(w) and all(x in CASUAL or NOISE.match(x) for x in w)


def names_in(items):
    """Character names of a lesson: words written with a capital inside a sentence (not after . ! ?) and never
    in small letters anywhere in it (Topsy, Kerry, Mummy, Dad; not "Freeze", which only starts lines)."""
    caps, small = set(), set()
    for it in items:
        for m in re.finditer(r"[A-Za-z']+", it["t"]):
            w = m.group().removesuffix("'s")
            before = it["t"][:m.start()].rstrip()
            if w[0].islower():
                small.add(w.lower())
            elif before and before[-1] not in ".!?\"-" and w != "I":
                caps.add(w.lower())
    return (caps - small) | FAMILY


FAMILY = {"mummy", "mum", "mommy", "mom", "daddy", "dad", "grandma", "granny", "grandpa", "grandad", "nana"}


def only_names(text, names):
    """A line that is only names, with at most "and", "oh", "hi" around them ("Topsy!", "And Tim!", "Hi, Kerry.")."""
    w = [x.lower().removesuffix("'s") for x in words(text)]
    return any(x in names for x in w) and all(x in names or x in CASUAL or x == "and" for x in w)


def tidy(items, heard):
    """Drop casual one-word lines and lines that are only character names; cut long ones; set every start and end.
    heard: the spoken words from words.py."""
    names = names_in(items)
    out = time_lines([x for x in items if not is_casual(x["t"]) and not only_names(x["t"], names)], heard)
    for x in out:
        if x.pop("unsure", False):
            print(f'  listen to this one, not all its words were recognised: {x["s"]:.2f}-{x["e"]:.2f} {x["t"]}')
    return out


def cues_from(heard):
    """Subtitles from the spoken words: a new one after the end of a sentence or a silence."""
    cues = []
    for s, e, w in heard:
        if cues and s - cues[-1][1] < 0.8 and (not re.search(r"[.!?]$", cues[-1][2])
                                               or re.search(r"\b(Mr|Mrs|Ms|Dr|Mt)\.$", cues[-1][2])):
            cues[-1][1:] = [e, cues[-1][2] + " " + w]
        else:
            cues.append([s, e, w])
    return cues


def yt_id(arg):
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})", arg)
    if m:
        return m.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", arg):
        return arg
    sys.exit("Not a YouTube link or id: " + arg)


def slug(title):
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s[:40].rstrip("-") or "lesson"


def download_subs(vid, folder):
    """The video title and the English .srt written by people, or None."""
    ytdlp = shutil.which("yt-dlp") or sys.exit("yt-dlp not found (winget install yt-dlp.yt-dlp)")
    url = "https://www.youtube.com/watch?v=" + vid
    title = subprocess.run([ytdlp, "--skip-download", "--print", "%(title)s", url], capture_output=True,
                           text=True, encoding="utf-8").stdout.strip()
    subprocess.run([ytdlp, "--skip-download", "--write-subs", "--sub-langs", "en.*,en", "--sub-format", "srt/best",
                    "--convert-subs", "srt", "-o", str(Path(folder) / "sub.%(ext)s"), url],
                   capture_output=True, text=True, encoding="utf-8")
    subs = sorted(Path(folder).glob("sub*.srt"))
    return title, subs[0] if subs else None


def download_sound(vid, folder):
    """Only the sound of the video, deleted with the temp folder."""
    if not any(Path(folder).glob("audio.*")):
        ytdlp = shutil.which("yt-dlp") or sys.exit("yt-dlp not found (winget install yt-dlp.yt-dlp)")
        subprocess.run([ytdlp, "-f", "bestaudio[ext=m4a]/bestaudio", "-o", str(Path(folder) / "audio.%(ext)s"),
                        "https://www.youtube.com/watch?v=" + vid], capture_output=True, text=True, encoding="utf-8")
    return next(Path(folder).glob("audio.*"), None) or sys.exit("Could not download the sound of the video.")


def tidy_existing(lesson_id):
    path = Path(__file__).resolve().parent.parent / "lessons" / f"{lesson_id}.js"
    text = path.read_text(encoding="utf-8").strip()
    lesson = json.loads(text[len("LESSONS.push("):].rstrip(";").rstrip(")"))
    before = len(lesson["lines"])
    with tempfile.TemporaryDirectory() as tmp:
        lesson["lines"] = tidy(lesson["lines"], spoken_words(download_sound(lesson["yt"], tmp)))
    path.write_text("LESSONS.push(" + json.dumps(lesson, ensure_ascii=False, indent=1) + ");\n", encoding="utf-8")
    print(f"{lesson_id}: {before} -> {len(lesson['lines'])} lines")


def main():
    args = sys.argv[1:]
    if args[:1] == ["--tidy"] and len(args) == 2:
        tidy_existing(args[1])
        import build_index
        build_index.main()
        return
    opt = {}
    for name, has_value in (("--from", True), ("--id", True), ("--title", True), ("--show", True), ("--srt", True), ("--force", False)):
        if name in args:
            i = args.index(name)
            opt[name] = args[i + 1] if has_value else True
            del args[i:i + (2 if has_value else 1)]
    if len(args) != 1:
        sys.exit(__doc__)
    vid = yt_id(args[0])
    start_from = float(opt.get("--from", 0))
    with tempfile.TemporaryDirectory() as tmp:
        if "--srt" in opt:
            yt_title, srt = "", Path(opt["--srt"])
        else:
            yt_title, srt = download_subs(vid, tmp)
        title = opt.get("--title") or yt_title or vid
        lesson_id = opt.get("--id") or slug(title)
        out = Path(__file__).resolve().parent.parent / "lessons" / f"{lesson_id}.js"
        if out.exists() and "--force" not in opt:
            sys.exit(f"{out.name} already exists (add --force to overwrite, or pick another --id)")
        heard = spoken_words(download_sound(vid, tmp))
        if not srt:
            print("No English subtitles written by people: these lines are what speech-to-text heard, check them.")
        lines = [c for c in build(read_srt(srt) if srt else cues_from(heard)) if c[0] >= start_from]
        items = [{"s": a, "e": b, "t": t} for a, b, t in lines]
        items = tidy(items, heard)
    lesson = {"id": lesson_id, "title": title, "yt": vid}
    if "--show" in opt:
        lesson["show"] = opt["--show"]
    if start_from:
        lesson["from"] = start_from
    lesson["lines"] = items
    out.parent.mkdir(exist_ok=True)
    out.write_text("LESSONS.push(" + json.dumps(lesson, ensure_ascii=False, indent=1) + ");\n", encoding="utf-8")
    print(f"{len(items)} lines -> {out}")
    for it in items:
        print(f'{it["s"]:7.2f} {it["e"]:7.2f}  {it["t"]}')
    import build_index
    build_index.main()


if __name__ == "__main__":
    main()
