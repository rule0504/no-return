#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.3.3 '손+무기' 일체형 파츠 18종 손목 정리 — v2.3.2 hw_<type>.webp 에서 손목 선 밖으로 길게 삐져나온
아래팔·소매(깔때기 커프스) 끝을 잘라내고, 잘린 단면에 먹선 마감을 그려 넣는다.

- 원본은 art_src/v232/v232_orig/ 에 한 번만 백업한다.
- 좌표는 파츠 px(긴 변 320 기준) — 캔버스 크기는 그대로 두어 HAND_WEAPON_SPRITE 의 w/h/grip/off 좌표계가 그대로 유효하다.
- 잘라내기 규칙(손 spec): ref(손바닥 중심)에서 팔꿈치 방향 d 를 따라 t 만큼 간 곳이 손목 선.
  t > L + B * (1 - (s/W)^2) 이고 |s| < W 인 픽셀을 지운다(가운데가 살짝 볼록한 둥근 손목 단면).
  W 는 커프스 반폭보다 넓게 잡아 무기 본체가 지워지지 않게 한다.
- tools/gen_hw_v232.py 에서도 같은 TRIM_WRIST 규칙을 후처리로 적용한다(재생성 시 동일 결과).
"""
import os, sys, shutil
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v232')
ORIG = os.path.join(ART, 'v232_orig')

# name: { 'palm': (x, y) 새 주 손 피벗(손바닥 중심), 'cuts': [ (refx, refy, dx, dy, L, W, B), ... ] }
TRIM_WRIST = {
    'greatsword':    {'palm': (76, 46),  'cuts': [(28, 46, 0, 1, 22, 24, 4), (76, 46, 0, 1, 22, 24, 4)]},
    'axe':           {'palm': (62, 58),  'cuts': [(62, 58, 0, 1, 20, 32, 4), (180, 58, 0, 1, 20, 32, 4)]},
    'mace':          {'palm': (62, 52),  'cuts': [(62, 52, 0, 1, 20, 34, 4), (155, 52, 0, 1, 20, 34, 4)]},
    'cleaver':       {'palm': (100, 48), 'cuts': [(40, 48, 0, 1, 20, 28, 4), (100, 48, 0, 1, 22, 30, 4)]},
    'twin_daggers':  {'palm': (60, 46),  'cuts': [(60, 46, 0, 1, 26, 30, 4)]},
    'halberd':       {'palm': (162, 45), 'cuts': [(68, 46, -0.15, -0.988, 15, 26, 3), (162, 46, -0.25, -0.968, 15, 26, 3)]},
    'harpoon':       {'palm': (160, 28), 'cuts': [(34, 28, 0, 1, 20, 28, 4), (160, 28, 0, 1, 20, 30, 4)]},
    'rapier':        {'palm': (52, 58),  'cuts': [(50, 56, -0.55, -0.835, 16, 32, 4)]},
    'revolver':      {'palm': (76, 102), 'cuts': [(70, 104, -0.9, 0.436, 30, 44, 4)]},
    'shotgun':       {'palm': (86, 62),  'cuts': [(92, 62, -0.97, 0.24, 26, 40, 4), (190, 55, 0, 1, 20, 33, 4), (230, 50, 0, 1, 26, 18, 3)]},
    'musket':        {'palm': (82, 46),  'cuts': [(32, 52, 0, 1, 20, 24, 4), (178, 50, 0, 1, 18, 26, 4)]},
    'crossbow':      {'palm': (112, 106), 'cuts': [(46, 100, 0, 1, 6, 30, 4), (10, 100, 0, 1, 6, 12, 3), (184, 95, 0, 1, 18, 24, 4)]},
    'flamer':        {'palm': (86, 62),  'cuts': [(88, 56, -0.98, 0.12, 28, 42, 4), (193, 70, 0, 1, 20, 30, 4)]},
    'bone_staff':    {'palm': (62, 33),  'cuts': [(62, 32, 0, 1, 22, 26, 4), (165, 38, 0, 1, 24, 26, 4)]},
    'grimoire':      {'palm': (56, 122), 'cuts': [(48, 118, -0.6, 0.8, 22, 28, 4)]},
    'tarot':         {'palm': (98, 220), 'cuts': [(88, 225, -0.55, 0.836, 24, 54, 5)]},
    'whip':          {'palm': (55, 40),  'cuts': [(55, 42, 0, 1, 24, 30, 4)]},
    'throwing_axes': {'palm': (86, 48),  'cuts': [(86, 48, 0, 1, 28, 44, 5)]},
}

INK = np.array([14, 9, 10], dtype=np.float32)   # 기존 먹선과 같은 계열의 흑갈색


def _erase_mask(h, w, cuts):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    erase = np.zeros((h, w), dtype=bool)
    for (rx, ry, dx, dy, L, W, B) in cuts:
        n = (dx * dx + dy * dy) ** 0.5
        dx, dy = dx / n, dy / n
        px, py = xx - rx, yy - ry
        t = px * dx + py * dy
        s = -px * dy + py * dx
        edge = L + B * (1.0 - np.clip(s / W, -1, 1) ** 2)
        erase |= (np.abs(s) < W) & (t > edge)
    return erase


def _drop_specks(alpha, max_area=250):
    """잘린 커프스 티끌 — 원래 한 덩어리였는데 절단으로 떨어져 나간 작은 조각(면적 max_area 이하)만 지운다."""
    H, W = alpha.shape
    lab = np.zeros((H, W), dtype=np.int32); n = 0; sizes = [0]; boxes = [None]
    for y in range(H):
        for x in range(W):
            if alpha[y, x] and not lab[y, x]:
                n += 1; stack = [(y, x)]; lab[y, x] = n; cnt = 0
                x0 = x1 = x; y0 = y1 = y
                while stack:
                    cy, cx = stack.pop(); cnt += 1
                    if cx < x0: x0 = cx
                    if cx > x1: x1 = cx
                    if cy < y0: y0 = cy
                    if cy > y1: y1 = cy
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < H and 0 <= nx < W and alpha[ny, nx] and not lab[ny, nx]:
                                lab[ny, nx] = n; stack.append((ny, nx))
                sizes.append(cnt); boxes.append((x0, y0, x1, y1))
    drop = np.zeros((H, W), dtype=bool)
    for i in range(1, n + 1):
        c = sizes[i]
        # 원본부터 따로 떠 있던 큰 조각(마도서 영혼 구슬 673px)은 유지, 절단 티끌만 제거
        if 2 <= c <= max_area:
            drop |= (lab == i)
    return drop


def trim_wrist(im, name):
    """hw_<type> RGBA Image 에서 손목 선 밖 아래팔·커프스를 지우고 단면에 먹선을 그린다. 크기는 유지."""
    spec = TRIM_WRIST.get(name)
    if not spec:
        return im
    arr = np.array(im.convert('RGBA'), dtype=np.float32)
    h, w = arr.shape[:2]
    a = arr[..., 3] > 40
    erase = _erase_mask(h, w, spec['cuts']) & a
    if not erase.any():
        return im
    arr[..., 3] = np.where(erase, 0.0, arr[..., 3])
    # 절단으로 떨어져 나온 커프스 티끌 정리
    speck = _drop_specks(arr[..., 3] > 40) & ~erase
    arr[..., 3] = np.where(speck, 0.0, arr[..., 3])
    erase = erase | speck
    # 단면 먹선 — 남은 픽셀 중 지운 픽셀과 2px 이내로 닿는 경계를 먹색으로 마감(안쪽으로 갈수록 옅게)
    core = np.zeros((h, w), dtype=bool)
    for r in (1, 2):
        for ddy in range(-r, r + 1):
            for ddx in range(-r, r + 1):
                if ddx * ddx + ddy * ddy > r * r:
                    continue
                ys = slice(max(0, ddy), h + min(0, ddy)); xs = slice(max(0, ddx), w + min(0, ddx))
                yd = slice(max(0, -ddy), h + min(0, -ddy)); xd = slice(max(0, -ddx), w + min(0, -ddx))
                core[yd, xd] |= erase[ys, xs]
    core &= ~erase & (arr[..., 3] > 40)
    # 가장자리일수록 진하게: 1px 경계 0.95, 2px 경계 0.55
    ring1 = np.zeros((h, w), dtype=bool)
    for ddy in (-1, 0, 1):
        for ddx in (-1, 0, 1):
            if ddx == 0 and ddy == 0:
                continue
            ys = slice(max(0, ddy), h + min(0, ddy)); xs = slice(max(0, ddx), w + min(0, ddx))
            yd = slice(max(0, -ddy), h + min(0, -ddy)); xd = slice(max(0, -ddx), w + min(0, -ddx))
            ring1[yd, xd] |= erase[ys, xs]
    ring1 &= ~erase & (arr[..., 3] > 40)
    ring2 = core & ~ring1
    for mask, k in ((ring2, 0.62), (ring1, 0.95)):
        arr[mask, 0] = arr[mask, 0] * (1 - k) + INK[0] * k
        arr[mask, 1] = arr[mask, 1] * (1 - k) + INK[1] * k
        arr[mask, 2] = arr[mask, 2] * (1 - k) + INK[2] * k
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')


def main():
    names = sys.argv[1:] or list(TRIM_WRIST.keys())
    if not os.path.isdir(ORIG):
        os.makedirs(ORIG, exist_ok=True)
    for t in names:
        dst = os.path.join(ART, 'hw_%s.webp' % t)
        bak = os.path.join(ORIG, 'hw_%s.webp' % t)
        if not os.path.exists(bak):
            shutil.copy2(dst, bak)
        src = bak if os.path.exists(bak) else dst
        im = Image.open(src).convert('RGBA')
        out = trim_wrist(im, t)
        out.save(dst, 'WEBP', quality=92, method=6)
        a0 = (np.array(im)[..., 3] > 110).sum(); a1 = (np.array(out)[..., 3] > 110).sum()
        print('%-14s %dx%d  opaque %d -> %d (-%.0f%%)  palm=%s' % (t, im.width, im.height, a0, a1, 100.0 * (a0 - a1) / max(1, a0), TRIM_WRIST[t]['palm']))


if __name__ == '__main__':
    main()
