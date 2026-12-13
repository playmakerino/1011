"""Thuyet minh tieng Viet cho video tieng Trung (hoac ngon ngu khac: DUB_LANG=kor).

  py -I dub.py stt       <workdir> <name> <video>  # video -> <name>.zh.srt (ElevenLabs Scribe)
  py -I dub.py translate <workdir> <name>          # <name>.zh.srt -> <name>.vi.srt (Claude)
  py -I dub.py tts       <workdir> <name>          # <name>.vi.srt -> tts/*.pcm (ElevenLabs, co cache)
  py -I dub.py fit       <workdir> <name>          # cau doc lan sang cau sau -> Claude rut gon -> doc lai rieng cau do
  py -I dub.py mix      <workdir> <name> <video>  # ghep giong vao video -> <name>.thuyetminh.mp4

Key: D:/keys/.env.anthropic, D:/keys/.env.elevenlabs
"""
import hashlib, json, os, re, subprocess, sys, time, urllib.error, urllib.request, wave

sys.stdout.reconfigure(encoding="utf-8")

FFBIN = r"C:\Users\Admin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
FFMPEG = os.path.join(FFBIN, "ffmpeg.exe")
CLAUDE_MODEL = "claude-opus-5-5"
TTS_MODEL = "eleven_v4_turbo"
VOICE_ID = os.environ.get("DUB_VOICE", "rrhvcNZ7hQqgAyf9jM8A")  # mac dinh "tmp vtv 2" (giong VTV1); Tam Mao dung "tmp vtv" = JQ41yCeqSca4q8himWdh (DUB_VOICE)
RATE = 24000                        # pcm_24000: 16-bit mono
VOICE_SETTINGS = {"stability": 1.0, "similarity_boost": 0.9}  # on dinh toi da: giong clone hay troi sang giong nam o cau ngan
TTS_WORKERS = 3                     # so cau doc cung luc (goi Starter: toi da 3 yeu cau dong thoi)
MAX_TEMPO = 1.35                  # cau dai hon khe thi doc nhanh toi da 1.35 lan
ORIG_VOLUME = 0.3                   # tieng goc 30% khi co giong doc
ORIG_RAISED = 0.6                   # tieng goc 60% o khoang khong co giong doc
RAISE_GAP = 10.0                    # khoang trong tu 10 giay moi nang tieng goc
RAISE_FADE = 1.5                    # thoi gian keo len / ha xuong (giay)
CHARS_PER_SEC = 11                # toc do doc tieng Viet uoc tinh, de gioi han do dai cau dich
SRC_LANG = os.environ.get("DUB_LANG", "zho")  # ngon ngu goc cho Scribe: zho (mac dinh), kor...
LANG_NAME = {"zho": "tiếng Trung", "kor": "tiếng Hàn"}.get(SRC_LANG, SRC_LANG)


def key(fname, var):
    for line in open(f"D:/keys/{fname}", encoding="utf-8"):
        if line.startswith(var + "="):
            return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit(f"{var} not found in D:/keys/{fname}")


# ---------- srt ----------
def ts(s):
    h, m, rest = s.strip().split(":")
    sec, ms = rest.replace(".", ",").split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def fmt(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def read_srt(path):
    cues = []
    for block in re.split(r"\n\s*\n", open(path, encoding="utf-8-sig").read().strip()):
        lines = block.strip().splitlines()
        i = next((n for n, l in enumerate(lines) if "-->" in l), None)
        if i is None:
            continue
        a, b = lines[i].split("-->")
        text = " ".join(l.strip() for l in lines[i + 1:]).strip()
        if text:
            cues.append({"start": ts(a), "end": ts(b), "text": text})
    return cues


def write_srt(path, cues, field="text"):
    with open(path, "w", encoding="utf-8") as f:
        for n, c in enumerate(cues, 1):
            f.write(f"{n}\n{fmt(c['start'])} --> {fmt(c['end'])}\n{c[field]}\n\n")


# ---------- stt (ElevenLabs Scribe) ----------
STT_MODEL = "scribe_v2"


def stt(work, name, video):
    audio = os.path.join(work, f"{name}.m4a")
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", video, "-vn", "-c:a", "copy", audio], check=True)
    fields = {"model_id": STT_MODEL, "language_code": SRC_LANG, "tag_audio_events": "false",
              "timestamps_granularity": "word", "diarize": "true",  # xuat srt bat buoc co diarize
              "additional_formats": json.dumps([{"format": "srt", "max_segment_chars": 28,
                                                 "max_segment_duration_s": 6, "segment_on_silence_longer_than_s": 0.6,
                                                 "include_speakers": False, "include_timestamps": True}])}
    bound = "----dub" + hashlib.sha1(os.urandom(8)).hexdigest()
    body = b"".join(f"--{bound}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in fields.items())
    body += (f"--{bound}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}.m4a\"\r\n"
             "Content-Type: audio/mp4\r\n\r\n").encode() + open(audio, "rb").read() + f"\r\n--{bound}--\r\n".encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, headers={
        "xi-api-key": key(".env.elevenlabs", "ELEVENLABS_API_KEY"), "content-type": f"multipart/form-data; boundary={bound}"})
    t0 = time.time()
    try:
        r = json.load(urllib.request.urlopen(req, timeout=1800))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"stt HTTP {e.code} {e.read().decode(errors='replace')[:500]}")
    json.dump(r, open(os.path.join(work, f"{name}.stt.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"stt {time.time() - t0:.0f}s, language {r.get('language_code')} ({r.get('language_probability')})")
    zh_from_stt(work, name)


def zh_from_stt(work, name):
    """<name>.stt.json (ket qua Scribe) -> <name>.zh.srt da don."""
    r = json.load(open(os.path.join(work, f"{name}.stt.json"), encoding="utf-8"))
    srt = next(f["content"] for f in r.get("additional_formats") or [] if f and f.get("requested_format") == "srt")
    zh = os.path.join(work, f"{name}.zh.srt")
    open(zh, "w", encoding="utf-8").write(srt)
    # Scribe tach tung chu Han bang dau cach (tieng Han Quoc thi giu dau cach); bo cau chi con dau cau
    squash = (lambda t: re.sub(r"\s+", "", t)) if SRC_LANG == "zho" else (lambda t: re.sub(r"\s+", " ", t).strip())
    cues = [{**c, "text": squash(c["text"]).lstrip("，。？！.,?! ")} for c in read_srt(zh)]
    cues = [c for c in cues if re.search(r"\w", c["text"])]
    # Scribe cat cau theo so ky tu: noi manh vao cau truoc neu cau truoc chua ket thuc va lien nhau
    merged = []
    for c in cues:
        p = merged[-1] if merged else None
        if p and not re.search(r"[。！？!?.]$", p["text"]) and c["start"] - p["end"] < 0.3 and c["end"] - p["start"] < 12:
            p["text"] += ("" if SRC_LANG == "zho" else " ") + c["text"]; p["end"] = c["end"]
        else:
            merged.append(dict(c))
    write_srt(zh, merged)
    print(f"{name}.zh.srt: {len(merged)} cues")


# ---------- translate ----------
PROMPT = """Bạn dịch lời thoại phim truyền hình {lang} sang tiếng Việt để làm thuyết minh (một người đọc lồng lên tiếng gốc).
Lời gốc do máy nhận dạng giọng nói tạo ra nên có thể sai chữ, thiếu dấu câu; hãy đoán theo ngữ cảnh.
Yêu cầu:
- Văn nói tự nhiên, xưng hô hợp với quan hệ nhân vật và giữ thống nhất suốt phim.
- Mỗi câu không vượt quá số ký tự "max" cho sẵn (để đọc kịp trong thời lượng câu gốc). Ngắn gọn hơn bản gốc cũng được, miễn giữ ý.
- Không thêm chú thích, không ghi tên người nói.
- Bỏ hết tiếng cảm thán, tiếng đệm (啊, 哎, 嗯, 哦, 呀, 哎呀, 哎哟, 唉, 아, 어, 음, 응, 야, 아이고...): không dịch thành "Á", "Ơ", "Ừ", "Ừm", "A", "Ôi", "Ôi chao", "Ối", "Ái chà"... Câu chỉ có tiếng cảm thán: để chuỗi rỗng "". Câu có cả lời: chỉ dịch phần lời.
- Câu gốc chỉ là tiếng ồn, tiếng hát vô nghĩa, hoặc rõ ràng nhận dạng sai không thể đoán: để chuỗi rỗng "".
Trả về DUY NHẤT một mảng JSON các chuỗi, đúng {n} phần tử, theo đúng thứ tự id."""


INTERJ = {"á", "a", "à", "ơ", "ờ", "ừ", "ừm", "ưm", "ừ hử", "hừ", "hử", "ôi", "ối", "ồ", "ô", "ôi chao", "ái chà",
          "chà", "ây", "ê", "hả", "ha", "hì", "hừm", "ối chà", "trời", "ôi trời", "ái", "úi", "oái"}


def only_interjection(text):
    """Cau chi gom tieng cam than (vd "Á á á.", "Ơ.", "Ôi chao")."""
    rest = re.sub(r"[^\w\s]", " ", text.lower()).split()
    i = 0
    while i < len(rest):
        if i + 1 < len(rest) and f"{rest[i]} {rest[i + 1]}" in INTERJ:
            i += 2
        elif rest[i] in INTERJ:
            i += 1
        else:
            return False
    return True


def claude(system, user):
    body = json.dumps({"model": CLAUDE_MODEL, "max_tokens": 16000, "system": system,
                       "messages": [{"role": "user", "content": user}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": key(".env.anthropic", "ANTHROPIC_API_KEY"),
        "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=600))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"claude HTTP {e.code} {e.read().decode(errors='replace')[:500]}")
    return "".join(b.get("text", "") for b in r["content"]), r["usage"]


def manual(work, tag, payload):
    """Che do dich tay (khi khong goi duoc API Claude): bat bang bien moi truong DUB_MANUAL=1.
    Ghi manual/<tag>.in.json; neu da co manual/<tag>.out.json (mang JSON chuoi) thi tra ve noi dung do."""
    d = os.path.join(work, "manual")
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, f"{tag}.out.json")
    if os.path.exists(out):
        return open(out, encoding="utf-8").read()
    json.dump(payload, open(os.path.join(d, f"{tag}.in.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return None


def prep(work, name):
    """DUB_MANUAL: ghi het cac doan can dich ra manual/tr_NNN.in.json cung luc (khong kem ngu canh cau truoc)."""
    cues = read_srt(os.path.join(work, f"{name}.zh.srt"))
    for s in range(0, len(cues), 120):
        items = []
        for n, c in enumerate(cues[s:s + 120]):
            nxt = cues[s + n + 1]["start"] if s + n + 1 < len(cues) else c["end"] + 2
            slot = max(c["end"], min(nxt, c["end"] + 1.5)) - c["start"]
            items.append({"id": n, "max": max(8, int(slot * MAX_TEMPO * CHARS_PER_SEC)), "zh": c["text"]})
        manual(work, f"tr_{s:03}", items)
    print(f"prep: {len(cues)} cues -> manual/tr_*.in.json")


def notes_file(work):
    """notes.txt rieng cua tap neu co, khong thi notes.txt chung cua phim (thu muc cha)."""
    for p in (os.path.join(work, "notes.txt"), os.path.join(os.path.dirname(os.path.abspath(work)), "notes.txt")):
        if os.path.exists(p):
            return p
    return None


def translate(work, name):
    cues = read_srt(os.path.join(work, f"{name}.zh.srt"))
    notes_path = notes_file(work)  # ghi chu nhan vat, xung ho
    notes = open(notes_path, encoding="utf-8").read().strip() if notes_path else ""
    out, done_vi = [], []
    for s in range(0, len(cues), 120):
        chunk = cues[s:s + 120]
        items = []
        for n, c in enumerate(chunk):
            nxt = cues[s + n + 1]["start"] if s + n + 1 < len(cues) else c["end"] + 2
            slot = max(c["end"], min(nxt, c["end"] + 1.5)) - c["start"]
            items.append({"id": n, "max": max(8, int(slot * MAX_TEMPO * CHARS_PER_SEC)), "zh": c["text"]})
        ctx = "\n".join(done_vi[-15:])
        user = (f"Ghi chú về nhân vật và xưng hô (bắt buộc theo):\n{notes}\n\n" if notes else "") + \
               (f"Các câu tiếng Việt đã dịch ngay trước đoạn này (để giữ xưng hô):\n{ctx}\n\n" if ctx else "") + \
               "Đoạn cần dịch:\n" + json.dumps(items, ensure_ascii=False)
        if os.environ.get("DUB_MANUAL"):
            text, usage = manual(work, f"tr_{s:03}", items), {"input_tokens": 0, "output_tokens": 0}
            if text is None:
                raise SystemExit(f"manual: thieu manual/tr_{s:03}.out.json")
        else:
            text, usage = claude(PROMPT.replace("{n}", str(len(chunk))).replace("{lang}", LANG_NAME), user)
        vi = json.loads(text[text.index("["):text.rindex("]") + 1])
        if len(vi) != len(chunk):
            raise SystemExit(f"chunk {s}: got {len(vi)} lines, expected {len(chunk)}")
        for c, v in zip(chunk, vi):
            out.append({**c, "vi": v.strip()})
        done_vi += [v for v in vi if v.strip()]
        print(f"translate {s + len(chunk)}/{len(cues)}  tokens in {usage['input_tokens']} out {usage['output_tokens']}")
    out = [c for c in out if c["vi"] and not only_interjection(c["vi"])]
    write_srt(os.path.join(work, f"{name}.vi.srt"), out, "vi")
    print(f"wrote {name}.vi.srt: {len(out)} cues, {sum(len(c['vi']) for c in out)} chars")


# ---------- tts ----------
def tts_path(work, text):
    h = hashlib.sha1(f"{VOICE_ID}|{TTS_MODEL}|{json.dumps(VOICE_SETTINGS, sort_keys=True)}|{text}".encode()).hexdigest()[:16]
    return os.path.join(work, "tts", f"{h}.pcm")


def tts(work, name):
    cues = read_srt(os.path.join(work, f"{name}.vi.srt"))
    os.makedirs(os.path.join(work, "tts"), exist_ok=True)
    k = key(".env.elevenlabs", "ELEVENLABS_API_KEY")
    todo, seen = [], set()
    for n, c in enumerate(cues):
        p = tts_path(work, c["text"])
        if not os.path.exists(p) and p not in seen:
            seen.add(p)
            todo.append(n)

    def one(n):
        c = cues[n]
        p = tts_path(work, c["text"])
        body = json.dumps({"text": c["text"], "model_id": TTS_MODEL, "language_code": "vi",
                           "voice_settings": VOICE_SETTINGS, "seed": 1011,
                           "previous_text": cues[n - 1]["text"] if n else None,
                           "next_text": cues[n + 1]["text"] if n + 1 < len(cues) else None}).encode()
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=pcm_{RATE}"
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, data=body, headers={"xi-api-key": k, "content-type": "application/json"})
                data = urllib.request.urlopen(req, timeout=120).read()
                break
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace")[:300]
                if e.code in (429, 500, 502, 503) and attempt < 3:
                    time.sleep(5 * (attempt + 1))
                    continue
                raise SystemExit(f"cue {n + 1}: HTTP {e.code} {msg}")
        with open(p + ".tmp", "wb") as f:
            f.write(data)
        os.replace(p + ".tmp", p)
        return len(c["text"])

    # goi song song TTS_WORKERS cau (goi Starter gioi han so yeu cau dong thoi; 429 thi tu thu lai)
    from concurrent.futures import ThreadPoolExecutor
    new_chars = 0
    with ThreadPoolExecutor(TTS_WORKERS) as ex:
        for i, chars in enumerate(ex.map(one, todo), 1):
            new_chars += chars
            if i % 50 == 0:
                print(f"tts {i}/{len(todo)}  new chars {new_chars}")
    print(f"tts done: {len(cues)} cues, {len(todo)} new, new chars this run {new_chars}")


# ---------- fit: rut gon cau doc lan sang cau sau ----------
FIT_PROMPT = """Đây là các câu thuyết minh tiếng Việt đọc không kịp trong thời lượng. Viết lại mỗi câu ngắn hơn,
không vượt quá số ký tự "max", giữ ý chính và giữ đúng xưng hô (xem câu trước/sau để hiểu ngữ cảnh).
Không thêm tiếng cảm thán. Trả về DUY NHẤT một mảng JSON các chuỗi, đúng {n} phần tử, theo đúng thứ tự id."""


def load_clip(work, text):
    """PCM cua cau, bo khoang lang ElevenLabs de o dau/cuoi (cau 1 chu dai ~0.8 giay vi khoang lang nay)."""
    import numpy as np
    pcm = open(tts_path(work, text), "rb").read()
    x = np.frombuffer(pcm, dtype=np.int16)
    loud = np.flatnonzero(np.abs(x) > 600)
    if not len(loud):
        return pcm
    pad = int(0.03 * RATE)
    a, b = max(loud[0] - pad, 0), min(loud[-1] + pad, len(x))
    return x[a:b].tobytes()


def overruns(work, cues):
    """Mo phong cach mix dat cau: tra ve [(n, thoi luong doc, khe)] cac cau van lan sau khi doc nhanh toi da."""
    out, cursor = [], 0.0
    for n, c in enumerate(cues):
        dur = len(load_clip(work, c["text"])) / 2 / RATE
        start = max(c["start"], cursor)
        nxt = cues[n + 1]["start"] if n + 1 < len(cues) else start + 60
        room = max(nxt - start, 0.3)
        played = min(dur, max(room, dur / MAX_TEMPO))
        if played > room + 0.05:
            out.append((n, dur, room))
        cursor = start + played + 0.1
    return out


def fit(work, name, rounds=2):
    path = os.path.join(work, f"{name}.vi.srt")
    for r in range(rounds):
        cues = read_srt(path)
        bad = overruns(work, cues)
        # khong rut gon cau ngan hoac xuong duoi 8 ky tu (lan truoc ra manh vo nghia "này.", "cầm.")
        bad = [(n, dur, room) for n, dur, room in bad
               if len(cues[n]["text"]) > 12 and len(cues[n]["text"]) * room * MAX_TEMPO / dur * 0.9 >= 8]
        print(f"fit round {r + 1}: {len(bad)} cues overrun and can be shortened")
        if not bad:
            return
        items = [{"id": i, "max": max(8, int(len(cues[n]["text"]) * room * MAX_TEMPO / dur * 0.9)),
                  "vi": cues[n]["text"],
                  "truoc": cues[n - 1]["text"] if n else "",
                  "sau": cues[n + 1]["text"] if n + 1 < len(cues) else ""}
                 for i, (n, dur, room) in enumerate(bad)]
        for s in range(0, len(items), 100):
            part = items[s:s + 100]
            if os.environ.get("DUB_MANUAL"):
                text = manual(work, f"fit_{r + 1}_{s:03}", part)
                if text is None:
                    raise SystemExit(f"manual: thieu manual/fit_{r + 1}_{s:03}.out.json")
            else:
                text, _ = claude(FIT_PROMPT.replace("{n}", str(len(part))), json.dumps(part, ensure_ascii=False))
            short = json.loads(text[text.index("["):text.rindex("]") + 1])
            if len(short) != len(part):
                raise SystemExit(f"fit: got {len(short)} lines, expected {len(part)}")
            for it, v in zip(part, short):
                if v.strip():
                    cues[bad[it["id"]][0]]["text"] = v.strip()
        write_srt(path, cues)
        tts(work, name)
    print(f"fit done: {len(overruns(work, read_srt(path)))} cues still overrun")


# ---------- mix ----------
def speed_up(pcm, tempo):
    r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "1",
                        "-i", "-", "-af", f"atempo={tempo:.3f}", "-f", "s16le", "-"],
                       input=pcm, capture_output=True, check=True)
    return r.stdout


def duration(video):
    r = subprocess.run([os.path.join(FFBIN, "ffprobe.exe"), "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", video], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def gain_envelope(work, name, spans, total):
    """Duong am luong tieng goc (1000 mau/giay): ORIG_VOLUME khi co giong doc,
    ORIG_RAISED o khoang trong >= RAISE_GAP giay, len/xuong theo duong cong RAISE_FADE giay."""
    import numpy as np
    sr = 1000
    env = np.full(int(total * sr) + 1, ORIG_VOLUME, dtype=np.float64)
    edges = [(0.0, 0.0)] + spans + [(total, total)]
    raised = 0
    for (_, a), (b, _) in zip(edges, edges[1:]):
        up0, dn1 = a + 0.3, b - 0.3  # chua tang ngay khi vua doc xong; ha xong truoc cau sau
        if dn1 - up0 < RAISE_GAP - 0.6:
            continue
        fade = min(RAISE_FADE, (dn1 - up0) / 3)
        i0, i1, i2, i3 = (int(t * sr) for t in (up0, up0 + fade, dn1 - fade, dn1))
        ramp = lambda n: ORIG_VOLUME + (ORIG_RAISED - ORIG_VOLUME) * (1 - np.cos(np.linspace(0, np.pi, n))) / 2
        env[i0:i1] = ramp(i1 - i0)
        env[i1:i2] = ORIG_RAISED
        env[i2:i3] = ramp(i3 - i2)[::-1]
        raised += 1
    path = os.path.join(work, f"{name}.gain.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((env * 32767).astype("<i2").tobytes())
    return path, raised


def mix(work, name, video):
    cues = read_srt(os.path.join(work, f"{name}.vi.srt"))
    track = bytearray()
    spans = []
    cursor = 0.0
    late, late_s = 0, 0.0
    for n, c in enumerate(cues):
        pcm = load_clip(work, c["text"])
        start = max(c["start"], cursor)
        nxt = cues[n + 1]["start"] if n + 1 < len(cues) else start + 60
        room = max(nxt - start, 0.3)
        dur = len(pcm) / 2 / RATE
        if dur > room:
            pcm = speed_up(pcm, min(dur / room, MAX_TEMPO))
            dur = len(pcm) / 2 / RATE
        if dur > room + 0.05:
            late += 1
            late_s += dur - room
        off = int(start * RATE) * 2
        if len(track) < off:
            track += bytes(off - len(track))
        track[off:off + len(pcm)] = pcm
        spans.append((start, start + dur))
        cursor = start + dur + 0.1
    wav = os.path.join(work, f"{name}.voice.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(bytes(track))
    print(f"voice track {len(track) / 2 / RATE:.1f}s, {late} cues ran past the next cue (total {late_s:.1f}s)")
    env_wav, raised = gain_envelope(work, name, spans, duration(video))
    print(f"original audio raised in {raised} gaps")
    out = os.path.join(work, f"{name}.thuyetminh.mp4")
    # tieng goc nhan voi duong am luong: 30% khi co giong doc, len 100% o khoang trong dai, doi cham
    fc = ("[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=1.6[vo];"
          "[2:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[env];"
          "[0:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo[o];"
          "[o][env]amultiply[orig];"
          "[orig][vo]amix=inputs=2:normalize=0:duration=first[a]")
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", video, "-i", wav, "-i", env_wav,
                    "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    cmd, work, name = sys.argv[1:4]
    {"stt": lambda: stt(work, name, sys.argv[4]), "zh": lambda: zh_from_stt(work, name), "prep": lambda: prep(work, name),
     "translate": lambda: translate(work, name), "tts": lambda: tts(work, name), "fit": lambda: fit(work, name),
     "mix": lambda: mix(work, name, sys.argv[4])}[cmd]()
