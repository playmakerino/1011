"""Where to cut a long spoken line: only at a real pause in the voice, checked by listening to both halves again.

Subtitles time a whole line, not its words, so a cut worked out from the text alone stops the video in the middle of
a word. Here whisper gives the rough time of each word, the sound level gives the exact pause near it, and whisper
then hears each half on its own: the first must end with its last word, the second must begin with its first.
"""
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

WHISPER_MODEL = Path.home() / "whisper-models" / "ggml-large-v3-turbo.bin"
RATE = 16000
HOP = 0.01          # seconds between two level readings
MIN_DEPTH = 12      # a pause is this many dB under the voice
MIN_WIDTH = 0.06    # and lasts this long (seconds)
# a line never ends with one of these
LEAD = set("a an the of to in on at for from with by my your his her our their its and or but if so because that is are was were i you we they he she it's i'm i'll can could will would should must".split())


def norm(text):
    return re.sub(r"[^a-z0-9' ]", "", text.lower().replace("-", " ").replace("’", "'")).split()


def same(a, b):
    """The same word, allowing for spelling and near sounds (mummy / mommy, scissor / scissors, pen / pain)."""
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.55


class Sound:
    def __init__(self, path):
        """path: any sound file ffmpeg reads."""
        self.dir = Path(tempfile.mkdtemp(prefix="pauses-"))
        self.ffmpeg = shutil.which("ffmpeg") or sys.exit("ffmpeg not found")
        wav = self.dir / "all.wav"
        subprocess.run([self.ffmpeg, "-v", "error", "-y", "-i", str(path), "-vn", "-ac", "1", "-ar", str(RATE), str(wav)], check=True)
        with wave.open(str(wav)) as w:
            self.x = np.frombuffer(w.readframes(w.getnframes()), np.int16)
        wav.unlink()

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def hear(self, a, b, by_word=False):
        """[(start, end, text)] that whisper hears between a and b."""
        a = max(0, a)
        cut = self.x[int(a * RATE):int(b * RATE)]
        with wave.open(str(self.dir / "clip.wav"), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
            w.writeframes(np.concatenate([cut, np.zeros(RATE, np.int16)]).tobytes())  # silence after, as when the video stops
        out = self.dir / "clip.srt"
        out.unlink(missing_ok=True)
        # the filter cannot take "C:\...": relative path to the model, run in the temp folder
        model = os.path.relpath(WHISPER_MODEL, self.dir).replace("\\", "/")
        subprocess.run([self.ffmpeg, "-v", "error", "-i", "clip.wav", "-af",
                        f"whisper=model={model}:language=en:queue=30:max_len={int(by_word)}:destination=clip.srt:format=srt",
                        "-f", "null", "-"], cwd=self.dir, check=True, capture_output=True)
        res = []
        sec = lambda h, m, s: int(h) * 3600 + int(m) * 60 + float(s.replace(",", "."))
        text = out.read_text(encoding="utf-8", errors="replace") if out.exists() else ""
        for block in re.split(r"\n\s*\n", text):
            g = re.search(r"(\d+):(\d+):([\d,.]+) --> (\d+):(\d+):([\d,.]+)\s*(.*)", block, re.S)
            if g:
                res.append((a + sec(*g.groups()[:3]), a + sec(*g.groups()[3:6]), g[7].strip()))
        return res

    def level(self, a, b):
        """Sound level in dB every HOP seconds from a to b (20 ms windows)."""
        half = RATE // 100
        mid = (np.arange(max(a, 0.02), b, HOP) * RATE).astype(int)
        mid = mid[mid + half < len(self.x)]
        return np.array([20 * np.log10(np.sqrt(np.mean(self.x[m - half:m + half].astype(float) ** 2)) + 1) for m in mid])

    def pauses(self, a, b, voice):
        """[(start, end, depth)] of the quiet stretches between a and b; voice = level of the speech in dB."""
        db, found, i = self.level(a, b), [], 0
        while i < len(db):
            if db[i] > voice - MIN_DEPTH:
                i += 1
                continue
            j = i
            while j + 1 < len(db) and db[j + 1] <= voice - MIN_DEPTH:
                j += 1
            if (j - i + 1) * HOP >= MIN_WIDTH:
                found.append((a + i * HOP, a + j * HOP, voice - db[i:j + 1].min()))
            i = j + 1
        return found


def word_times(sound, s, e, tokens):
    """Rough time of each gap between tokens[i-1] and tokens[i] (index i), from whisper's word times."""
    heard = [(a, b, w[0]) for a, b, t in sound.hear(s - 0.3, e + 0.3, True) for w in [norm(t)] if w]
    want = [(norm(t) or [""])[0] for t in tokens]
    start, end = {}, {}
    m = difflib.SequenceMatcher(None, want, [w for _, _, w in heard], autojunk=False)
    for i, j, n in m.get_matching_blocks():
        for k in range(n):
            start[i + k], end[i + k] = heard[j + k][0], heard[j + k][1]
    total, pos, times = sum(len(t) + 1 for t in tokens), 0, {}
    for i in range(1, len(tokens)):
        pos += len(tokens[i - 1]) + 1
        times[i] = end.get(i - 1, start.get(i, s + (e - s) * pos / total))
    return times


def find_cut(sound, s, e, tokens, i, t, voice, log):
    """(end of the first half, start of the second) at a pause near t, or None when the voice runs on."""
    near = [p for p in sound.pauses(max(s + 0.2, t - 0.6), min(e - 0.2, t + 0.6), voice)]
    near.sort(key=lambda p: abs((p[0] + p[1]) / 2 - t) - min(p[1] - p[0], 0.4))   # close to the word's time, and long
    left, right = norm(" ".join(tokens[:i])), norm(" ".join(tokens[i:]))
    for a, b, depth in near[:4]:
        end, begin = min(b, a + 0.2), max(a, b - 0.15)
        h1 = norm(" ".join(x[2] for x in sound.hear(s, end)))
        if not (h1 and same(h1[-1], left[-1]) and (len(left) < 2 or len(h1) < 2 or same(h1[-2], left[-2]))):
            log(f"      {a:.2f}-{b:.2f} {depth:.0f}dB no: first half heard as: {' '.join(h1)}")
            continue
        h2 = norm(" ".join(x[2] for x in sound.hear(begin, e)))
        if not (h2 and same(h2[0], right[0]) and (len(right) < 2 or len(h2) < 2 or same(h2[1], right[1]))):
            log(f"      {a:.2f}-{b:.2f} {depth:.0f}dB no: second half heard as: {' '.join(h2)}")
            continue
        log(f"      {a:.2f}-{b:.2f} {depth:.0f}dB ok: {' '.join(h1)} | {' '.join(h2)}")
        return round(end, 2), round(begin, 2)
    return None


def split_line(sound, s, e, parts, max_words, log=lambda m: None):
    """[{s, e, t}]: the line cut where `parts` (the wanted split of its text) asks, each cut moved to the pause there.
    A wanted cut with no pause is dropped; a piece still longer than max_words is cut at another clear pause with
    3 words or more on each side, or stays long."""
    tokens = " ".join(parts).split()
    times = word_times(sound, s, e, tokens)
    voice = np.percentile(sound.level(s, e), 80)
    wanted, n = [], 0
    for p in parts[:-1]:
        n += len(p.split())
        wanted.append(n)
    cuts = {0: (None, s), len(tokens): (e, None)}

    def attempt(i):
        lo, hi = max(k for k in cuts if k < i), min(k for k in cuts if k > i)
        log(f"    cut before '{tokens[i]}' near {times[i]:.2f}")
        c = find_cut(sound, cuts[lo][1], cuts[hi][0], tokens[lo:hi], i - lo, times[i], voice, log)
        if c:
            cuts[i] = c
        return c

    for i in wanted:
        attempt(i)
    tried = set(wanted)
    while True:
        ks = sorted(cuts)
        options = [i for lo, hi in zip(ks, ks[1:]) if hi - lo > max_words
                   for i in range(lo + 3, hi - 2) if i not in tried and (norm(tokens[i - 1]) or [""])[-1] not in LEAD and sound.pauses(times[i] - 0.15, times[i] + 0.15, voice)]
        if not options:
            break
        i = max(options, key=lambda i: sum(b - a for a, b, _ in sound.pauses(times[i] - 0.2, times[i] + 0.2, voice)))
        tried.add(i)
        attempt(i)
    ks = sorted(cuts)
    return [{"s": cuts[a][1], "e": cuts[b][0], "t": " ".join(tokens[a:b])} for a, b in zip(ks, ks[1:])]
