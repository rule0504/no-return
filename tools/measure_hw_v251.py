#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.1 신규 9무기 hw_ 일체형 파츠 정합 실측 — w_<type> 가 파츠 안에서 놓인 배율 s·오프셋 off 를 찾고 grip = off + grip_w*s 로 파지 피벗을 계산.
   결과: art_src/v240_raw/hw_meta_v251.json  { type: {w,h,grip,s,off,fx} }
   fx = 색 일치율(검증용)."""
import os, sys, json
import numpy as np
import cv2
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V231 = os.path.join(BASE, 'art_src', 'v231')
V232 = os.path.join(BASE, 'art_src', 'v232')
RAW = os.path.normpath(os.path.join(BASE, '..', 'murim-shots', 'v251'))
OUT = os.path.join(BASE, 'art_src', 'v240_raw', 'hw_meta_v251.json')
HW9 = ['chainsaw', 'horn_cannon', 'kaleidoscope', 'leech_hive', 'jester_scythe', 'gauntlet', 'brazier_flail', 'parry_katana', 'gatling']

def parse_weapon_sprite():
    s = open(os.path.join(BASE, 'src', 'data.js'), encoding='utf-8').read()
    blk = s.split('const WEAPON_SPRITE = {')[1].split('};')[0]
    import re
    out = {}
    for m in re.finditer(r"(\w+):\s*\{ key: 'w_\w+',\s*w:\s*(\d+),\s*h:\s*(\d+),\s*grip:\s*\[\s*(\d+),\s*(\d+)\][^}]*len:\s*(\d+)", blk):
        out[m.group(1)] = {'w': int(m.group(2)), 'h': int(m.group(3)), 'grip': [int(m.group(4)), int(m.group(5))], 'len': int(m.group(6))}
    return out

def geom_scale(wt, w):
    """gen_v251_sheets.hw_base + gen_atk12_v251.key_hw 경로로 계산한 기하학적 배율."""
    raw = Image.open(os.path.join(RAW, 'hw_%s_raw.png' % wt)).convert('RGB')
    a = np.asarray(raw).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(r, b); gr = g - mx
    bg = (gr > 40) & (g > 90)
    ys, xs = np.nonzero(~bg)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    x0 = max(0, x0 - 6); y0 = max(0, y0 - 6); x1 = min(raw.width, x1 + 6); y1 = min(raw.height, y1 + 6)
    cw, ch = x1 - x0, y1 - y0
    f = min(1.0, 320.0 / float(max(cw, ch)))
    sc = 740.0 / float(max(w['w'], w['h']))
    return sc * f

def measure(wt, w):
    wim = Image.open(os.path.join(V231, 'w_%s.webp' % wt)).convert('RGBA')
    him = Image.open(os.path.join(V232, 'hw_%s.webp' % wt)).convert('RGBA')
    ha = np.asarray(him).astype(np.float32)
    hH, hW = ha.shape[:2]
    hgray = ha[..., :3].mean(axis=2); halpha = ha[..., 3]
    s0 = geom_scale(wt, w)
    best = None
    for s in np.arange(s0 * 0.90, s0 * 1.10, 0.004):
        w2 = max(1, int(round(wim.width * s))); h2 = max(1, int(round(wim.height * s)))
        if w2 >= hW + 40 or h2 >= hH + 40: continue
        wr = np.asarray(wim.resize((w2, h2), Image.LANCZOS)).astype(np.float32)
        wa = wr[..., 3] > 128; wg = wr[..., :3].mean(axis=2)
        if wa.sum() < 100: continue
        # template match on alpha silhouette: w mask inside hw alpha
        tmpl = np.where(wa, 1.0, 0.0).astype(np.float32)
        img = np.where(halpha > 128, 1.0, 0.0).astype(np.float32)
        if tmpl.shape[0] > img.shape[0] or tmpl.shape[1] > img.shape[1]: continue
        res = cv2.matchTemplate(img, tmpl, cv2.TM_CCORR)
        # 후보 상위 위치 몇 개에서 색 일치율 평가
        ys, xs = np.nonzero(res >= res.max() * 0.90)
        cands = list(zip(xs[:60], ys[:60]))
        cands.sort(key=lambda p: -res[p[1], p[0]])
        for (tx, ty) in cands[:6]:
            sub = hgray[ty:ty + h2, tx:tx + w2]; sa = halpha[ty:ty + h2, tx:tx + w2]
            both = wa & (sa > 128)
            if both.sum() < 80: continue
            d = np.abs(sub[both] - wg[both])
            frac = float((d < 42).mean())
            score = frac - abs(s - s0) * 2.0
            if best is None or score > best[0]:
                best = (score, float(s), int(tx), int(ty), frac)
    if best is None: return None
    score, s, tx, ty, frac = best
    grip = [round(tx + w['grip'][0] * s, 1), round(ty + w['grip'][1] * s, 1)]
    return {'w': hW, 'h': hH, 'grip': [int(round(grip[0])), int(round(grip[1]))], 's': round(s, 4), 'off': [tx, ty], 'fx': round(frac, 3), 's_geom': round(s0, 4)}

if __name__ == '__main__':
    ws = parse_weapon_sprite()
    meta = {}
    for wt in HW9:
        m = measure(wt, ws[wt])
        meta[wt] = m
        print('%-14s' % wt, m, 'grip_w', ws[wt]['grip'], flush=True)
    json.dump(meta, open(OUT, 'w'), indent=1)
    print('wrote', OUT)
