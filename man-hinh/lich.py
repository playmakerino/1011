#!/usr/bin/env python3
"""Sửa lịch trên tivi (man-hinh/index.html) qua Firebase. Mỗi lệnh in ra cả lịch sau khi sửa.

  lich.py xem
  lich.py them "Học tiếng Anh" 7:00 30 [--ngay mai|2026-12-25]
  lich.py them "Học tiếng Anh" 8:30 den:9:00       từ 8 rưỡi đến 9 giờ
  lich.py them "Học tiếng Anh" den:9:00 30         30 phút, xong lúc 9 giờ
  lich.py them "Đọc sách" sau:"ăn cơm" 20         bắt đầu ngay khi hoạt động kia xong
  lich.py them "Đọc sách" 8:50                     thiếu số phút: tự hỏi trên tivi, chưa thêm
  lich.py them "Đọc sách" "bây giờ" 20            bắt đầu ngay; +15: bắt đầu sau 15 phút nữa
  lich.py doi "học tiếng Anh" [--luc 8:00|+15|-10] [--dai 45|+15|-10] [--ngay mai] [--ten "Tên mới"]
  lich.py doicho "học tiếng Anh" "đọc sách"        đổi chỗ hai hoạt động
  lich.py bot "đọc sách"
  lich.py xoahet
  lich.py hoantac                                  bỏ lần sửa gần nhất
  lich.py hoi "Học tiếng Anh từ mấy giờ?"          hiện câu hỏi trên tivi, lịch giữ nguyên; lệnh sửa kế tiếp tự xoá câu hỏi
  lich.py nhin gan|xa|cangay|baygio                phóng to, thu nhỏ, xem cả ngày, về giờ hiện tại
  lich.py nhin 18:00 21:00 [--ngay mai]            xem một khoảng giờ
  lich.py nhin "đọc sách"                          xem một hoạt động
  lich.py hoi ""                                   bỏ câu hỏi

Hai hoạt động không được trùng giờ: lệnh gây trùng bị từ chối, lịch giữ nguyên, tivi tự hiện thông báo.
Giờ kiểu 24 giờ (hiểu cả "7 giờ rưỡi tối", "8 giờ kém 10"), thời lượng tính bằng phút (hiểu cả "1 tiếng rưỡi"). Tên không cần đúng dấu; trùng tên thì dùng mã #id trong lịch.
Biến môi trường TV_MA là mã tivi, 6 hoặc 12 ký tự, giống phần sau dấu # trong địa chỉ mở trên tivi."""
import argparse, datetime, json, os, re, sys, time, unicodedata, urllib.error, urllib.request

DB = os.environ.get("TV_DB", "https://a2-1011-thoi-gian-default-rtdb.asia-southeast1.firebasedatabase.app")
DAY = 1440
NOW = int(time.time() // 60) + 7 * 60  # phút theo giờ Việt Nam, máy đám mây chạy giờ khác
TODAY = NOW // DAY


def die(msg):
    sys.exit("LỖI: " + msg)


def call(method="GET", body=None):
    ma = re.sub(r"[^A-Z0-9]", "", os.environ.get("TV_MA", "").upper())
    if len(ma) not in (6, 12):
        die("TV_MA phải là mã tivi, 6 hoặc 12 ký tự")
    ma *= 12 // len(ma)  # luật Firebase cần khoá 12 ký tự: mã 6 ký tự viết hai lần
    req = urllib.request.Request(f"{DB}/manhinh/{ma}.json", method=method,
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        die(f"máy chủ trả {e.code}: {e.read().decode(errors='replace')[:200]}")
    except OSError as e:
        die(f"không nối được Firebase ({e}); môi trường đám mây đã cho phép địa chỉ này chưa?")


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


def say(cur, items, key, text):
    """Hiện một câu trên tivi, lịch và lần hoàn tác giữ nguyên. key: hoi (chờ trả lời), bao (thông báo, tự ẩn) hoặc nhin (đổi chỗ xem)."""
    d = {"viec": items, key: text} if text else items
    call("PUT", {"d": json.dumps(d, ensure_ascii=False), "truoc": cur.get("truoc", "[]"), "at": {".sv": "timestamp"}})


def clash(items, e):
    """Câu báo nếu e trùng giờ với một hoạt động khác."""
    hit = [o for o in items if o is not e and o["tu"] < e["tu"] + e["dai"] and e["tu"] < o["tu"] + o["dai"]]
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


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="lenh", required=True)
    for n in ("xem", "xoahet", "hoantac"):
        sub.add_parser(n)
    a = sub.add_parser("them")
    a.add_argument("ten"), a.add_argument("luc"), a.add_argument("dai", nargs="?"), a.add_argument("--ngay")
    a = sub.add_parser("doi")
    a.add_argument("ten_cu")
    for o in ("--luc", "--dai", "--ngay", "--ten"):
        a.add_argument(o)
    a = sub.add_parser("doicho")
    a.add_argument("mot"), a.add_argument("hai")
    sub.add_parser("bot").add_argument("ten")
    sub.add_parser("hoi").add_argument("cau")
    a = sub.add_parser("nhin")
    a.add_argument("cho"), a.add_argument("den", nargs="?"), a.add_argument("--ngay")
    # "--luc -10": argparse coi -10 là tên tuỳ chọn, nên nối bằng dấu bằng
    argv = re.sub(r"(--luc|--dai)\0(?=[+-]?\d)", r"\1=", "\0".join(sys.argv[1:])).split("\0")
    o = p.parse_args(argv)

    for k in ("luc", "dai"):  # "đến:9:00" cũng như "den:9:00"
        if getattr(o, k, None):
            setattr(o, k, re.sub(r"^(đến|den) ?: ?", "den:", o.__dict__[k], flags=re.I))

    cur = call() or {}
    # d là danh sách hoạt động, hoặc {"viec": danh sách, "hoi": câu hỏi} khi đang hỏi trên tivi
    d = json.loads(cur.get("d", "[]"))
    items, asked = (d["viec"], d.get("hoi", "")) if isinstance(d, dict) else (d, "")
    before = json.dumps(items, ensure_ascii=False)
    if o.lenh == "xem":
        print("Bây giờ", hm(NOW)), print(show(items))
        if asked:
            print("Đang hỏi trên tivi:", asked)
        return
    if o.lenh == "hoi":
        say(cur, items, "hoi", o.cau.strip())
        print("ĐANG HỎI TRÊN TIVI" if o.cau.strip() else "ĐÃ BỎ CÂU HỎI"), print(show(items))
        return
    if o.lenh == "nhin":
        to = o.cho
        if o.den:
            tu = day(o.ngay) * DAY + clock(o.cho)
            to = [tu, tu + ((clock(o.den) - tu) % DAY or DAY)]
        elif to not in ("gan", "xa", "cangay", "baygio"):
            e = find(items, to)
            to = [e["tu"], e["tu"] + e["dai"]]
        say(cur, items, "nhin", to)
        print("XONG"), print(show(items))
        return
    changed = []
    if o.lenh == "hoantac":
        if "truoc" not in cur:
            die("không có gì để hoàn tác")
        items = json.loads(cur["truoc"])
    elif o.lenh == "xoahet":
        items = []
    elif o.lenh == "bot":
        items.remove(find(items, o.ten))
    elif o.lenh == "doicho":
        x, y = find(items, o.mot), find(items, o.hai)
        x, y = sorted((x, y), key=lambda e: e["tu"])
        # việc sau lên đầu, việc trước kết thúc ở chỗ việc sau từng kết thúc: dài ngắn khác nhau cũng không đè lên nhau
        x["tu"], y["tu"] = y["tu"] + y["dai"] - x["dai"], x["tu"]
        changed = [x, y]
    elif o.lenh == "them":
        if o.luc.startswith("den:") and not o.dai:
            die("chưa có số phút, dùng hoi")
        if o.luc.startswith("sau:"):
            e = find(items, o.luc[4:])
            tu = e["tu"] + e["dai"]
        elif o.luc.startswith("den:"):
            tu = day(o.ngay) * DAY + clock(o.luc[4:]) - number(o.dai)
            if tu < day(o.ngay) * DAY:  # "đến 0:00": nửa đêm cuối ngày, không phải đầu ngày
                tu += DAY
        else:
            tu = day(o.ngay) * DAY + clock(o.luc)
        # den: ở ô thời lượng; giờ kết thúc nhỏ hơn giờ bắt đầu là sang ngày hôm sau
        if not o.dai:  # chưa biết dài bao lâu: giờ bắt đầu đã bận thì báo luôn, còn trống thì hỏi
            ten = o.ten[:1].upper() + o.ten[1:]
            busy = clash(items, {"tu": tu, "dai": 1})
            say(cur, items, *(("bao", busy) if busy else ("hoi", f"{ten} trong bao lâu?")))
            print(f"TỪ CHỐI, tivi đang báo: {busy}" if busy else f"CHƯA THÊM, còn thiếu số phút. Tivi đang hỏi: {ten} trong bao lâu?"), print(show(items))
            return
        dai = (clock(o.dai[4:]) - tu) % DAY if o.dai.startswith("den:") else number(o.dai)
        used = [e["mau"] for e in items if e["tu"] // DAY == tu // DAY]
        ids = {int(e["id"]) for e in items + json.loads(cur.get("truoc", "[]"))}
        items.append({"id": str(max(ids, default=0) + 1), "ten": o.ten[:1].upper() + o.ten[1:], "tu": tu, "dai": dai,
                      "mau": min(range(5), key=used.count)})
        changed = [items[-1]]
    else:
        e = find(items, o.ten_cu)
        if not (o.luc or o.dai or o.ngay or o.ten):
            die("chưa nói đổi gì: --luc, --dai, --ngay hoặc --ten")
        if o.ngay:
            e["tu"] = day(o.ngay) * DAY + e["tu"] % DAY
        if o.luc:
            e["tu"] = number(o.luc, e["tu"]) if o.luc[0] in "+-" else e["tu"] // DAY * DAY + clock(o.luc)
        if o.dai:
            e["dai"] = number(o.dai, e["dai"])
        if o.ten:
            e["ten"] = o.ten
        if o.luc or o.dai or o.ngay:
            changed = [e]
    if any(not 1 <= e["dai"] <= DAY for e in items):
        die("thời lượng phải từ 1 phút đến 24 tiếng")
    busy = next(filter(None, (clash(items, e) for e in changed)), "")
    if busy:
        items = json.loads(before)
        say(cur, items, "bao", busy)
        print("TỪ CHỐI, tivi đang báo:", busy), print(show(items))
        return
    if o.lenh != "hoantac":
        items = [e for e in items if e["tu"] > NOW - 7 * DAY]  # bỏ việc cũ hơn 7 ngày
    call("PUT", {"d": json.dumps(items, ensure_ascii=False), "truoc": before, "at": {".sv": "timestamp"}})
    print("XONG"), print(show(items))


main()
