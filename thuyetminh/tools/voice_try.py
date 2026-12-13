"""Xoa mo ta giong + doc thu 1 cau. py -I voice_try.py <voice_id> <name> <out.mp3> <cau>"""
import json, os, sys, hashlib, urllib.request, urllib.error

def key(fname, var):
    for line in open(f"D:/keys/{fname}", encoding="utf-8"):
        if line.startswith(var + "="):
            return line.split("=", 1)[1].strip().strip('"')

vid, name, out, text = sys.argv[1:5]
k = key(".env.elevenlabs", "ELEVENLABS_API_KEY")

# xoa mo ta: edit voice voi description rong
bound = "----vt" + hashlib.sha1(os.urandom(8)).hexdigest()
body = b"".join(f"--{bound}\r\nContent-Disposition: form-data; name=\"{a}\"\r\n\r\n{b}\r\n".encode()
                for a, b in {"name": name, "description": ""}.items()) + f"--{bound}--\r\n".encode()
req = urllib.request.Request(f"https://api.elevenlabs.io/v1/voices/{vid}/edit", data=body, headers={
    "xi-api-key": k, "content-type": f"multipart/form-data; boundary={bound}"})
try:
    print("edit", urllib.request.urlopen(req, timeout=60).read().decode())
except urllib.error.HTTPError as e:
    print("edit HTTP", e.code, e.read().decode(errors="replace")[:500])
v = json.load(urllib.request.urlopen(urllib.request.Request(
    f"https://api.elevenlabs.io/v1/voices/{vid}", headers={"xi-api-key": k}), timeout=60))
print("description now:", repr(v.get("description")))

# doc thu, cung cai dat voi dub.py
payload = {"text": text, "model_id": "eleven_v4_turbo", "seed": 1011,
           "voice_settings": {"stability": 1.0, "similarity_boost": 0.9}}
req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128",
                             data=json.dumps(payload).encode(), headers={"xi-api-key": k, "content-type": "application/json"})
try:
    open(out, "wb").write(urllib.request.urlopen(req, timeout=120).read())
    print("tts ok", os.path.getsize(out))
except urllib.error.HTTPError as e:
    print("tts HTTP", e.code, e.read().decode(errors="replace")[:500])
