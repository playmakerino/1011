"""May chu HTTP trong mang nha de tivi xem phim (ho tro tua: Range).
py -I serve.py <thu muc> [cong=8765]
Mo tu may nay (localhost) thi la trang dieu khien: bam ten tap la tivi phat, qua ADB (tv.py cua 1011-tv)."""
import http.server, os, re, socketserver, sys, urllib.parse

ROOT = os.path.abspath(sys.argv[1])
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
TV = os.environ.get("TV_HOST", "192.168.1.2:5555")
TV_TOOLS = r"D:\1011\1011-tv\tools"
PLAYER = "com.tcl.browser/.portal.browse.activity.PlayWebVideoActivity"
KEYS = {"pause": "85", "back10": "21", "fwd10": "22", "stop": "4"}  # phat/dung, trai, phai, quay lai
TYPES = {".mp4": "video/mp4", ".srt": "application/x-subrip", ".vtt": "text/vtt"}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def local(self):
        return self.client_address[0] in ("127.0.0.1", "::1")

    def tv(self, cmds):
        os.environ["TV_HOST"] = TV
        if TV_TOOLS not in sys.path:
            sys.path.insert(0, TV_TOOLS)
        import tv
        dev = tv.connect(timeout=10)
        try:
            for c in cmds:
                dev.shell(c, read_timeout_s=20.0)
        finally:
            dev.close()

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if not self.local() or not u.path.startswith("/_tv/"):
            return self.send_error(403)
        act = u.path[5:]
        try:
            if act == "play":
                f = q["f"][0]
                url = f"http://{lan_ip()}:{PORT}/" + urllib.parse.quote(f)
                self.tv(["input keyevent 224",
                         f"am start -a android.intent.action.VIEW -t video/mp4 -d '{url}' {PLAYER}"])
                msg = "Tivi dang mo: " + os.path.splitext(os.path.basename(f))[0]
            elif act in KEYS:
                self.tv([f"input keyevent {KEYS[act]}"])
                msg = "Da gui lenh"
            else:
                return self.send_error(404)
            code = 200
        except Exception as e:
            code, msg = 502, f"Khong noi duoc voi dau thu {TV}: {e}"
        data = msg.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path) or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        ctype = TYPES.get(os.path.splitext(path)[1].lower(), self.guess_type(path))
        m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        f = open(path, "rb")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else size - 1
            else:
                start = size - int(m.group(2)); end = size - 1
            end = min(end, size - 1)
            if start >= size:
                self.send_error(416); f.close(); return None
            f.seek(start)
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.length = end - start + 1
        else:
            self.send_response(200)
            self.length = size
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(self.length))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        return f

    def list_directory(self, path):
        """Danh sach chu to de chon bang dieu khien tivi; chi hien thu muc va video."""
        import html, io
        names = sorted(os.listdir(path), key=str.lower)
        rel = urllib.parse.unquote(self.path.split("?")[0])
        items = []
        if rel.strip("/"):
            items.append(("../", "&larr; Quay lại"))
        for n in names:
            full = os.path.join(path, n)
            if os.path.isdir(full):
                items.append((urllib.parse.quote(n) + "/", "&#128193; " + html.escape(n)))
            elif n.lower().endswith(".mp4"):
                items.append((urllib.parse.quote(n), "&#9654; " + html.escape(os.path.splitext(n)[0])))
        if self.local():
            base = rel if rel.endswith("/") else rel + "/"
            out = []
            for h, t in items:
                if h.endswith("/"):
                    out.append(f'<a href="{h}">{t}</a>')
                else:
                    f = html.escape(base + urllib.parse.unquote(h), quote=True)
                    out.append(f'<a href="#" data-f="{f}" onclick="tv(\'play?f=\'+encodeURIComponent(this.dataset.f));return false">{t}</a>')
            links = CONTROLS + "\n".join(out)
        else:
            links = "\n".join(f'<a href="{h}">{t}</a>' for h, t in items)
        title = html.escape(rel.strip("/") or "Phim")
        body = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{title}</title>
<style>body{{background:#111;color:#eee;font-family:sans-serif;margin:40px 60px}}
h1{{font-size:44px;margin:0 0 24px}}a{{display:block;font-size:36px;color:#eee;text-decoration:none;
padding:18px 24px;margin:10px 0;border-radius:12px;background:#222}}a:focus,a:hover{{background:#2a6;outline:none}}</style>
</head><body><h1>{title}</h1>{links}<script>var a=document.querySelector('a');if(a)a.focus();</script></body></html>"""
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        return io.BytesIO(data)

    def copyfile(self, src, dst):
        left = getattr(self, "length", None)
        while left is None or left > 0:
            buf = src.read(min(1 << 20, left) if left is not None else 1 << 20)
            if not buf:
                break
            try:
                dst.write(buf)
            except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                break
            if left is not None:
                left -= len(buf)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), urllib.parse.unquote(fmt % args)))


CONTROLS = """<div id=c><button onclick="tv('pause')">&#9199; Dung / Tiep</button>
<button onclick="tv('back10')">&#9194; Lui</button><button onclick="tv('fwd10')">&#9193; Toi</button>
<button onclick="tv('stop')">&#9209; Tat</button></div><p id=st>Bam ten tap de phat tren tivi.</p>
<style>#c button{font-size:26px;padding:14px 22px;margin:0 10px 10px 0;border:0;border-radius:12px;background:#335;color:#eee;cursor:pointer}
#c button:hover{background:#2a6}#st{font-size:24px;color:#9c9;min-height:30px}</style>
<script>function tv(a){var st=document.getElementById('st');st.textContent='...';
fetch('/_tv/'+a,{method:'POST'}).then(function(r){return r.text().then(function(t){st.textContent=t;st.style.color=r.ok?'#9c9':'#f88'})})
.catch(function(e){st.textContent='Loi: '+e;st.style.color='#f88'})}</script>
"""


class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def lan_ip():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.1.1", 9))  # khong gui gi, chi de biet card mang nao ra mang nha
        return s.getsockname()[0]
    except OSError:
        return "?"
    finally:
        s.close()


print(f"Dang phat thu muc {ROOT}", flush=True)
print(f"Dieu khien tren may nay: http://localhost:{PORT}/  (tu mo trinh duyet)", flush=True)
print(f"Hoac tren tivi mo trinh duyet, vao:  http://{lan_ip()}:{PORT}/", flush=True)
print("(Dong cua so nay = tat)\n", flush=True)
srv = S(("0.0.0.0", PORT), H)
if os.environ.get("NO_BROWSER") != "1":
    import webbrowser
    webbrowser.open(f"http://localhost:{PORT}/")
srv.serve_forever()
