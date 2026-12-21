#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.3.0 무기 쥔 손 좌표(HAND_ANCHOR) 24프레임 자동 실측 — 패킹된 시트(sheet24_*.webp / atk12_exec_*.webp)에서 프레임별로 잰다.

규칙: 인게임 96 스케일(셀 높이 152 기준) 좌표계 — x 는 몸 중앙(발 중심) 기준 앞쪽(+), y 는 발바닥 기준 위쪽(+).
각 프레임 실루엣에서 '팔 높이 밴드(y 7..80)' 안의 가장 앞쪽(+) 돌출부(쥐고 있는 주먹/뻗은 손)를 찾고
주먹 반지름만큼 안쪽(뒤쪽)으로 당겨 손 중심을 잡는다. 렌즈처럼 앞쪽이 아닌 부위는 자연히 배제된다.
"""
import os, sys, json
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v24')
ORDER = ['exec', 'powder', 'flag', 'plague', 'abyss', 'grave', 'wraith', 'inq', 'iron', 'fortune', 'hound', 'bank', 'tormentor', 'violinist', 'mirror_witch', 'leech_host', 'jester']
EXEC_FAM = ['twin', 'thrust', 'gun', 'cast']

INSET = 3.6      # 주먹 끝 → 손 중심
Y_LO, Y_HI = 10.5, 84.0

# 프레임별 수동 보정(오버레이 검수) — 팔을 머리 위로 들거나 바닥을 찍는 등 자동 검출이 손이 아닌 곳을 집은 프레임
OVERRIDES = {
    'exec':   {'a': {2: [-6, 50], 3: [9, 71], 7: [16, 29]}},
    'powder': {'a': {3: [23, 56], 5: [23, 56], 8: [22, 56], 10: [23, 56]}},
    'abyss':  {'w': {6: [23, 34]}, 'a': {2: [20, 41], 3: [30, 42], 7: [32, 46], 8: [33, 46], 10: [24, 33]}},
    'wraith': {'a': {1: [22, 51], 2: [22, 66], 3: [23, 52], 4: [22, 66], 5: [23, 52], 6: [22, 66], 9: [14, 46], 10: [22, 66]}},
    'inq':    {'a': {1: [12, 25], 6: [10, 32], 8: [4, 62]}},
    'iron':   {'a': {1: [18, 22], 3: [0, 73], 4: [0, 73], 5: [8, 14], 6: [8, 10], 7: [12, 14]}},
    'fortune':{'a': {1: [12, 40], 2: [13, 43], 3: [12, 42], 6: [17, 34]}},
    'bank':   {'w': {5: [14, 24], 10: [14, 24]}, 'a': {2: [17, 50], 3: [12, 55], 4: [7, 55], 5: [12, 12], 6: [6, 8], 7: [8, 7]}},
}
FAM_OVERRIDES = {
    'twin': {}, 'thrust': {},
    'gun': {2: [17, 56], 4: [17, 56], 9: [12, 48]},
    'cast': {3: [14, 64]},
}
LAM = 0.42       # 손 높이 prior 가중 (돌출보다 손 높이 우선)
# v2.2.1 idle 손 높이 prior (HAND_ANCHOR idle y)
IDLE_Y = {'exec': 33, 'powder': 31, 'flag': 29, 'plague': 30, 'abyss': 32, 'grave': 33, 'wraith': 38, 'inq': 33, 'iron': 35, 'fortune': 30, 'hound': 29, 'bank': 24,
          'tormentor': 33, 'violinist': 30, 'mirror_witch': 32, 'leech_host': 30, 'jester': 32}
IDLE_X = {'exec': 14, 'powder': 25, 'flag': 14, 'plague': 15, 'abyss': 21, 'grave': 17, 'wraith': 20, 'inq': 17, 'iron': 22, 'fortune': 18, 'hound': 20, 'bank': 14,
          'tormentor': 19, 'violinist': 14, 'mirror_witch': 16, 'leech_host': 20, 'jester': 17}


def anchor_for_frame(sheet, f, fw, fh, px96, prior=(32.0, 16.0)):
    x0 = f['col'] * fw + f['x']; y0 = f['row'] * fh + f['y']
    crop = sheet[y0:y0 + f['h'], x0:x0 + f['w']]
    a = crop[..., 3]
    h, w = a.shape
    best = None
    for py in range(h):
        y96 = ((fh - 2 - (f['y'] + py)) * px96)
        if y96 < Y_LO or y96 > Y_HI: continue
        xs = np.nonzero(a[py] > 110)[0]
        if len(xs) == 0: continue
        px = xs.max()
        x96 = ((f['x'] + px) - fw / 2.0) * px96
        dy = y96 - prior[0]
        pen = LAM * max(0.0, dy - 5.0) if dy > 0 else 1.15 * max(0.0, -dy - 6.0)
        sc = x96 - pen
        if best is None or sc > best[2]:
            best = (x96, y96, sc)
    if best is None: return [float(prior[1]), float(prior[0])]
    x96, y96, _ = best
    # 돌출부 픽셀 몇 개의 y 평균으로 손 높이 보정(가장 앞쪽 x에서 ±0.6px 이내 픽셀들)
    ys = []
    for py in range(h):
        yv = ((fh - 2 - (f['y'] + py)) * px96)
        if yv < Y_LO or yv > Y_HI: continue
        xs = np.nonzero(a[py] > 110)[0]
        if len(xs) == 0: continue
        xe = ((f['x'] + xs.max()) - fw / 2.0) * px96
        if xe >= x96 - 1.0 and abs(yv - y96) <= 9: ys.append(yv)
    yy = float(np.mean(ys)) if ys else y96
    return [round(float(x96 - INSET), 1), round(float(yy), 1)]


def measure_sheet(key, prior):
    sheet = np.asarray(Image.open(os.path.join(ART, key + '.webp')).convert('RGBA'))
    js = json.load(open(os.path.join(ART, key + '.json')))
    fw, fh, px96 = js['fw'], js['fh'], js['px96']
    out = {'walk': [], 'atk': []}
    for f in js['frames']:
        p = anchor_for_frame(sheet, f, fw, fh, px96, prior)
        out[f['kind']].append(p)
    return out, js


if __name__ == '__main__':
    res = {}
    for cls in ORDER:
        out, js = measure_sheet('sheet24_' + cls, (IDLE_Y[cls], IDLE_X[cls]))
        ov = OVERRIDES.get(cls, {})
        for i, p in ov.get('w', {}).items(): out['walk'][i] = [float(p[0]), float(p[1])]
        for i, p in ov.get('a', {}).items(): out['atk'][i] = [float(p[0]), float(p[1])]
        res[cls] = {'idle': [IDLE_X[cls], IDLE_Y[cls]], 'w': out['walk'], 'a': out['atk']}
        print('%-8s walk' % cls, [tuple(v) for v in out['walk']])
        print('%-8s  atk' % '', [tuple(v) for v in out['atk']])
    fams = {}
    for fam in EXEC_FAM:
        out, js = measure_sheet('atk12_exec_' + fam, (IDLE_Y['exec'], IDLE_X['exec']))
        for i, p in FAM_OVERRIDES.get(fam, {}).items(): out['atk'][i] = [float(p[0]), float(p[1])]
        fams[fam] = out['atk']
        print('fam %-7s' % fam, [tuple(v) for v in out['atk']])
    json.dump({'classes': res, 'fam': fams}, open(os.path.join(ART, '_anchors_auto.json'), 'w'), indent=0)
