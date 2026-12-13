"""Dat nhan ngon ngu cho giong (giu ten, mo ta, nhan khac). py -I voice_lang.py <voice_id> <ma ngon ngu, vd vi>"""
import json, os, sys, hashlib, urllib.request, urllib.error

def key(fname, var):
    for line in open(f"D:/keys/{fname}", encoding="utf-8"):
        if line.startswith(var + "="):
            return line.split("=", 1)[1].strip().strip('"')

vid, lang = sys.argv[1:3]
k = key(".env.elevenlabs", "ELEVENLABS_API_KEY")

def get():
    return json.load(urllib.request.urlopen(urllib.request.Request(
        f"https://api.elevenlabs.io/v1/voices/{vid}", headers={"xi-api-key": k}), timeout=60))

v = get()
print("truoc:", v.get("name"), "| labels", v.get("labels"), "| description", repr(v.get("description")))
labels = dict(v.get("labels") or {})
labels["language"] = lang

fields = {"name": v["name"], "description": v.get("description") or "", "labels": json.dumps(labels)}
bound = "----vl" + hashlib.sha1(os.urandom(8)).hexdigest()
body = b"".join(f"--{bound}\r\nContent-Disposition: form-data; name=\"{a}\"\r\n\r\n{b}\r\n".encode()
                for a, b in fields.items()) + f"--{bound}--\r\n".encode()
req = urllib.request.Request(f"https://api.elevenlabs.io/v1/voices/{vid}/edit", data=body, headers={
    "xi-api-key": k, "content-type": f"multipart/form-data; boundary={bound}"})
try:
    print("edit", urllib.request.urlopen(req, timeout=60).read().decode())
except urllib.error.HTTPError as e:
    print("edit HTTP", e.code, e.read().decode(errors="replace")[:500])

v = get()
print("sau:", v.get("name"), "| labels", v.get("labels"), "| description", repr(v.get("description")))
