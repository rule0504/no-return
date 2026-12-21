#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.4.0 신규 5직업 24프레임(걷기 12 + 공격 12) 시트 합성 (이미지 크레딧 소진 대체 경로).
   생성해 둔 로비 초상화(art_src/<cls>.webp, 빈손 idle)를 2D 퍼펙트 퍼펫(다리 좌우 분리 스트라이드 + 바운스 + 리그 스쿼시/스트레치 + 공격 런지)으로
   걷기 12 · 공격 12 프레임을 만들어 기존 v2.3.0과 동일한 6×4 레이아웃(sheet24_<cls>.webp + .json)으로 저장한다.
   · 셀: fw=150, fh=172, STAND_H=146, px96=96/152 (기존과 동일 좌표계)
"""
import os, sys, json, math
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, 'art_src')
ART = os.path.join(BASE, 'art_src', 'v24')
CLASSES = ['tormentor', 'violinist', 'mirror_witch', 'leech_host', 'jester']
FW, FH = 150, 172
FEET_Y = FH - 2
STAND_H = 146
PAD_TOP = 4
PAD_X = 8
PX96 = 96.0 / 152.0

def load_hero(cls):
    im = Image.open(os.path.join(SRC, cls + '.webp')).convert('RGBA')
    bb = im.getbbox(); im = im.crop(bb)
    h = STAND_H
    w = max(1, int(round(im.width * h / float(im.height))))
    im = im.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')
    # 발 중심(하단 12% 알파 무게중심)
    a = np.asarray(im)[..., 3].astype(np.float32)
    yb = int(h * 0.88); band = a[yb:]
    wx = band.sum(axis=0); sw = wx.sum()
    ax = float((wx * np.arange(w)).sum() / sw) if sw > 0 else w / 2.0
    return im, ax

def make_puppet(hero, ax, strideL, strideR, liftL, liftR, bob, sy=1.0, sx=1.0, lungeX=0.0, lean=0.0):
    """셀 크기 캔버스(FW×FH)에 퍼펫 1프레임을 그려 반환. 발 바닥은 FEET_Y 기준."""
    w, h = hero.size
    P = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
    cx = FW // 2
    x0 = int(round(cx - ax))
    # 다리 분리 지점
    cut = int(round(h * 0.68)); seam = int(round(h * 0.70))
    legs = hero.crop((0, cut, w, h))
    upper = hero.crop((0, 0, w, seam))
    # 좌/우 다리 분할 (발 중심 기준)
    split = int(round(ax))
    legL = legs.crop((0, 0, split, legs.height))
    legR = legs.crop((split, 0, w, legs.height))
    # 다리 먼저 그리기 (스트라이드 + 들어올림)
    P.alpha_composite(legL, (int(round(x0 + strideL)), int(round(FEET_Y - legs.height - liftL))))
    P.alpha_composite(legR, (int(round(x0 + split + strideR)), int(round(FEET_Y - legs.height - liftR))))
    # 상체 덮어 봉합선 가리기
    P.alpha_composite(upper, (x0, int(round(FEET_Y - h + bob))))
    # 스쿼시/스트레치 (발 기준)
    if abs(sy - 1.0) > 1e-4 or abs(sx - 1.0) > 1e-4:
        nw, nh = max(1, int(round(FW * sx))), max(1, int(round(FH * sy)))
        Q = P.resize((nw, nh), Image.LANCZOS)
        base_pts = P
        P = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
        # 발 위치 유지: 원본 FEET_Y 좌표가 sy 배로 늘어난 위치에 맞춰 붙임
        P.alpha_composite(Q, (int(round((FW - nw) / 2)), int(round(FEET_Y - FEET_Y * sy))))
    # 리그 회전 (발 기준, 양수 lean = 오른쪽(앞)으로 기움 → PIL 음수 회전)
    if abs(lean) > 1e-3:
        P = P.rotate(-lean, resample=Image.BICUBIC, center=(cx, FEET_Y - 2))
    if abs(lungeX) > 1e-3:
        R = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
        R.alpha_composite(P, (int(round(lungeX)), 0))
        P = R
    return P

def walk_params(i):
    t = i / 12.0 * 2 * math.pi
    s = math.sin(t)
    bob = -abs(s) * 3.4
    lean = 4.0 + 3.0 * s
    lunge = 1.8 * s
    strideL = 6.2 * s
    strideR = -6.2 * s
    liftL = max(0.0, s) * 4.5
    liftR = max(0.0, -s) * 4.5
    sy = 1.0 + 0.03 * math.cos(2 * t)
    sx = 1.0 - 0.018 * math.cos(2 * t)
    return dict(strideL=strideL, strideR=strideR, liftL=liftL, liftR=liftR, bob=bob, sy=sy, sx=sx, lungeX=lunge, lean=lean)

ATK_LEAN  = [ -5, -8, -10, 2, 12, 15, 14, 11, 7, 4, 1, 0 ]
ATK_LUNGE = [ -2, -4, -5,  2,  8, 11, 10,  9, 6, 3, 1, 0 ]
ATK_BOB   = [  1,  2,  2, -1, -3, -4, -3, -2, -1, 0, 0, 0 ]
ATK_SY    = [ 0.99, 0.98, 0.97, 1.0, 1.025, 1.04, 1.035, 1.02, 1.01, 1.0, 1.0, 1.0 ]

def atk_params(i):
    p = i / 11.0 * (len(ATK_LEAN) - 1)
    i0 = int(p); i1 = min(len(ATK_LEAN) - 1, i0 + 1); f = p - i0
    lerp = lambda arr: arr[i0] + (arr[i1] - arr[i0]) * f
    strike = 1.0 if 2 <= i <= 9 else 0.0
    # 프론트 레그(오른쪽) 앞으로, 백 레그 뒤로
    strideR = 6.5 * strike; strideL = -5.0 * strike
    liftR = 2.5 if i in (3, 4, 5) else 0.0
    sy = lerp(ATK_SY); sx = 1.0 - (sy - 1.0) * 0.8
    return dict(strideL=strideL, strideR=strideR, liftL=0.0, liftR=liftR, bob=lerp(ATK_BOB),
                sy=sy, sx=sx, lungeX=lerp(ATK_LUNGE), lean=lerp(ATK_LEAN))

def build_class(cls, preview=False):
    hero, ax = load_hero(cls)
    sheet = Image.new('RGBA', (FW * 6, FH * 4), (0, 0, 0, 0))
    meta = []
    items = [('walk', i, walk_params(i)) for i in range(12)] + [('atk', i, atk_params(i)) for i in range(12)]
    for n, (kind, idx, prm) in enumerate(items):
        fr = make_puppet(hero, ax, **prm)
        row = (0 if kind == 'walk' else 2) + idx // 6
        col = idx % 6
        sheet.alpha_composite(fr, (col * FW, row * FH))
        meta.append({'kind': kind, 'idx': idx, 'row': row, 'col': col, 'x': 0, 'y': 0, 'w': FW, 'h': FH,
                     'ax': FW / 2.0, 'feetY': FEET_Y, 'lift': 0.0})
    dst = os.path.join(ART, 'sheet24_%s.webp' % cls)
    sheet.save(dst, 'WEBP', quality=90, method=6)
    js = {'fw': FW, 'fh': FH, 'cols': 6, 'rows': 4, 'renderH': round(FH * PX96, 2), 'px96': round(PX96, 6),
          'scale': 1.0, 'puppet': True, 'frames': meta}
    json.dump(js, open(os.path.join(ART, 'sheet24_%s.json' % cls), 'w'))
    print('%-13s sheet24 %dx%d cell=%dx%d ->%dKB' % (cls, sheet.width, sheet.height, FW, FH, os.path.getsize(dst) // 1024))
    if preview:
        bg = Image.new('RGBA', sheet.size, (36, 32, 30, 255)); bg.alpha_composite(sheet)
        bg.convert('RGB').save(os.path.join(BASE, 'shots', '_inspect_sheet24_%s.png' % cls))

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    for c in (args or CLASSES):
        build_class(c, preview=('--preview' in sys.argv))
