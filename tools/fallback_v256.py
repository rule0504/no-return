#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.6 임시 폴백 — 이미지 생성 크레딧 소진 시, 히어로 아트(art_src/<cls>.webp)를
   절차적 모션(걷기 12프레임 · 공격 12프레임)으로 변환해 sheet24_<cls>.webp 를 만든다.
   ※ 정식 AI 시트(gen_v256_art.py)가 생성되면 이 파일은 쓰지 않는다(임시 발행용).
   사용법: python3 tools/fallback_v256.py [cls ...]"""
import os, sys, json, math
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src')
V24 = os.path.join(ART, 'v24')
FW, FH = 132, 152
PX96 = 96.0 / FH
CHAR_H = 128.0     # 96 스페이스 기준 캐릭터 키(px) — 기존 시트와 비슷한 비율
FEET_Y = FH - 3    # 발 기준선(px)
CLASSES = ['monster_butcher', 'blood_brawler', 'mask_duelist']
# 96 스페이스 대기 손 좌표(오른손) — 히어로 아트 실측 근사
IDLE = {'monster_butcher': (14, 32), 'blood_brawler': (16, 34), 'mask_duelist': (14, 32)}


def hero_scaled(cls):
    im = Image.open(os.path.join(ART, cls + '.webp')).convert('RGBA')
    a = np.asarray(im)[..., 3]
    ys, xs = np.nonzero(a > 24)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    crop = im.crop((x0, y0, x1, y1))
    s = CHAR_H / crop.height
    w = max(1, int(round(crop.width * s)))
    return crop.resize((w, int(round(crop.height * s))), Image.LANCZOS)


def draw_cell(spr, dx=0.0, dy=0.0, rot=0.0, sy=1.0, sx=1.0):
    """spr 를 셀(FW×FH)에 — 발 중앙을 기준으로 이동/회전/스케일."""
    W, H = spr.size
    if abs(sy - 1.0) > 1e-4 or abs(sx - 1.0) > 1e-4:
        spr = spr.resize((max(1, int(round(W * sx))), max(1, int(round(H * sy)))), Image.LANCZOS)
        W, H = spr.size
    # 패딩 캔버스에 붙이고 회전 후 셀로 크롭
    pad = 48
    big = Image.new('RGBA', (W + pad * 2, H + pad * 2), (0, 0, 0, 0))
    big.paste(spr, (pad, pad), spr)
    if abs(rot) > 1e-4:
        big = big.rotate(rot, resample=Image.BICUBIC, center=(big.width / 2.0, pad + H), expand=False)
    cell = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
    # 발 기준: big 의 (W/2, pad+H) → 셀 (FW/2 + dx, FEET_Y + dy)
    ox = int(round(FW / 2.0 + dx - big.width / 2.0))
    oy = int(round(FEET_Y + dy - (pad + H)))
    cell.alpha_composite(big, (ox, oy)) if (ox >= 0 and oy >= 0 and ox + big.width <= FW and oy + big.height <= FH) else cell.paste(big, (ox, oy), big)
    return cell


def build(cls):
    spr = hero_scaled(cls)
    frames = []
    cells = {}
    for kind, n in (('walk', 12), ('atk', 12)):
        for k in range(n):
            if kind == 'walk':
                ph = 2 * math.pi * k / 12.0
                dy = -abs(math.sin(ph)) * 2.4
                rot = math.sin(ph) * 2.0          # 도(°)
                dx = math.sin(ph) * 1.4
                sy = 1.0 + 0.015 * math.cos(2 * ph)
            else:
                t = k / 11.0
                if t < 0.30:      # 뒤로 젖힘
                    u = t / 0.30; rot = -5.5 * u; dx = -4.0 * u; dy = 0.0; sy = 1.0
                elif t < 0.55:    # 내려침
                    u = (t - 0.30) / 0.25; rot = -5.5 + 14.0 * u; dx = -4.0 + 15.0 * u; dy = 1.0 * u; sy = 1.0 + 0.03 * u
                elif t < 0.75:    # 여운
                    u = (t - 0.55) / 0.20; rot = 8.5 - 5.5 * u; dx = 11.0 - 4.0 * u; dy = 1.0; sy = 1.03 - 0.02 * u
                else:             # 복귀
                    u = (t - 0.75) / 0.25; rot = 3.0 - 3.0 * u; dx = 7.0 - 7.0 * u; dy = 1.0 - 1.0 * u; sy = 1.01 - 0.01 * u
            cell = draw_cell(spr, dx=dx, dy=dy, rot=rot, sy=sy)
            row = (0 if kind == 'walk' else 2) + k // 6
            col = k % 6
            cells[(row, col)] = cell
            a = np.asarray(cell)[..., 3]
            ys, xs = np.nonzero(a > 110)
            if len(xs):
                bx0, bx1, by0, by1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
            else:
                bx0, bx1, by0, by1 = 0, FW, 0, FH
            frames.append({'kind': kind, 'idx': k, 'row': row, 'col': col, 'x': bx0, 'y': by0, 'w': bx1 - bx0, 'h': by1 - by0,
                           'ax': round(FW / 2.0 - 4.0, 2), 'feetY': FEET_Y, 'lift': 0.0})
    sheet = Image.new('RGBA', (FW * 6, FH * 4), (0, 0, 0, 0))
    for (row, col), cell in cells.items():
        sheet.paste(cell, (col * FW, row * FH))
    out = os.path.join(V24, 'sheet24_%s.webp' % cls)
    sheet.save(out, quality=76, method=4)
    js = {'fw': FW, 'fh': FH, 'cols': 6, 'rows': 4, 'renderH': 96.0, 'px96': PX96, 'scale': 1.0, 'maxw': 300, 'maxa': 300, 'wmed': 270.0, 'amed': 270.0, 'frames': frames, 'fallback': True}
    json.dump(js, open(os.path.join(V24, 'sheet24_%s.json' % cls), 'w'), separators=(',', ':'))
    print('fallback sheet24', cls, out, sheet.size)


if __name__ == '__main__':
    for c in (sys.argv[1:] or CLASSES):
        build(c)
