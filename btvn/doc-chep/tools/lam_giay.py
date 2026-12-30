"""Ve giay.jpg: tho giay nhan cua bang giay (xam, 128 = phang), trang web phu len mau bang. Chi chay lai khi muon doi chat giay."""
import os
import numpy as np
from PIL import Image
N = 768
r = np.random.default_rng(1011)
fy, fx = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing="ij")


def nhieu(loc):   # nhieu lap lai duoc (loc trong mien tan so)
    x = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * loc).real
    return x / x.std()


nep = nhieu(np.exp(-((np.abs(fx) - 95) / 45) ** 2 - (fy / 16) ** 2))      # nep nhan doc, sat nhau
gon = nhieu(np.exp(-(fx / 9) ** 2 - (fy / 5) ** 2))                       # cho phong, cho xep
soi = nhieu(np.exp(-(fx / 30) ** 2 - ((np.abs(fy) - 150) / 90) ** 2))     # soi giay ngang
hat = nhieu(np.exp(-(np.hypot(fx, fy) / 260) ** 2))
nhan = np.abs(nhieu(np.exp(-(np.hypot(fx, fy) / 7) ** 2)))                # vai vet gap manh
vet = np.exp(-(nhan / .035) ** 2)
cao = nep * 1.0 + soi * .35 + hat * .45
anh = 128 + cao * 9 + gon * 6 + (np.roll(vet, 1, 1) - np.roll(vet, -2, 1)) * 26
Image.fromarray(np.clip(anh, 0, 255).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "giay.jpg"), quality=82)
