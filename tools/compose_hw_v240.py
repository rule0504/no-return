#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.4.0 신규 무기 '주 손 1개' hw_<type> 파츠 합성 (이미지 크레딧 소진 대체 경로).
   기존 v2.3.2~4 hw 파츠에서 손(장갑·붕대·맨손) 부분만 잘라, 새 순수 무기(w_<type>)의 자루 위에 합성한다.
   · 모든 신규 파츠는 한 손(주 손)만 — 두 번째 손 없음.
   · gauntlet 은 주먹 권갑 자체가 손이므로 w_gauntlet 을 그대로 사용.
   · 결과: art_src/v232/hw_<type>.webp (긴 변 320px) + art_src/v240_raw/hw_meta.json (grip 좌표 메타)
"""
import os, sys, json
from PIL import Image
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_W = os.path.join(BASE, 'art_src', 'v231')
SRC_HW = os.path.join(BASE, 'art_src', 'v232')
RAW = os.path.join(BASE, 'art_src', 'v240_raw')

# donor: (hw donor file, crop box x0,y0,x1,y1 in donor px, palm point in crop px)
DONORS = {
 'work_glove':  ('hw_throwing_axes.webp', (30, 2, 142, 106), (48, 40)),     # 두꺼운 가죽 작업 장갑 + 손목 스텁
 'bandage':     ('hw_twin_daggers.webp',  (26, 6, 100, 80),   (34, 34)),    # 피 묻은 붕대 감긴 손
 'leather':     ('hw_mace.webp',          (48, 26, 128, 104), (32, 38)),    # 가죽 장갑 쥔 주먹
 'pale':        ('hw_grimoire.webp',      (18, 92, 66, 142),  (22, 27)),    # 창백한 맨손
}
# name: (donor, grip point on w_ image px, scale, rotation deg)
SPEC = {
 'chainsaw':      ('work_glove', (36, 58),  0.86,  0),
 'horn_cannon':   ('pale',       (52, 76),  0.95, -4),
 'kaleidoscope':  ('pale',       (60, 67),  0.90, -8),
 'leech_hive':    ('bandage',    (46, 74),  0.98,  4),
 'jester_scythe': ('leather',    (68, 78),  0.92,  6),
 'brazier_flail': ('leather',    (38, 82),  0.88, 10),
 'parry_katana':  ('leather',    (86, 52),  0.80,  4),
 'gatling':       ('work_glove', (86, 52),  0.86,  0),
}

def alpha_trim(im, pad=6):
    bb = im.getbbox()
    if not bb: return im, (0, 0)
    x0, y0, x1, y1 = bb
    x0 = max(0, x0 - pad); y0 = max(0, y0 - pad); x1 = min(im.width, x1 + pad); y1 = min(im.height, y1 + pad)
    return im.crop((x0, y0, x1, y1)), (x0, y0)

def compose(name):
    donor_name, grip, sc, rot = SPEC[name]
    donor_file, crop, palm = DONORS[donor_name]
    wimg = Image.open(os.path.join(SRC_W, 'w_%s.webp' % name)).convert('RGBA')
    d = Image.open(os.path.join(SRC_HW, donor_file)).convert('RGBA').crop(crop)
    if sc != 1.0:
        d = d.resize((max(1, int(round(d.width * sc))), max(1, int(round(d.height * sc)))), Image.LANCZOS)
    px, py = palm[0] * sc, palm[1] * sc
    T = 600
    tile = Image.new('RGBA', (T, T), (0, 0, 0, 0))
    tile.alpha_composite(d, (int(round(T / 2 - px)), int(round(T / 2 - py))))
    if rot:
        tile = tile.rotate(rot, resample=Image.BICUBIC, center=(T / 2, T / 2))
    # 작업 캔버스: 여백 300
    off = 300
    work = Image.new('RGBA', (wimg.width + off * 2, wimg.height + off * 2), (0, 0, 0, 0))
    work.alpha_composite(wimg, (off, off))
    work.alpha_composite(tile, (off + grip[0] - T // 2, off + grip[1] - T // 2))
    palm_work = (off + grip[0], off + grip[1])
    trimmed, (cx0, cy0) = alpha_trim(work, 6)
    f = min(1.0, 320.0 / float(max(trimmed.size)))
    if f < 1.0:
        trimmed = trimmed.convert('RGBa').resize((max(1, int(round(trimmed.width * f))), max(1, int(round(trimmed.height * f)))), Image.LANCZOS).convert('RGBA')
    final_palm = ((palm_work[0] - cx0) * f, (palm_work[1] - cy0) * f)
    # w_ 원본이 최종 파츠 캔버스에서 놓인 위치(off)와 배율(s=f) — QA 손 픽셀 정합용
    w_off = [(300 - cx0) * f, (300 - cy0) * f]
    trimmed.save(os.path.join(SRC_HW, 'hw_%s.webp' % name), 'WEBP', quality=92, method=6)
    return {'w': trimmed.width, 'h': trimmed.height, 'grip': [int(round(final_palm[0])), int(round(final_palm[1]))],
            's': round(f, 4), 'off': [int(round(w_off[0])), int(round(w_off[1]))]}

if __name__ == '__main__':
    meta = {}
    if os.path.exists(os.path.join(RAW, 'hw_meta.json')):
        try: meta = json.load(open(os.path.join(RAW, 'hw_meta.json')))
        except Exception: meta = {}
    for n in SPEC:
        m = compose(n); meta[n] = m
        print('%-14s %dx%d grip=%s s=%.3f' % (n, m['w'], m['h'], m['grip'], m['s']))
    # gauntlet: 권갑 자체가 주먹(손) — w_gauntlet 그대로 (grip = 주먹 중심)
    g = Image.open(os.path.join(SRC_W, 'w_gauntlet.webp')).convert('RGBA')
    g.save(os.path.join(SRC_HW, 'hw_gauntlet.webp'), 'WEBP', quality=92, method=6)
    meta['gauntlet'] = {'w': g.width, 'h': g.height, 'grip': [165.0, 96.0], 's': round(g.width / 320.0, 4)}
    print('%-14s %dx%d grip=%s (copy)' % ('gauntlet', g.width, g.height, meta['gauntlet']['grip']))
    json.dump(meta, open(os.path.join(RAW, 'hw_meta.json'), 'w'), indent=1)
