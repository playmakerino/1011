"""Ve giay.jpg: mat giay cua bang giay mau (xam, 128 = phang): hat rat min, lam tam vai dom sang. Trang web phu len mau bang.
Chi chay lai khi muon doi chat giay."""
import os
import numpy as np
from PIL import Image
N = 512
r = np.random.default_rng(1011)
fy, fx = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing="ij")
f = np.hypot(fx, fy)


def nhieu(loc):   # nhieu lap lai duoc (loc trong mien tan so)
    x = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * loc).real
    return x / x.std()


hat = nhieu(np.exp(-(f / 150) ** 2) * (f > 20))
may = nhieu(np.exp(-(f / 16) ** 2))
dom = np.clip(nhieu(np.exp(-(f / 120) ** 2)) - 2.3, 0, None)
anh = 128 + hat * 3.2 + may * 1.2 + dom * 14
Image.fromarray(np.clip(anh, 0, 255).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "giay.jpg"), quality=88)
