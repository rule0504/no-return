#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.1 신규 9무기 hw_ 파츠 손목 정리 — AI 가 그린 긴 아래팔·소매 커프스를 v2.3.3 규칙으로 잘라내고 단면에 먹선을 그린다.
   (trim_hw_v233 의 _erase_mask / _drop_specks / 먹선 마감을 그대로 사용, 대상만 v2.5.1 신규 무기 중 커프스가 긴 2종)
   · kaleidoscope : 창백한 손 + 아래로 길게 흘러내린 소매(아래 151px)
   · horn_cannon  : 창백한 손 + 왼쪽 아래로 길게 흘러내린 찢긴 소매(아래 201px)
   백업: art_src/v240_raw/hw_pre_trim_v251/"""
import os, sys, shutil
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trim_hw_v233 import _erase_mask, _drop_specks, INK

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v232')
BAK = os.path.join(BASE, 'art_src', 'v240_raw', 'hw_pre_trim_v251')
os.makedirs(BAK, exist_ok=True)

# name: cuts [(refx, refy, dx, dy, L, W, B)] — trim_hw_v233.TRIM_WRIST 와 동일 규칙
CUTS = {
    'kaleidoscope': [(92, 68, 0.10, 0.995, 28, 52, 6)],
    'horn_cannon':  [(98, 130, -0.55, 0.835, 32, 72, 8)],
}

def trim(t):
    src = os.path.join(BAK, 'hw_%s.webp' % t)
    dst = os.path.join(ART, 'hw_%s.webp' % t)
    if not os.path.exists(src):
        shutil.copy2(dst, src)
    im = Image.open(src).convert('RGBA')
    arr = np.array(im, dtype=np.float32)
    h, w = arr.shape[:2]
    a = arr[..., 3] > 40
    erase = _erase_mask(h, w, CUTS[t]) & a
    arr[..., 3] = np.where(erase, 0.0, arr[..., 3])
    speck = _drop_specks(arr[..., 3] > 40, max_area=250) & ~erase
    arr[..., 3] = np.where(speck, 0.0, arr[..., 3])
    erase = erase | speck
    core = np.zeros((h, w), dtype=bool)
    for r in (1, 2):
        for ddy in range(-r, r + 1):
            for ddx in range(-r, r + 1):
                if ddx * ddx + ddy * ddy > r * r: continue
                ys = slice(max(0, ddy), h + min(0, ddy)); xs = slice(max(0, ddx), w + min(0, ddx))
                yd = slice(max(0, -ddy), h + min(0, -ddy)); xd = slice(max(0, -ddx), w + min(0, -ddx))
                core[yd, xd] |= erase[ys, xs]
    core &= ~erase & (arr[..., 3] > 40)
    ring1 = np.zeros((h, w), dtype=bool)
    for ddy in (-1, 0, 1):
        for ddx in (-1, 0, 1):
            if ddx == 0 and ddy == 0: continue
            ys = slice(max(0, ddy), h + min(0, ddy)); xs = slice(max(0, ddx), w + min(0, ddx))
            yd = slice(max(0, -ddy), h + min(0, -ddy)); xd = slice(max(0, -ddx), w + min(0, -ddx))
            ring1[yd, xd] |= erase[ys, xs]
    ring1 &= ~erase & (arr[..., 3] > 40)
    ring2 = core & ~ring1
    for mask, k in ((ring2, 0.62), (ring1, 0.95)):
        arr[mask, 0] = arr[mask, 0] * (1 - k) + INK[0] * k
        arr[mask, 1] = arr[mask, 1] * (1 - k) + INK[1] * k
        arr[mask, 2] = arr[mask, 2] * (1 - k) + INK[2] * k
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    out.save(dst, 'WEBP', quality=92, method=6)
    a0 = (np.array(im)[..., 3] > 110).sum(); a1 = (np.array(out)[..., 3] > 110).sum()
    print('%-13s %dx%d opaque %d -> %d (-%.0f%%)' % (t, w, h, a0, a1, 100.0 * (a0 - a1) / max(1, a0)))

if __name__ == '__main__':
    for t in (sys.argv[1:] or list(CUTS)): trim(t)
