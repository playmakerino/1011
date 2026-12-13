"""So credit ElevenLabs con lai. py -I credit.py"""
import datetime, json, urllib.request

k = next(l.split("=", 1)[1].strip().strip('"') for l in open("D:/keys/.env.elevenlabs", encoding="utf-8")
         if l.startswith("ELEVENLABS_API_KEY="))
r = json.load(urllib.request.urlopen(urllib.request.Request(
    "https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": k}), timeout=30))
used, lim = r["character_count"], r["character_limit"]
reset = datetime.datetime.fromtimestamp(r.get("next_character_count_reset_unix") or 0)
print(f"tier {r['tier']}: used {used} / {lim}, left {lim - used}, reset {reset:%Y-%m-%d %H:%M}")
