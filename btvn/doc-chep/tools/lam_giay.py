"""Ve giay.jpg: mat giay cua bang giay (xam, 128 = phang): hat min, cho day cho mong, soi giay manh. Trang web phu len mau bang.
Chi chay lai khi muon doi chat giay."""
import os
import numpy as np
from PIL import Image, ImageDraw
N, K = 768, 2   # ve soi o co gap doi roi thu nho cho min
r = np.random.default_rng(1011)
fy, fx = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing="ij")
f = np.hypot(fx, fy)


def nhieu(loc):   # nhieu lap lai duoc (loc trong mien tan so)
    x = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * loc).real
    return x / x.std()


def soi(so, dam):   # soi giay cong nhe, moi huong, noi lien qua mep o
    im = Image.new("L", (N * K, N * K), 0)
    d = ImageDraw.Draw(im)
    for _ in range(so):
        x, y, a, c = *r.uniform(0, N, 2), r.uniform(0, 2 * np.pi), r.normal(0, .035)
        p = []
        for _ in range(int(r.uniform(8, 34))):
            p.append((x, y)); x += 2.5 * np.cos(a); y += 2.5 * np.sin(a); a += c + r.normal(0, .05)
        m = int(r.uniform(.35, 1) * dam)
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                d.line([((u + ox) * K, (v + oy) * K) for u, v in p], fill=m, width=int(r.integers(1, 4)))
    return np.asarray(im.resize((N, N), Image.LANCZOS)).astype(float)


hat = nhieu(np.exp(-(f / 230) ** 2) * (f > 25))
may = nhieu(np.exp(-(f / 14) ** 2))
dom = nhieu(np.exp(-(f / 55) ** 2))
anh = 128 + hat * 5 + may * 3.5 + dom * 3 + soi(380, 40) - soi(140, 13)
Image.fromarray(np.clip(anh, 0, 255).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "giay.jpg"), quality=84)
