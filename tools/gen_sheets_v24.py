#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.3.0 전 12직업 24프레임(걷기 12 + 공격 12) + 집행관 무기 계열 공격 시트 패커.

원본: work/murim-shots/ 6×2 크로마키 시트 PNG (12프레임: 윗줄 1~6, 아랫줄 7~12)
  - 걷기: no_return_walk12_sheet.png(exec) / v24_walk12_<cls>.png
  - 공격: no_return_atk12_sheet.png(exec heavy) / v24_atk12_<cls>.png
  - 집행관 계열 변형: no_return_atk12_{twin,thrust,gun,cast}.png

처리:
 1) 시트 전체에서 테두리와 연결된 초록 배경만 flood-fill 로 제거(캐릭터 내부의 초록 렌즈·발광 보존)
 2) 비배경 픽셀을 연결 요소로 나눠 각 요소를 '무게중심이 속한 셀'에 배정
    → 셀 경계로 망토 끝자락이 넘어가는 프레임도 잘리지 않고 통째로 보존 (brief: 패딩 여유)
 3) 프레임별: 발바닥 기준선 정렬 + 발 중심 x 를 셀 중앙에 + 점프(공중) 프레임은 lift 유지
 4) 6×4 WebP (rows 0-1 걷기 1~12, rows 2-3 공격 1~12) + 메타 JSON(프레임 위치·스케일)
    집행관 계열 변형은 6×2 WebP (공격 1~12) + 메타 JSON
"""
import os, sys, json
import numpy as np
import cv2
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))
SHOTS = os.path.join(os.path.dirname(BASE), 'murim-shots')
ART = os.path.join(BASE, 'art_src', 'v24')
os.makedirs(ART, exist_ok=True)

ORDER = ['exec', 'powder', 'flag', 'plague', 'abyss', 'grave', 'wraith', 'inq', 'iron', 'fortune', 'hound', 'bank']
EXEC_FAM = ['twin', 'thrust', 'gun', 'cast']
STAND_H = 148          # v2.2.1 시트와 같은 캐릭터 크기(셀 152 기준 148px → 인게임 93.5 @96)
CELL_FH_REF = 152      # v2.2.1 셀 높이 기준
PAD_TOP = 4
PAD_BOT = 2
PAD_X = 8
LIFT_TH = 7            # 기준선보다 이만큼(픽셀) 높으면 공중 점프로 보고 lift 유지


def src_path(cls, kind):
    if cls == 'exec':
        return os.path.join(SHOTS, 'no_return_atk12_sheet.png' if kind == 'atk' else 'no_return_walk12_sheet.png')
    return os.path.join(SHOTS, 'v24_%s12_%s.png' % (kind, cls))


def key_sheet(path):
    """-> RGBA uint8 (H,W,4) + label map. 테두리 연결 초록 배경만 제거."""
    rgb = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    H, W = rgb.shape[:2]
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum(r, b)
    gr = g - mx
    cand = ((gr > 42) & (g > 96)).astype(np.uint8)
    # 테두리에서 연결된 후보 영역만 배경
    num, lab = cv2.connectedComponents(cand, connectivity=4)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    border.discard(0)
    bg = np.isin(lab, list(border))
    # 캐릭터 안에 갇힌 초록('구멍': 팔과 몸 사이 등)도 제거하되,
    # 동그랗고 머리 쪽에 있는 렌즈(역병의사 고글)는 눈으로 보고 보존한다.
    keep_eye = np.zeros((H, W), bool)
    cw, ch = W / 6.0, H / 2.0
    for i in range(1, num):
        if i in border: continue
        x, y, w, h, a = [int(v) for v in cv2.connectedComponentsWithStats(cand, connectivity=4)[2][i]]
        fill = a / float(max(1, w * h)); asp = w / float(max(1, h))
        ry = (y - (ch if y >= H // 2 else 0)) / ch          # 셀(row) 안에서의 세로 위치 0..1
        if 150 <= a <= 620 and 0.7 <= asp <= 1.38 and fill >= 0.6 and ry <= 0.34:
            keep_eye |= (lab == i)
            continue
        bg |= (lab == i)
    bg &= ~keep_eye
    # 배경에 인접한 1~2px 초록 스필 완화
    bgd = cv2.dilate(bg.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1) > 0
    soft = np.clip(1.0 - (gr - 14.0) / 60.0, 0.0, 1.0)
    alpha = np.ones((H, W), np.float32)
    edge = bgd & (~bg)
    alpha[edge] = soft[edge]
    alpha[bg] = 0.0
    # 초록 스필 디스필 (보존한 눈 렌즈는 제외)
    g2 = g.copy()
    spill = (gr > 8) & (~keep_eye)
    g2[spill] = np.minimum(g[spill], mx[spill] + 6.0)
    rgba = np.dstack([r, g2, b, alpha * 255.0]).astype(np.uint8)
    return rgba


def split_frames(rgba, mode):
    """6×2 시트 → 12개 프레임 RGBA(전체 시트 크기 레이어, 해당 셀 요소만) 리스트."""
    H, W = rgba.shape[:2]
    solid = (rgba[..., 3] > 20).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(solid, connectivity=4)
    cells = [[[], []] for _ in range(6)]
    cell_area = (W / 6.0) * (H / 2.0)
    small = []
    for i in range(1, n):
        area = stats[i, cv2.CC_STAT_AREA]
        cx, cy = cent[i]
        c = min(5, max(0, int(cx / (W / 6.0))))
        r = min(1, max(0, int(cy / (H / 2.0))))
        if area < cell_area * 0.0016:
            small.append((i, area, cx, cy, c, r)); continue
        cells[c][r].append(i)
    # 작은 조각은 가장 가까운 큰 요소의 셀로 붙임(사슬·파편 등)
    for (i, area, cx, cy, c, r) in small:
        best = None
        for c2 in range(6):
            for r2 in range(2):
                for j in cells[c2][r2]:
                    x, y, w, h = stats[j, 0], stats[j, 1], stats[j, 2], stats[j, 3]
                    dx = max(x - cx, 0, cx - (x + w)); dy = max(y - cy, 0, cy - (y + h))
                    d = (dx * dx + dy * dy) ** 0.5
                    if best is None or d < best[0]: best = (d, c2, r2)
        if best and best[0] < W / 6.0 * 0.25:
            cells[best[1]][best[2]].append(i)
    frames = []
    for r in range(2):
        for c in range(6):
            ids = cells[c][r]
            if not ids:
                raise RuntimeError('empty cell r%d c%d' % (r, c))
            layer = np.zeros_like(rgba)
            m = np.isin(lab, ids)
            layer[m] = rgba[m]
            ys, xs = np.nonzero(layer[..., 3] > 20)
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            crop = layer[y0:y1, x0:x1]
            h = y1 - y0
            # 발 중심 x: 하단 12% 밴드 알파 가중 무게중심
            yb = max(0, h - max(2, int(h * 0.12)))
            band = crop[yb:h, :, 3].astype(np.float32)
            wx = band.sum(axis=0)
            sw = wx.sum()
            fcx = float((wx * np.arange(crop.shape[1])).sum() / sw) if sw > 0 else crop.shape[1] / 2.0
            frames.append({'img': crop, 'ax': fcx, 'h': int(h), 'w': int(crop.shape[1]),
                           'bottom': int(y1 - r * (H // 2)), 'ncomp': len(ids)})
    return frames


def align_and_pack(items, fw, fh, scale, cols, rows):
    """items: list of dict(kind, idx, fr, row, col) — 이미 스케일된 tight 스프라이트 포함."""
    sheet = Image.new('RGBA', (fw * cols, fh * rows), (0, 0, 0, 0))
    meta = []
    half = fw / 2.0
    for it in items:
        fr = it['fr']
        im2 = fr['img_s']
        w, h = im2.size
        ox = int(round(it['col'] * fw + half - fr['ax_s']))
        oy = int(round(it['row'] * fh + (fh - PAD_BOT) - h - fr['lift_s']))
        sheet.alpha_composite(im2, (ox, oy))
        meta.append({'kind': it['kind'], 'idx': it['idx'], 'row': it['row'], 'col': it['col'],
                     'x': ox - it['col'] * fw, 'y': oy - it['row'] * fh, 'w': w, 'h': h,
                     'ax': round(float(fr['ax_s']), 2), 'feetY': fh - PAD_BOT,
                     'lift': round(float(fr['lift_s']), 2)})
    return sheet, meta


def measure_frames(frames):
    return [f['h'] for f in frames]


def build_class(cls, verbose=True):
    walk_p = src_path(cls, 'walk'); atk_p = src_path(cls, 'atk')
    wf = split_frames(key_sheet(walk_p), 'walk')
    af = split_frames(key_sheet(atk_p), 'atk')
    # 기준선: 종류별 median bottom
    wmed = float(np.median([f['bottom'] for f in wf]))
    amed = float(np.median([f['bottom'] for f in af]))
    for f in wf:
        d = wmed - f['bottom']
        f['lift_px'] = d if d >= LIFT_TH else 0.0
    for f in af:
        d = amed - f['bottom']
        f['lift_px'] = d if d >= LIFT_TH else 0.0
    # 스케일: 걷기 최대 높이 → STAND_H (걷기·공격 동일 스케일, 너무 큰 공격 프레임은 상한)
    maxw = max(f['h'] for f in wf); maxa = max(f['h'] for f in af)
    scale = STAND_H / float(maxw)
    if maxa * scale > STAND_H * 1.34:
        scale = STAND_H * 1.34 / float(maxa)
    # 정렬된 치수
    for f in wf + af:
        im = Image.fromarray(f['img'], 'RGBA')
        w2 = max(1, int(round(im.width * scale))); h2 = max(1, int(round(im.height * scale)))
        f['img_s'] = im.resize((w2, h2), Image.LANCZOS)
        f['ax_s'] = f['ax'] * scale
        f['lift_s'] = f['lift_px'] * scale
        f['top_px'] = f['h'] * scale + f['lift_s']
    allf = wf + af
    fh = int(np.ceil(max(f['top_px'] for f in allf))) + PAD_TOP + PAD_BOT
    max_l = max(f['ax_s'] for f in allf); max_r = max(f['img_s'].width - f['ax_s'] for f in allf)
    half = int(np.ceil(max(max_l, max_r))) + PAD_X
    fw = half * 2
    items = []
    for i, f in enumerate(wf):
        items.append({'kind': 'walk', 'idx': i, 'fr': f, 'row': i // 6, 'col': i % 6})
    for i, f in enumerate(af):
        items.append({'kind': 'atk', 'idx': i, 'fr': f, 'row': 2 + i // 6, 'col': i % 6})
    sheet, meta = align_and_pack(items, fw, fh, scale, 6, 4)
    dst = os.path.join(ART, 'sheet24_%s.webp' % cls)
    sheet.save(dst, 'WEBP', quality=88, method=6)
    # 96 스케일(셀 152 기준) 손 좌표 변환용 계수
    ren = 96.0 / CELL_FH_REF
    js = {'fw': fw, 'fh': fh, 'cols': 6, 'rows': 4, 'renderH': round(fh * ren, 2), 'px96': round(ren, 6),
          'scale': round(scale, 4), 'maxw': maxw, 'maxa': maxa, 'wmed': wmed, 'amed': amed,
          'frames': meta}
    json.dump(js, open(os.path.join(ART, 'sheet24_%s.json' % cls), 'w'))
    if verbose:
        print('%-8s sheet24 %dx%d cell=%dx%d scale=%.3f walk_h=%d atk_h=%d ->%dKB comps=%s' % (
            cls, sheet.width, sheet.height, fw, fh, scale, maxw, maxa, os.path.getsize(dst) // 1024,
            '/'.join(str(f['ncomp']) for f in wf + af)))
    return js


def build_exec_family(fam, verbose=True):
    p = os.path.join(SHOTS, 'no_return_atk12_%s.png' % fam)
    af = split_frames(key_sheet(p), 'atk')
    amed = float(np.median([f['bottom'] for f in af]))
    for f in af:
        d = amed - f['bottom']
        f['lift_px'] = d if d >= LIFT_TH else 0.0
    # exec 기본 시트와 같은 스케일 기준(걷기 최대 높이) 사용
    wjs = json.load(open(os.path.join(ART, 'sheet24_exec.json')))
    scale = wjs['scale']
    maxa = max(f['h'] for f in af)
    if maxa * scale > STAND_H * 1.34:
        scale = STAND_H * 1.34 / float(maxa)
    for f in af:
        im = Image.fromarray(f['img'], 'RGBA')
        w2 = max(1, int(round(im.width * scale))); h2 = max(1, int(round(im.height * scale)))
        f['img_s'] = im.resize((w2, h2), Image.LANCZOS)
        f['ax_s'] = f['ax'] * scale; f['lift_s'] = f['lift_px'] * scale
        f['top_px'] = f['h'] * scale + f['lift_s']
    fh = int(np.ceil(max(f['top_px'] for f in af))) + PAD_TOP + PAD_BOT
    max_l = max(f['ax_s'] for f in af); max_r = max(f['img_s'].width - f['ax_s'] for f in af)
    half = int(np.ceil(max(max_l, max_r))) + PAD_X
    fw = half * 2
    items = [{'kind': 'atk', 'idx': i, 'fr': f, 'row': i // 6, 'col': i % 6} for i, f in enumerate(af)]
    sheet, meta = align_and_pack(items, fw, fh, scale, 6, 2)
    dst = os.path.join(ART, 'atk12_exec_%s.webp' % fam)
    sheet.save(dst, 'WEBP', quality=88, method=6)
    ren = 96.0 / CELL_FH_REF
    js = {'fw': fw, 'fh': fh, 'cols': 6, 'rows': 2, 'renderH': round(fh * ren, 2), 'px96': round(ren, 6),
          'scale': round(scale, 4), 'frames': meta}
    json.dump(js, open(os.path.join(ART, 'atk12_exec_%s.json' % fam), 'w'))
    if verbose:
        print('%-8s atk12_exec_%s %dx%d cell=%dx%d scale=%.3f ->%dKB' % (fam, fam, sheet.width, sheet.height, fw, fh, scale, os.path.getsize(dst) // 1024))
    return js


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    names = args or ORDER
    for n in names:
        build_class(n)
    if '--execfam' in sys.argv or not args:
        for fam in EXEC_FAM:
            build_exec_family(fam)
    tot = sum(os.path.getsize(os.path.join(ART, f)) for f in os.listdir(ART) if f.endswith('.webp'))
    print('total webp %.1f KB' % (tot / 1024.0))
