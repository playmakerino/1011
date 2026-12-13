"""Tao instant voice clone tren ElevenLabs. py -I voice_add.py <name> <file.mp3>"""
import json, os, sys, hashlib, urllib.request, urllib.error

def key(fname, var):
    for line in open(f"D:/keys/{fname}", encoding="utf-8"):
        if line.startswith(var + "="):
            return line.split("=", 1)[1].strip().strip('"')

name, path = sys.argv[1], sys.argv[2]
fields = {"name": name, "remove_background_noise": "true"}
bound = "----va" + hashlib.sha1(os.urandom(8)).hexdigest()
body = b"".join(f"--{bound}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in fields.items())
body += (f"--{bound}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"{os.path.basename(path)}\"\r\n"
         "Content-Type: audio/mpeg\r\n\r\n").encode() + open(path, "rb").read() + f"\r\n--{bound}--\r\n".encode()
req = urllib.request.Request("https://api.elevenlabs.io/v1/voices/add", data=body, headers={
    "xi-api-key": key(".env.elevenlabs", "ELEVENLABS_API_KEY"), "content-type": f"multipart/form-data; boundary={bound}"})
try:
    print(json.load(urllib.request.urlopen(req, timeout=300)))
except urllib.error.HTTPError as e:
    print("HTTP", e.code, e.read().decode(errors="replace")[:800])
