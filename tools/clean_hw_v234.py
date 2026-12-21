#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.3.4 '한 손 파지 통일' — 양손 무기 11종 hw_<type>.webp 에서 허공에 뜬 두 번째 손(보조 손)을 제거한다.

방법(클린업 복원):
- hw_ 파츠는 art_src/v231/w_<type>.webp (손 없는 순수 무기)를 베이스로 편집 생성됐으므로,
  같은 무기를 같은 위치・배율(정합 실측 ALIGN)로 다시 그린 w_ 픽셀을 '복원 소스'로 쓴다.
- 각 파츠의 보조 손 영역(rect) 안에서 ① 순수 무기 알파 밖으로 튀어나온 손 픽셀 ② 무기 픽셀과 색이 다른
  손가락・장갑 픽셀을 마스크로 잡아, 그 자리를 정렬된 w_(자루/총열)로 덮어쓴다(덮을 곳이 없으면 투명).
  마스크를 살짝 팽창・페더링해 경계를 부드럽게 잇고, rect 자체는 손 전체를 넉넉히 품도록 잡아
  메인 손・무기 본체는 건드리지 않는다.
- 결과: 주 손 1개 + 무기만 남은 일체형 파츠. 캔버스 크기・주 손 피벗 좌표계는 그대로 유지.
- 원본은 art_src/v232/v233_bak/ 에 한 번만 백업. twin_daggers(한 손+단검)는 대상 아님.
"""
import os, sys, shutil
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v232')
BAK = os.path.join(ART, 'v233_bak')
SRC231 = os.path.join(BASE, 'art_src', 'v231')

# name: (s, off) — hw 파츠 좌표계에서 w_<type> 이 놓인 배율・오프셋(손 영역 제외 정합 실측 최적값)
ALIGN = {
    'greatsword': (0.995, (1, 1)),
    'axe':        (1.000, (-1, 1)),
    'mace':       (0.990, (2, 1)),
    'cleaver':    (0.995, (1, 1)),
    'halberd':    (0.995, (1, 6)),
    'harpoon':    (0.995, (1, 1)),
    'bone_staff': (0.995, (1, 1)),
    'shotgun':    (0.995, (1, 1)),
    'musket':     (0.995, (1, 1)),
    'crossbow':   (1.000, (0, 1)),
    'flamer':     (0.895, (33, 1)),
}

# 보조 손(두 번째 손)이 들어 있는 넉넉한 사각형 (x0, y0, x1, y1) — 메인 손・무기 끝단과 겹치지 않게.
# 주석: 보조 손 위치(참고) — 기존 손목 정리(trim_hw_v233) 의 두 번째 cut 기준점.
SECOND_HAND_RECT = {
    'greatsword': (4, 14, 58, 92),      # 손목 쪽(왼쪽) 뒤 손 — 주 손 피벗 76
    'axe':        (156, 30, 226, 96),   # 머리 쪽(오른쪽) 앞 손 — 주 손 피벗 62
    'mace':       (126, 22, 202, 78),   # 머리 쪽(오른쪽) 앞 손 — 주 손 피벗 62
    'cleaver':    (6, 8, 78, 86),       # 손목 쪽(왼쪽) 뒤 손 — 주 손 피벗 100
    'halberd':    (44, 10, 102, 74),    # 자루 뒤쪽(왼쪽) 손 — 주 손 피벗 162
    'harpoon':    (16, 8, 88, 72),      # 자루 뒤쪽(왼쪽) 손 — 주 손 피벗 160
    'bone_staff': (138, 4, 204, 86),    # 해골 머리 쪽(오른쪽) 손 — 주 손 피벗 62
    'shotgun':    (182, 30, 274, 98),   # 총열 아래(오른쪽) 앞 손 — 주 손 피벗 86
    'musket':     (152, 18, 226, 78),   # 총열 아래(오른쪽) 앞 손 — 주 손 피벗 82
    'crossbow':   (176, 70, 254, 132),  # 앞 손잡이(오른쪽) 손 — 주 손 피벗 112
    'flamer':     (156, 42, 250, 104),  # 전방 손잡이(오른쪽) 손 — 주 손 피벗 86
}

DIFF_THR = 30.0     # 무기 픽셀과 색이 이만큼 다르면 손가락・장갑 픽셀로 간주
DILATE = 2          # 손 마스크 팽창(px) — 손 가장자리 먹선・안티에일리어싱 덮기
FEATHER = 1.6       # 마스크 경계 페더(px)


def _blur(mask, sigma=1.6):
    """작은 가우시안 블러(분리형) — 마스크 페더링용."""
    if sigma <= 0:
        return mask
    r = max(1, int(round(sigma * 2.2)))
    xs = np.arange(-r, r + 1, dtype=np.float32)
    k = np.exp(-(xs * xs) / (2 * sigma * sigma)); k /= k.sum()
    h, w = mask.shape
    p = np.pad(mask.astype(np.float32), ((0, 0), (r, r)), mode='edge')
    tmp = np.zeros_like(mask, dtype=np.float32)
    for i, kv in enumerate(k):
        tmp += kv * p[:, i:i + w]
    p = np.pad(tmp, ((r, r), (0, 0)), mode='edge')
    out = np.zeros_like(tmp)
    for i, kv in enumerate(k):
        out += kv * p[i:i + h, :]
    return out


def _dilate(mask, r):
    h, w = mask.shape
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy > r * r:
                continue
            ys = slice(max(0, dy), h + min(0, dy)); xs = slice(max(0, dx), w + min(0, dx))
            yd = slice(max(0, -dy), h + min(0, -dy)); xd = slice(max(0, -dx), w + min(0, -dx))
            out[yd, xd] |= mask[ys, xs]
    return out


def clean_one(name, write=True):
    src = os.path.join(BAK, 'hw_%s.webp' % name)
    if not os.path.exists(src):
        src = os.path.join(ART, 'hw_%s.webp' % name)
        os.makedirs(BAK, exist_ok=True)
        shutil.copy2(src, os.path.join(BAK, 'hw_%s.webp' % name))
    im = Image.open(src).convert('RGBA')
    hw = np.asarray(im).astype(np.float32)
    H, W = hw.shape[:2]
    s, off = ALIGN[name]
    wim = Image.open(os.path.join(SRC231, 'w_%s.webp' % name)).convert('RGBA')
    cv = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cv.alpha_composite(wim.resize((max(1, int(round(wim.width * s))), max(1, int(round(wim.height * s)))), Image.LANCZOS), off)
    wa = np.asarray(cv).astype(np.float32)

    x0, y0, x1, y1 = SECOND_HAND_RECT[name]
    rect = np.zeros((H, W), dtype=bool); rect[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] = True
    ha = hw[..., 3] > 40; waa = wa[..., 3] > 40
    diff = np.abs(hw[..., :3] - wa[..., :3]).max(axis=2)
    hand = rect & ((ha & ~waa) | (ha & waa & (diff > DIFF_THR)))
    # 순수 무기 알파 밖으로 튀어나온 손 픽셀은 1px 먼저 넓게(안티에일리어싱), 무기 위 손가락은 DILATE 만큼
    grow = _dilate(hand & ~waa, 1) | _dilate(hand, DILATE)
    grow &= _dilate(rect, 4)
    m = _blur(grow, FEATHER)
    m = np.clip(m * 1.15, 0, 1)
    # rect 바깥으로 번진 페더는 금지(메인 손 침범 방지)
    m = np.where(_dilate(rect, 4), m, 0.0)

    out = np.zeros_like(hw)
    for ch in range(3):
        out[..., ch] = hw[..., ch] * (1 - m) + wa[..., ch] * m
    out[..., 3] = hw[..., 3] * (1 - m) + wa[..., 3] * m
    out = np.clip(out, 0, 255).astype(np.uint8)
    res = Image.fromarray(out, 'RGBA')
    if write:
        res.save(os.path.join(ART, 'hw_%s.webp' % name), 'WEBP', quality=92, method=6)
    removed = int(((hw[..., 3] > 110) & (out[..., 3] < 60)).sum())
    rest = int((out[..., 3] > 110).sum())
    return res, dict(removed=removed, opaque=rest, before=int((hw[..., 3] > 110).sum()))


def main():
    names = sys.argv[1:] or list(ALIGN.keys())
    for n in names:
        res, st = clean_one(n)
        print('%-13s removed %5d px  opaque %5d -> %5d' % (n, st['removed'], st['before'], st['opaque']))


if __name__ == '__main__':
    main()
