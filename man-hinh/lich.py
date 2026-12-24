#!/usr/bin/env python3
"""Sửa lịch trên tivi (man-hinh/index.html) qua Firebase. Mỗi lệnh in ra cả lịch sau khi sửa.

  lich.py xem
  lich.py them "Học tiếng Anh" 7:00 30 [--ngay mai|2026-12-25] [--hinh 📖]     emoji hiện trên tên, việc quen thì tự có
  lich.py them "Học tiếng Anh" 8:30 den:9:00       từ 8 rưỡi đến 9 giờ
  lich.py them "Học tiếng Anh" den:9:00 30         30 phút, xong lúc 9 giờ
  lich.py them "Đọc sách" sau:"ăn cơm" 20         bắt đầu ngay khi hoạt động kia xong
  lich.py them "Đọc sách" 8:50                     thiếu số phút: tự hỏi trên tivi, chưa thêm
  lich.py them "Đọc sách" "bây giờ" 20            bắt đầu ngay; +15: bắt đầu sau 15 phút nữa
  lich.py doi "học tiếng Anh" [--luc 8:00|+15|-10] [--dai 45|+15|-10] [--ngay mai] [--ten "Tên mới"] [--hinh 📖]
  lich.py doicho "học tiếng Anh" "đọc sách"        đổi chỗ hai hoạt động
  lich.py bot "đọc sách"
  lich.py xoahet
  lich.py hoantac                                  bỏ lần sửa gần nhất
  lich.py hoi "Học tiếng Anh từ mấy giờ?"          hiện câu hỏi trên tivi, lịch giữ nguyên; lệnh sửa kế tiếp tự xoá câu hỏi
  lich.py hoi ""                                   bỏ câu hỏi
  lich.py nhin gan|xa|cangay|baygio                phóng to, thu nhỏ, xem cả ngày, về giờ hiện tại
  lich.py nhin 18:00 21:00 [--ngay mai]            xem một khoảng giờ
  lich.py nhin "đọc sách"                          xem một hoạt động

Hai hoạt động không được trùng giờ: lệnh gây trùng bị từ chối, lịch giữ nguyên, tivi tự hiện thông báo.
Giờ kiểu 24 giờ (hiểu cả "7 giờ rưỡi tối", "8 giờ kém 10"), thời lượng tính bằng phút (hiểu cả "1 tiếng rưỡi").
Tên không cần đúng dấu; trùng tên thì dùng mã #id trong lịch.
Biến môi trường TV_MA là mã tivi, 6 hoặc 12 ký tự, giống phần sau dấu # trong địa chỉ mở trên tivi."""
import argparse, base64, datetime, http.client, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

DB = os.environ.get("TV_DB", "https://a2-1011-thoi-gian-default-rtdb.asia-southeast1.firebasedatabase.app")
DAY = 1440
NOW = int(time.time() // 60) + 7 * 60  # phút theo giờ Việt Nam, máy đám mây chạy giờ khác
TODAY = NOW // DAY

# Hình có sẵn: từ hoặc cụm từ trong tên, đủ dấu. Trang tivi thay emoji bằng hình vẽ cùng khoá trong hinh.js, thêm ở đây thì
# vẽ thêm ở đó; chưa vẽ thì tivi hiện emoji. Emoji từ năm 2018 trở về trước, tivi cũ mới có
PICTURES = {word: icon for icon, words in {
    "🎹": "đánh đàn, tập đàn, học đàn, chơi đàn, đàn, piano", "🎸": "ghi ta, guitar", "🎵": "hát, học hát, nghe nhạc", "💃": "nhảy, múa",
    "📖": "học tiếng anh, tiếng anh", "📚": "đọc sách, đọc truyện, kể chuyện, học", "🔢": "học toán, làm toán, toán",
    "📝": "bài tập, làm bài, học bài, tập viết, viết, tiếng việt", "🏫": "đi học, đến trường", "🎨": "vẽ, tô màu, học vẽ",
    "😴": "ngủ, đi ngủ, ngủ trưa, nghỉ trưa", "⏰": "dậy, thức dậy, ngủ dậy", "🛋️": "nghỉ, nghỉ ngơi",
    "🦷": "đánh răng", "🛁": "tắm, đi tắm, gội đầu", "🧼": "rửa mặt, rửa tay", "👕": "thay quần áo, mặc quần áo, gấp quần áo",
    "🍚": "ăn, ăn cơm, ăn trưa, ăn tối", "🍜": "ăn sáng, ăn phở, ăn bún", "🍎": "ăn nhẹ, ăn vặt, ăn hoa quả, ăn trái cây", "🥛": "uống sữa", "💧": "uống nước", "💊": "uống thuốc",
    "🍳": "nấu ăn, nấu cơm", "🍽️": "rửa bát, rửa chén, dọn cơm", "🧹": "dọn dẹp, dọn nhà, dọn phòng, quét nhà, lau nhà", "🎒": "soạn sách, soạn cặp, chuẩn bị đồ",
    "🧸": "chơi, chơi đồ chơi", "🧩": "xếp hình, lego", "🎮": "chơi game, điện tử", "📺": "xem tivi, xem ti vi, xem phim, xem hoạt hình", "♟️": "cờ, cờ vua, chơi cờ",
    "🏸": "cầu lông, đánh cầu lông, chơi cầu lông", "⚽": "bóng đá, đá bóng, chơi bóng", "🏀": "bóng rổ", "🏊": "bơi, đi bơi, học bơi",
    "🚲": "xe đạp, đạp xe", "🏃": "chạy, chạy bộ, thể dục, tập thể dục, thể thao", "🌳": "đi dạo, đi chơi, công viên", "🛒": "đi chợ, đi siêu thị, mua sắm", "📞": "gọi điện",
}.items() for word in words.split(", ")}


def die(msg):
    sys.exit("LỖI: " + msg)


def connect():
    """Một kết nối dùng cho cả lần đọc và lần ghi; đi qua proxy nếu máy (như môi trường đám mây) có đặt."""
    u = urllib.parse.urlsplit(DB)
    kind = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
    proxy = urllib.request.getproxies().get(u.scheme)
    if not proxy or urllib.request.proxy_bypass(u.netloc):
        return kind(u.netloc, timeout=15)
    p = urllib.parse.urlsplit(proxy if "://" in proxy else "http://" + proxy)
    c = kind(p.hostname, p.port or 80, timeout=15)
    who = urllib.parse.unquote(f"{p.username}:{p.password or ''}") if p.username else ""
    c.set_tunnel(u.hostname, u.port, {"Proxy-Authorization": "Basic " + base64.b64encode(who.encode()).decode()} if who else {})
    return c


LINK = connect()


def call(method="GET", body=None):
    ma = re.sub(r"[^A-Z0-9]", "", os.environ.get("TV_MA", "").upper())
    if len(ma) not in (6, 12):
        die("TV_MA phải là mã tivi, 6 hoặc 12 ký tự")
    ma *= 12 // len(ma)  # luật Firebase cần khoá 12 ký tự: mã 6 ký tự viết hai lần
    try:
        LINK.request(method, f"/manhinh/{ma}.json", None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
        r = LINK.getresponse()
        text = r.read().decode(errors="replace")
    except (OSError, http.client.HTTPException) as e:
        die(f"không nối được Firebase ({e}); môi trường đám mây đã cho phép địa chỉ này chưa?")
    if r.status != 200:
        die(f"máy chủ trả {r.status}: {text[:200]}")
    return json.loads(text)


def plain(s):
    s = unicodedata.normalize("NFD", s.lower()).replace("đ", "d")
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).split())


def find(items, name):
    if name.startswith("#"):
        hit = [e for e in items if e["id"] == name[1:]]
    else:
        n = plain(name)
        hit = [e for e in items if plain(e["ten"]) == n] or [e for e in items if n in plain(e["ten"])]
        if len(hit) > 1:  # trùng tên: ưu tiên việc duy nhất chưa xong
            hit = [e for e in hit if e["tu"] + e["dai"] > NOW] or hit
    if not hit:
        die(f"không có hoạt động \"{name}\"\n" + show(items))
    if len(hit) > 1:
        die(f"nhiều hoạt động khớp \"{name}\", hỏi lại hoặc dùng #id\n" + show(hit))
    return hit[0]


def clock(s):
    """Phút tính từ 0 giờ: 19:30, 19h30, 7 giờ rưỡi tối, 8 giờ kém 10, bây giờ, +15 (15 phút nữa)."""
    t = plain(s)
    m = re.fullmatch(r"(?:bay ?gio|luc nay|ngay)?\s*(?:\+\s*(\d+)(?: phut)?)?", t)
    if t and m:
        return NOW - TODAY * DAY + int(m[1] or 0)  # qua nửa đêm thì lớn hơn một ngày, vẫn đúng
    m = re.fullmatch(r"(\d{1,2}) ?(?::|h|gio)? ?(?:(\d{1,2})(?: phut)?|(ruoi)|kem (\d{1,2})(?: phut)?)? ?(sang|trua|chieu|toi|dem)?", t)
    if not m or int(m[1]) > 23 or int(m[2] or 0) > 59 or int(m[4] or 0) > 59:
        die(f"giờ \"{s}\" sai, viết kiểu 19:30")
    h, part = int(m[1]), m[5]
    if part in ("chieu", "toi") and h < 12 or part == "trua" and h < 10 or part == "dem" and 6 < h < 12:
        h += 12
    elif h == 12 and part in ("sang", "toi", "dem"):
        h = 0 if part != "toi" else 24
    return h * 60 + int(m[2] or 0) + (30 if m[3] else 0) - int(m[4] or 0)


def day(s):
    if s in ("nay", None):
        return TODAY
    if s == "mai":
        return TODAY + 1
    try:
        return datetime.date.fromisoformat(s).toordinal() - datetime.date(1970, 1, 1).toordinal()
    except ValueError:
        die(f"ngày \"{s}\" sai, viết nay, mai hoặc 2026-12-25")


def number(s, old=None):
    """Số phút: 30, 30 phút, 1 tiếng rưỡi, nửa tiếng; có dấu + hoặc - thì tính từ old."""
    m = re.fullmatch(r"([+-]?) ?(?:(\d+)(?: ?phut)?|(?:(\d+)|(nua)) ?(?:tieng|gio|h)(?: ?dong ho)? ?(?:(\d+)(?: ?phut)?|(ruoi))?)", plain(s))
    if not m or (old is None and m[1]):
        die(f"số phút \"{s}\" sai")
    n = int(m[2]) if m[2] else int(m[3] or 0) * 60 + (30 if m[4] else 0) + int(m[5] or 0) + (30 if m[6] else 0)
    return n if not m[1] else old + n if m[1] == "+" else old - n


def hm(m):
    return f"{m % DAY // 60}:{m % 60:02d}"


def clash(items, e):
    """Câu báo nếu e trùng giờ với một hoạt động khác."""
    hit = [o for o in items if o["id"] != e["id"] and o["tu"] < e["tu"] + e["dai"] and e["tu"] < o["tu"] + o["dai"]]
    if not hit:
        return ""
    o = min(hit, key=lambda o: o["tu"])
    m = max(o["tu"], e["tu"])
    return f"{m // 60 % 12 or 12} giờ{f' {m % 60}' if m % 60 else ''} đang {o['ten'][:1].lower() + o['ten'][1:]} rồi"


def show(items):
    out = []
    for e in sorted(items, key=lambda e: e["tu"]):
        d = e["tu"] // DAY - TODAY
        when = {0: "hôm nay", 1: "ngày mai", -1: "hôm qua"}.get(d) or time.strftime("%d/%m", time.gmtime(e["tu"] * 60))
        out.append(f"#{e['id']} {e['ten']}: {hm(e['tu'])} đến {hm(e['tu'] + e['dai'])} {when}, {e['dai']} phút")
    return "\n".join(out) or "(lịch trống)"


def options():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="lenh", required=True)
    for name, *args in (("xem",), ("xoahet",), ("hoantac",), ("bot", "ten"), ("hoi", "cau"), ("doicho", "mot", "hai"),
                        ("them", "ten", "luc", "dai?", "--ngay", "--hinh"), ("nhin", "cho", "den?", "--ngay"),
                        ("doi", "ten_cu", "--luc", "--dai", "--ngay", "--ten", "--hinh")):
        a = sub.add_parser(name)
        for x in args:
            a.add_argument(x.rstrip("?"), **({"nargs": "?"} if x.endswith("?") else {}))
    # "--luc -10": argparse coi -10 là tên tuỳ chọn, nên nối bằng dấu bằng
    o = p.parse_args(re.sub(r"(--luc|--dai)\0(?=[+-]?\d)", r"\1=", "\0".join(sys.argv[1:])).split("\0"))
    for k in ("luc", "dai"):  # "đến:9:00" cũng như "den:9:00"
        if getattr(o, k, None):
            setattr(o, k, re.sub(r"^(đến|den) ?: ?", "den:", getattr(o, k), flags=re.I))
    return o


def picture(name, s=None):
    """Emoji cho hoạt động: s nếu đúng là emoji, không thì theo cụm từ dài nhất của PICTURES có trong tên."""
    s = (s or "").strip()
    if s and len(s) <= 8 and ord(s[0]) > 0x2000 and not any(c.isalpha() for c in s):
        return s
    t = f" {' '.join(unicodedata.normalize('NFC', name.lower()).split())} "
    return PICTURES.get(max((k for k in PICTURES if f" {k} " in t), key=len, default=""), "")


def add(items, o, used_ids):
    """Thêm hoạt động và trả về nó; chưa có số phút thì dai = 0 và chưa thêm vào lịch."""
    d = day(o.ngay) * DAY
    if o.luc.startswith("den:"):
        if not o.dai:
            die("chưa có số phút, dùng hoi")
        tu = d + clock(o.luc[4:]) - number(o.dai)
        if tu < d:  # "đến 0:00": nửa đêm cuối ngày, không phải đầu ngày
            tu += DAY
    elif o.luc.startswith("sau:"):
        e = find(items, o.luc[4:])
        tu = e["tu"] + e["dai"]
    else:
        tu = d + clock(o.luc)
    used = [e["mau"] for e in items if e["tu"] // DAY == tu // DAY]
    new = {"id": str(max(used_ids, default=0) + 1), "ten": o.ten[:1].upper() + o.ten[1:], "tu": tu, "dai": 0,
           "mau": min(range(5), key=used.count), "hinh": picture(o.ten, o.hinh)}
    if o.dai:  # giờ kết thúc nhỏ hơn giờ bắt đầu là sang ngày hôm sau
        new["dai"] = (clock(o.dai[4:]) - tu) % DAY if o.dai.startswith("den:") else number(o.dai)
        items.append(new)
    return new


def change(items, o):
    if not (o.luc or o.dai or o.ngay or o.ten or o.hinh):
        die("chưa nói đổi gì: --luc, --dai, --ngay, --ten hoặc --hinh")
    e = find(items, o.ten_cu)
    if o.ngay:
        e["tu"] = day(o.ngay) * DAY + e["tu"] % DAY
    if o.luc:
        e["tu"] = number(o.luc, e["tu"]) if o.luc[0] in "+-" else e["tu"] // DAY * DAY + clock(o.luc)
    if o.dai:
        e["dai"] = number(o.dai, e["dai"])
    if o.ten:
        e["ten"] = o.ten
    if o.ten or o.hinh:
        e["hinh"] = picture(e["ten"], o.hinh) or e.get("hinh", "")
    return [e] if o.luc or o.dai or o.ngay else []


def swap(items, o):
    """Việc sau lên đầu, việc trước kết thúc ở chỗ việc sau từng kết thúc: dài ngắn khác nhau cũng không đè lên nhau."""
    x, y = sorted((find(items, o.mot), find(items, o.hai)), key=lambda e: e["tu"])
    x["tu"], y["tu"] = y["tu"] + y["dai"] - x["dai"], x["tu"]
    return [x, y]


def place(items, o):
    if o.den:
        tu = day(o.ngay) * DAY + clock(o.cho)
        return [tu, tu + ((clock(o.den) - tu) % DAY or DAY)]
    if o.cho in ("gan", "xa", "cangay", "baygio"):
        return o.cho
    e = find(items, o.cho)
    return [e["tu"], e["tu"] + e["dai"]]


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    o = options()
    cur = call() or {}
    # d là danh sách hoạt động, hoặc {"viec": danh sách, "hoi" | "bao" | "nhin": ...} khi tivi đang hỏi, báo hoặc đổi chỗ xem
    d = json.loads(cur.get("d", "[]"))
    items, asked = (d["viec"], d.get("hoi")) if isinstance(d, dict) else (d, None)
    before, undo = json.dumps(items, ensure_ascii=False), cur.get("truoc", "[]")

    def finish(message, d, truoc):
        call("PUT", {"d": json.dumps(d, ensure_ascii=False), "truoc": truoc, "at": {".sv": "timestamp"}})
        print(message), print(show(d["viec"] if isinstance(d, dict) else d))

    def tell(message, key, value):
        """Hiện một điều trên tivi, lịch và lần hoàn tác giữ nguyên."""
        old = json.loads(before)
        finish(message, {"viec": old, key: value} if value else old, undo)

    if o.lenh == "xem":
        print("Bây giờ", hm(NOW)), print(show(items))
        if asked:
            print("Đang hỏi trên tivi:", asked)
        return
    if o.lenh == "hoi":
        cau = o.cau.strip()
        return tell("ĐANG HỎI TRÊN TIVI" if cau else "ĐÃ BỎ CÂU HỎI", "hoi", cau)
    if o.lenh == "nhin":
        return tell("XONG", "nhin", place(items, o))

    changed = []
    if o.lenh == "hoantac":
        if not cur:
            die("không có gì để hoàn tác")
        items = json.loads(undo)
    elif o.lenh == "xoahet":
        items = []
    elif o.lenh == "bot":
        items.remove(find(items, o.ten))
    elif o.lenh == "doicho":
        changed = swap(items, o)
    elif o.lenh == "doi":
        changed = change(items, o)
    else:
        changed = [add(items, o, {int(e["id"]) for e in items + json.loads(undo)})]
    ask = o.lenh == "them" and not o.dai
    if not ask and any(not 1 <= e["dai"] <= DAY for e in items):
        die("thời lượng phải từ 1 phút đến 24 tiếng")
    busy = next(filter(None, (clash(items, {**e, "dai": e["dai"] or 1}) for e in changed)), "")
    if busy:
        return tell(f"TỪ CHỐI, tivi đang báo: {busy}", "bao", busy)
    if ask:
        cau = f"{changed[0]['ten']} trong bao lâu?"
        return tell(f"CHƯA THÊM, còn thiếu số phút. Tivi đang hỏi: {cau}", "hoi", cau)
    if o.lenh != "hoantac":
        items = [e for e in items if e["tu"] + e["dai"] > NOW - DAY]  # bỏ việc đã xong hơn 1 ngày
        for e in items:
            e.setdefault("hinh", picture(e["ten"]))  # việc thêm từ trước khi có hình
    finish("XONG", items, before)


main()
