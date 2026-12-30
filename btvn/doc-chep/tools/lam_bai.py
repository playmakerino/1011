"""Lam mot bai doc chep tu anh trang vo. Chay bang python thuong (can Pillow, numpy, opencv), tren may co D:/1011/thuyetminh.

  python lam_bai.py cat <bai> <anh> <trai,tren,phai,duoi>   # cat trang vo -> bai/<bai>/goc.jpg, va anh luoi toa do
  (viet bai/<bai>/bai.json: Claude nhin anh luoi, ghi chu va khung)
  python lam_bai.py tao <bai>                               # mo.jpg, giong doc con thieu, dien "mp3" vao bai.json
  python lam_bai.py nghe <bai>                              # may nghe lai giong, in ra de so voi chu

bai.json: {"ten": "...", "co": [rong, cao], "chu": [{"chu": "mùa xuân", "khung": [[trai, tren, phai, duoi], ...]}, ...]}
  - Moi tu mot muc; tu xuong dong co 2 khung; ca cau la mot muc. Khung om het dau va net thong xuong, khong om dau phay.
  - "doc": chu dua cho giong doc khi khac chu viet (van "uât" phai dua "uất", khong thi doc thanh "uốt").
Giong: ElevenLabs "tmp vtv", luu o giong/<ma>.mp3, dung chung cho moi bai: chu da co thi khong goi API nua.
"""
import hashlib, json, os, subprocess, sys, tempfile
os.environ["DUB_VOICE"] = "JQ41yCeqSca4q8himWdh"
os.environ["DUB_LANG"] = "vie"
sys.dont_write_bytecode = True
sys.path.insert(0, "D:/1011/thuyetminh/tools")
import cv2
import numpy as np
from PIL import Image, ImageDraw
import dub

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def thu_muc(bai):
    d = os.path.join(GOC, "bai", bai)
    os.makedirs(d, exist_ok=True)
    return d


def doc_bai(bai):
    return json.load(open(os.path.join(thu_muc(bai), "bai.json"), encoding="utf-8"))


def loi_doc(c):
    t = c.get("doc", c["chu"])
    return t if t[-1] in ".!?" else t + "."


def ma(c):
    return hashlib.sha1(f"{dub.VOICE_ID}|{loi_doc(c).lower()}".encode()).hexdigest()[:10]


def mp3(c):
    return os.path.join(GOC, "giong", ma(c) + ".mp3")


def cat(bai, anh, khung):
    im = Image.open(anh).convert("RGB").crop(tuple(int(v) for v in khung.split(",")))
    im.save(os.path.join(thu_muc(bai), "goc.jpg"), quality=85)
    d = ImageDraw.Draw(im)
    for x in range(0, im.width, 100):
        d.line((x, 0, x, im.height), fill="red"); d.text((x + 2, 2), str(x), fill="red")
    for y in range(0, im.height, 100):
        d.line((0, y, im.width, y), fill="red"); d.text((2, y + 2), str(y), fill="red")
    p = os.path.join(tempfile.gettempdir(), f"luoi-{bai}.png")
    im.save(p)
    print(im.size, p)


def trang_ke(im):
    """Trang vo chi con dong ke, khong con chu: trang web cho no han qua bang giay.
    Chi giu net toi lien thang tu 121 diem anh tro len (ngang hoac doc, nghieng toi 2 do); net chu ngan hon nen mat."""
    toi = cv2.GaussianBlur(255 - np.asarray(im.convert("L")), (3, 3), 0)
    n, ra = 121, np.zeros_like(toi)
    for ngang in (True, False):
        nen = cv2.blur(toi, (9, 1) if ngang else (1, 9))
        for lech in range(-4, 5):
            k = np.zeros((n, n), np.uint8)
            a, b = (0, n // 2 - lech), (n - 1, n // 2 + lech)
            cv2.line(k, a if ngang else a[::-1], b if ngang else b[::-1], 1)
            ra = np.maximum(ra, cv2.morphologyEx(nen, cv2.MORPH_OPEN, k))
    return Image.fromarray(255 - ra)


def tao(bai):
    d, b = thu_muc(bai), doc_bai(bai)
    im = Image.open(os.path.join(d, "goc.jpg")).convert("RGB")
    b["co"] = list(im.size)
    trang_ke(im).save(os.path.join(d, "mo.jpg"), quality=82)
    os.makedirs(os.path.join(GOC, "giong"), exist_ok=True)
    moi = [c for c in b["chu"] if not os.path.exists(mp3(c))]
    if moi:
        with tempfile.TemporaryDirectory() as w:
            dub.write_srt(os.path.join(w, "b.vi.srt"), [{"start": i * 5, "end": i * 5 + 4, "text": loi_doc(c)} for i, c in enumerate(moi)])
            dub.tts(w, "b")
            for c in moi:
                x = np.frombuffer(open(dub.tts_path(w, loi_doc(c)), "rb").read(), dtype=np.int16)
                to = np.flatnonzero(np.abs(x.astype(int)) > 150)   # nguong thap: khong cut am cuoi t, p, c
                x = x[max(to[0] - 1200, 0):to[-1] + 2400]
                subprocess.run([dub.FFMPEG, "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(dub.RATE), "-ac", "1", "-i", "-",
                                "-af", "adelay=80,apad=pad_dur=0.15", "-b:a", "64k", mp3(c)], input=x.tobytes(), check=True)
    for c in b["chu"]:
        c["mp3"] = ma(c)
    with open(os.path.join(d, "bai.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write('{"ten": %s, "co": %s, "chu": [\n' % (json.dumps(b["ten"], ensure_ascii=False), json.dumps(b["co"])))
        f.write(",\n".join("  " + json.dumps(c, ensure_ascii=False) for c in b["chu"]) + "\n]}\n")
    p = os.path.join(GOC, "bai", "ds.json")          # danh sach bai; trang web mo bai cuoi cung
    ds = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []
    if bai not in ds:
        json.dump(ds + [bai], open(p, "w", encoding="utf-8"))
    print(f"{len(b['chu'])} chu, {len(moi)} giong moi")


def nghe(bai):
    b = doc_bai(bai)
    with tempfile.TemporaryDirectory() as w:
        pcm = b""
        for c in b["chu"]:
            pcm += subprocess.run([dub.FFMPEG, "-loglevel", "error", "-i", mp3(c), "-f", "s16le", "-ar", "24000", "-ac", "1", "-"],
                                  capture_output=True, check=True).stdout + bytes(48000)
        a = os.path.join(w, "a.m4a")
        subprocess.run([dub.FFMPEG, "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "-", "-c:a", "aac", a], input=pcm, check=True)
        dub.stt(w, "kt", a)
        print("chu :", " | ".join(c["chu"] for c in b["chu"]))
        print("nghe:", " | ".join(c["text"] for c in dub.read_srt(os.path.join(w, "kt.zh.srt"))))


if __name__ == "__main__":
    {"cat": cat, "tao": tao, "nghe": nghe}[sys.argv[1]](*sys.argv[2:])
