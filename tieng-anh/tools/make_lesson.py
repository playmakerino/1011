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
no punctuation). Otherwise the sound is downloaded to a temp folder and whisper (ffmpeg filter, model in
~/whisper-models) writes them; whisper mishears names and songs, so read the printed lines.
Steps: drop sound tags ([ ... ], music notes), speaker labels ("Dad:"), duplicate cues; merge cues that share
a time range; join a cue with the next when the line is not finished (no . ! ? at the end) and the gap is short;
drop lines that are only noises (Aaah, Nnnn, Hmm), one casual word (Yeah, Huh, Okay) or character names
(Topsy!, Hi, Kerry.); split lines longer than
MAX_WORDS words, only where the voice really pauses (pauses.py listens to the sound, downloaded to a temp folder);
a line said in one breath stays long.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pauses import WHISPER_MODEL, Sound, split_line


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
MAX_WORDS = 8           # longer lines are split for dictation
JOINERS = r" (?=(?:or|and|but|because|if|when|so) )"   # split before these when there is no punctuation
# last resort: before a word that starts a phrase ("Would you like to move / from this house ...")
PHRASE = r"(?<!\b(?:to|on|in|up|of|at|go|be)) (?=(?:to|from|on|in|at|with|for|about|through|into|onto|until|while|like) )"


def words(text):
    return re.findall(r"[A-Za-z0-9']+", text)


def is_casual(text):
    """Only exclamations and small talk: "Yeah!", "Ooh, wow!", "Oh, okay." """
    w = [x.lower() for x in words(text)]
    return bool(w) and all(x in CASUAL or NOISE.match(x) for x in w)


def split_text(text):
    """Split a line of more than MAX_WORDS words in two, then again if needed: at the end of a sentence if there
    is one, else at a comma, else before a joining word; the cut nearest the middle, each side 3 words or more."""
    n = len(words(text))
    if n <= MAX_WORDS:
        return [text]
    for pattern in (r"(?<=[.!?]) ", r"(?<=,) ", JOINERS, PHRASE):
        cuts = [m.start() for m in re.finditer(pattern, text)]
        cuts = [c for c in cuts if min(len(words(text[:c])), len(words(text[c:]))) >= 3]
        if cuts:
            c = min(cuts, key=lambda c: abs(len(words(text[:c])) - n / 2))
            return split_text(text[:c].strip()) + split_text(text[c:].strip())
    return [text]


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


def tidy(items, vid, folder):
    """Drop casual one-word lines and lines that are only character names; split long ones at pauses in the voice."""
    out, names, sound = [], names_in(items), None
    for it in items:
        if is_casual(it["t"]) or only_names(it["t"], names):
            continue
        parts = split_text(it["t"])
        if len(parts) == 1:
            out.append(it)
            continue
        if sound is None:
            print("Looking for the pauses in the long lines (about 20 seconds each)...", flush=True)
            sound = Sound(download_sound(vid, folder))
        out += split_line(sound, it["s"], it["e"], parts, MAX_WORDS)
    if sound:
        sound.close()
    return out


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
    """The video title and an English .srt: the one written by people if the video has it, else whisper's."""
    ytdlp = shutil.which("yt-dlp") or sys.exit("yt-dlp not found (winget install yt-dlp.yt-dlp)")
    url = "https://www.youtube.com/watch?v=" + vid
    title = subprocess.run([ytdlp, "--skip-download", "--print", "%(title)s", url], capture_output=True,
                           text=True, encoding="utf-8").stdout.strip()
    subprocess.run([ytdlp, "--skip-download", "--write-subs", "--sub-langs", "en.*,en", "--sub-format", "srt/best",
                    "--convert-subs", "srt", "-o", str(Path(folder) / "sub.%(ext)s"), url],
                   capture_output=True, text=True, encoding="utf-8")
    subs = sorted(Path(folder).glob("sub*.srt"))
    if subs:
        return title, subs[0]
    print("No English subtitles written by people: making them with whisper (about 3/4 of the video's length)...")
    return title, whisper_subs(vid, folder)


def download_sound(vid, folder):
    """Only the sound of the video, deleted with the temp folder."""
    if not any(Path(folder).glob("audio.*")):
        ytdlp = shutil.which("yt-dlp") or sys.exit("yt-dlp not found (winget install yt-dlp.yt-dlp)")
        subprocess.run([ytdlp, "-f", "bestaudio[ext=m4a]/bestaudio", "-o", str(Path(folder) / "audio.%(ext)s"),
                        "https://www.youtube.com/watch?v=" + vid], capture_output=True, text=True, encoding="utf-8")
    return next(Path(folder).glob("audio.*"), None) or sys.exit("Could not download the sound of the video.")


def whisper_subs(vid, folder):
    """ffmpeg's whisper filter writes an .srt.
    Whisper mishears names and song lines: read the printed lines and fix the lesson file by hand."""
    if not WHISPER_MODEL.exists():
        sys.exit(f"whisper model not found: {WHISPER_MODEL}")
    ffmpeg = shutil.which("ffmpeg") or sys.exit("ffmpeg not found")
    audio = download_sound(vid, folder)
    # the filter cannot take "C:\..." (the colon splits its options): run in the temp folder with a relative path
    model = os.path.relpath(WHISPER_MODEL, folder).replace("\\", "/")
    subprocess.run([ffmpeg, "-v", "error", "-i", audio.name, "-vn", "-af",
                    f"whisper=model={model}:language=en:queue=10:destination=whisper.srt:format=srt", "-f", "null", "-"],
                   cwd=folder, check=True)
    print("(subtitles made by whisper: check the lines below for misheard words)")
    return Path(folder) / "whisper.srt"


def tidy_existing(lesson_id):
    path = Path(__file__).resolve().parent.parent / "lessons" / f"{lesson_id}.js"
    text = path.read_text(encoding="utf-8").strip()
    lesson = json.loads(text[len("LESSONS.push("):].rstrip(";").rstrip(")"))
    before = len(lesson["lines"])
    with tempfile.TemporaryDirectory() as tmp:
        lesson["lines"] = tidy(lesson["lines"], lesson["yt"], tmp)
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
        lines = [c for c in build(read_srt(srt)) if c[0] >= start_from]
        items = []
        for i, (a, b, t) in enumerate(lines):
            nxt = lines[i + 1][0] if i + 1 < len(lines) else b + 1
            prev = lines[i - 1][1] if i else 0
            start = max(prev, a - 0.15)
            end = min(nxt, b + 0.25)
            items.append({"s": round(start, 2), "e": round(end, 2), "t": t})
        items = tidy(items, vid, tmp)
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
