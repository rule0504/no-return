#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.6 임시 폴백 — 이미지 크레딧 소진으로 hw_ 파츠(손+무기 일체형)를 생성하지 못해,
   완성된 w_<type> 스프라이트의 자루 위에 해당 직업 히어로 아트의 장갑(오른손)을 합성해 hw_<type> 을 만든다.
   ※ 정식 AI hw_ 파츠(gen_v256_art.py)가 생성되면 이 파일은 쓰지 않는다(임시 발행용).
   사용법: python3 tools/synth_hw_v256.py [--preview]"""
import os, sys
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V231 = os.path.join(BASE, 'art_src', 'v231')
V232 = os.path.join(BASE, 'art_src', 'v232')
ART = os.path.join(BASE, 'art_src')

# type: (hero, hero_hand_box, hero_w, hero_h, canvas h, off_y, grip_in_canvas, fist size (w,h))
SPEC = {
    'spiral_lance':  dict(hero='blood_knight',    box=(306, 318, 356, 406), out_w=320, out_h=76,  off=(0, 8), grip=(112, 37), fist=(34, 60)),
    'double_halberd': dict(hero='horn_halberdier', box=(295, 338, 342, 410), out_w=320, out_h=100, off=(0, 7), grip=(110, 51), fist=(34, 60)),
}
PALM = (0.56, 0.60)   # resized fist 안 손바닥/쥠 중심 비율


def build(wt, preview=False):
    sp = SPEC[wt]
    K = 2  # 2x 슈퍼샘플
    W, H = sp['out_w'] * K, sp['out_h'] * K
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    wimg = Image.open(os.path.join(V231, 'w_%s.webp' % wt)).convert('RGBA')
    wimg = wimg.resize((wimg.width * K, wimg.height * K), Image.LANCZOS)
    canvas.paste(wimg, (sp['off'][0] * K, sp['off'][1] * K), wimg)
    hero = Image.open(os.path.join(ART, sp['hero'] + '.webp')).convert('RGBA')
    hc = hero.crop(sp['box'])
    if wt == 'double_halberd':   # 왼쪽 아래 모서리에 섞인 히어로 아트 이웃 파편 제거
        arr = np.array(hc); arr[56:, :14, 3] = 0; hc = Image.fromarray(arr, 'RGBA')
    arr2 = np.array(hc); al = arr2[..., 3]
    try:
        import cv2
        n, lab, stats, _ = cv2.connectedComponentsWithStats((al > 100).astype(np.uint8), 8)
        if n > 2:
            big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            keep = (lab == big); al2 = np.where(keep, al, 0).astype(np.uint8); arr2[..., 3] = al2; hc = Image.fromarray(arr2, 'RGBA')
    except Exception as e:
        print('cc skip', e)
    a = np.asarray(hc)[..., 3]
    ys, xs = np.nonzero(a > 100)
    hc = hc.crop((max(0, xs.min()), max(0, ys.min()), min(hc.width, xs.max() + 1), min(hc.height, ys.max() + 1)))
    fw, fh = sp['fist'][0] * K, sp['fist'][1] * K
    fist = hc.resize((fw, fh), Image.LANCZOS)
    px, py = int(round(sp['grip'][0] * K - fw * PALM[0])), int(round(sp['grip'][1] * K - fh * PALM[1]))
    canvas.alpha_composite(fist, (max(0, px), max(0, py))) if (px >= 0 and py >= 0) else canvas.paste(fist, (px, py), fist)
    out = canvas.resize((sp['out_w'], sp['out_h']), Image.LANCZOS)
    if preview:
        bg = Image.new('RGB', (out.width * 2, out.height * 2), (60, 62, 70))
        big = out.resize((out.width * 2, out.height * 2), Image.LANCZOS); bg.paste(big, (0, 0), big)
        p = os.path.join('/workspace/work/murim-shots/v256', 'hw_%s_preview.png' % wt); bg.save(p); print('preview', p)
        return
    dst = os.path.join(V232, 'hw_%s.webp' % wt)
    out.save(dst, quality=84, method=4)
    print('synth', dst, out.size)


if __name__ == '__main__':
    for wt in SPEC:
        build(wt, preview=('--preview' in sys.argv))
