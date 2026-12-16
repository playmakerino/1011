"""The time of every word spoken in a sound file, from ElevenLabs speech-to-text (the same service and key as
thuyetminh/tools/dub.py; costs a little credit)."""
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


def spoken_words(sound):
    """[(start, end, word)] in seconds, in order. sound: any file ffmpeg reads."""
    key = re.search(r"^ELEVENLABS_API_KEY=(\S+)", KEY_FILE.read_text(encoding="utf-8-sig"), re.M).group(1).strip("\"'")
    with tempfile.TemporaryDirectory() as tmp:
        small = Path(tmp) / "sound.mp3"
        subprocess.run([shutil.which("ffmpeg") or sys.exit("ffmpeg not found"), "-v", "error", "-i", str(sound), "-vn",
                        "-ac", "1", "-b:a", "96k", str(small)], check=True)
        data = small.read_bytes()
    fields = {"model_id": "scribe_v2", "language_code": "eng", "tag_audio_events": "false", "timestamps_granularity": "word"}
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
    return [(w["start"], w["end"], w["text"]) for w in r["words"] if w.get("type") == "word"]
