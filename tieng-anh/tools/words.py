"""The time of every word spoken in a sound file, from ElevenLabs speech-to-text (the same service and key as
thuyetminh/tools/dub.py; costs a little credit). Every word also has who said it ("speaker_0", "speaker_1"...),
from the same call. A video is heard once: the sound and the words are kept in tools/cache (not in git) for
make_lesson.py and check_lesson.py."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import uuid
from pathlib import Path

KEY_FILE = Path("D:/keys/.env.elevenlabs")   # ELEVENLABS_API_KEY=...
CACHE = Path(__file__).resolve().parent / "cache"


def sound(vid):
    """The sound of a YouTube video, downloaded once into the cache."""
    CACHE.mkdir(exist_ok=True)
    # not what a cut-off download leaves (.part, .part-Frag7, .ytdl): yt-dlp goes on with that by itself
    whole = lambda: next((f for f in CACHE.glob(vid + ".audio.*") if ".part" not in f.name and f.suffix != ".ytdl"), None)
    have = whole()
    if have:
        return have
    ytdlp = shutil.which("yt-dlp") or sys.exit("yt-dlp not found (winget install yt-dlp.yt-dlp)")
    subprocess.run([ytdlp, "-f", "bestaudio[ext=m4a]/bestaudio", "-o", str(CACHE / (vid + ".audio.%(ext)s")),
                    "https://www.youtube.com/watch?v=" + vid], capture_output=True, text=True, encoding="utf-8",
                   stdin=subprocess.DEVNULL)
    return whole() or sys.exit("Could not download the sound of " + vid)


def heard(vid):
    """spoken_words() of a YouTube video, heard once and kept in the cache. Words heard before speakers were asked
    for have no fourth field."""
    f = CACHE / (vid + ".scribe.json")
    if not f.exists():
        f.write_text(json.dumps(spoken_words(sound(vid))), encoding="utf-8")
    return [tuple(w) for w in json.loads(f.read_text(encoding="utf-8"))]


def spoken_words(sound):
    """[(start, end, word, speaker)], times in seconds, in order. sound: any file ffmpeg reads."""
    key = re.search(r"^ELEVENLABS_API_KEY=(\S+)", KEY_FILE.read_text(encoding="utf-8-sig"), re.M).group(1).strip("\"'")
    with tempfile.TemporaryDirectory() as tmp:
        small = Path(tmp) / "sound.mp3"
        subprocess.run([shutil.which("ffmpeg") or sys.exit("ffmpeg not found"), "-v", "error", "-i", str(sound), "-vn",
                        "-ac", "1", "-b:a", "96k", str(small)], check=True)
        data = small.read_bytes()
    fields = {"model_id": "scribe_v2", "language_code": "eng", "tag_audio_events": "false", "timestamps_granularity": "word",
              "diarize": "true"}
    mark = "----" + uuid.uuid4().hex
    body = "".join(f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items()).encode()
    body += (f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="sound.mp3"\r\n'
             "Content-Type: audio/mpeg\r\n\r\n").encode() + data + f"\r\n--{mark}--\r\n".encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, headers={
        "xi-api-key": key, "content-type": f"multipart/form-data; boundary={mark}"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=1800))
    except urllib.error.HTTPError as e:
        sys.exit(f"speech-to-text: HTTP {e.code} {e.read().decode(errors='replace')[:300]}")
    return [(w["start"], w["end"], w["text"], w.get("speaker_id")) for w in r["words"] if w.get("type") == "word"]
