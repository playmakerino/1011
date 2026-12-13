"""Scribe (tieng Viet) tren 1 doan am thanh -> tim cac cum loi doc lien mach cua nguoi thuyet minh.
py -I voice_pick.py <chunk.m4a> <out_dir>"""
import json, os, sys, hashlib, urllib.request

def key(fname, var):
    for line in open(f"D:/keys/{fname}", encoding="utf-8"):
        if line.startswith(var + "="):
            return line.split("=", 1)[1].strip().strip('"')

audio, out = sys.argv[1], sys.argv[2]
fields = {"model_id": "scribe_v2", "language_code": "vie", "tag_audio_events": "false",
          "timestamps_granularity": "word", "diarize": "true"}
bound = "----vp" + hashlib.sha1(os.urandom(8)).hexdigest()
body = b"".join(f"--{bound}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in fields.items())
body += (f"--{bound}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.m4a\"\r\n"
         "Content-Type: audio/mp4\r\n\r\n").encode() + open(audio, "rb").read() + f"\r\n--{bound}--\r\n".encode()
req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, headers={
    "xi-api-key": key(".env.elevenlabs", "ELEVENLABS_API_KEY"), "content-type": f"multipart/form-data; boundary={bound}"})
r = json.load(urllib.request.urlopen(req, timeout=900))
json.dump(r, open(os.path.join(out, "stt.json"), "w", encoding="utf-8"), ensure_ascii=False)
words = [w for w in r["words"] if w.get("type") == "word"]
spk = {}
for w in words:
    spk[w.get("speaker_id")] = spk.get(w.get("speaker_id"), 0) + 1
print("speakers", spk)
# cum: cac tu cach nhau < 1.2 giay
groups, cur = [], []
for w in words:
    if cur and w["start"] - cur[-1]["end"] > 1.2:
        groups.append(cur); cur = []
    cur.append(w)
if cur: groups.append(cur)
with open(os.path.join(out, "groups.txt"), "w", encoding="utf-8") as f:
    for g in groups:
        f.write(f"{g[0]['start']:7.2f}-{g[-1]['end']:7.2f} ({g[-1]['end']-g[0]['start']:5.1f}s) {' '.join(x['text'] for x in g)}\n")
print(len(groups), "groups")
