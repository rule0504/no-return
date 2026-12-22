#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.9 패커 — work/murim-shots/v257/ 의 크로마키 6×2 시트(신규 직업 cursed_tailor + 변형 공격 + 신규 무기 hw)를 아트 에셋으로 정리한다.
  1) 변형 공격 시트 atk12_<cls>_<fam>.png → art_src/v24/atk12_<cls>_<fam>.webp(+.json, 6×2)
  2) <cls> walk12 + atk12 → art_src/v24/sheet24_<cls>.webp(+.json, 6×4)
  3) hw_<wt>_raw.png → art_src/v232/hw_<wt>.webp (긴 변 320px, 초록 크로마키)
사용법: python3 tools/gen_atk12_v257.py [--q=80] [atk|new|hw|all ...]
"""
import os, sys, json
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_sheets_v24 import key_sheet, split_frames, align_and_pack, STAND_H, CELL_FH_REF, PAD_TOP, PAD_BOT, PAD_X, LIFT_TH

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v24')
RAW = os.path.normpath(os.path.join(BASE, '..', 'murim-shots', 'v259'))
V232 = os.path.join(BASE, 'art_src', 'v232')
CLASS_FAMILY = {'ruin_avatar': 'heavy', 'gale_avatar': 'twin', 'immortal_avatar': 'heavy', 'desire_avatar': 'heavy', 'mind_avatar': 'cast'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']
NEW1 = ['ruin_avatar', 'gale_avatar', 'immortal_avatar', 'desire_avatar', 'mind_avatar']
HW1 = ['ruin_maul', 'wind_claws', 'blood_tower_shield', 'avarice_scales', 'halo_wheel']
Q = 74


def split_frames_cut(rgba):
    """인접 프레임의 손·소매가 맞닿아 한 연결 요소로 합쳐진 6×2 시트용 분리기 —
       셀 경계를 넘나드는 큰 요소는 셀 경계(x=W/6 간격)에서 칼질해 각 셀에 배정한다."""
    H, W = rgba.shape[:2]
    cw, ch = W / 6.0, H / 2.0
    solid = (rgba[..., 3] > 20).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(solid, connectivity=4)
    cell_area = cw * ch
    layers = [[np.zeros_like(rgba) for _ in range(2)] for _ in range(6)]
    GX = np.minimum(5, (np.arange(W) / cw).astype(int))
    GY = np.minimum(1, (np.arange(H) / ch).astype(int))
    grid_c = np.broadcast_to(GX[None, :], (H, W))
    grid_r = np.broadcast_to(GY[:, None], (H, W))
    for i in range(1, n):
        area = stats[i, cv2.CC_STAT_AREA]
        if area < cell_area * 0.0016: continue
        m = (lab == i)
        xs = np.nonzero(m.any(axis=0))[0]; ys = np.nonzero(m.any(axis=1))[0]
        bw = xs.max() - xs.min() + 1; bh = ys.max() - ys.min() + 1
        if bw > cw * 1.2 or bh > ch * 1.2:   # 합쳐진 요소 → 셀 경계로 분할
            for cc in np.unique(grid_c[m]):
                for rr in np.unique(grid_r[m]):
                    sel = m & (grid_c == cc) & (grid_r == rr)
                    if sel.any(): layers[cc][rr][sel] = rgba[sel]
        else:
            cx, cy = cent[i]; cc = min(5, max(0, int(cx / cw))); rr = min(1, max(0, int(cy / ch)))
            layers[cc][rr][m] = rgba[m]
    frames = []
    for r in range(2):
        for c in range(6):
            layer = layers[c][r]
            ys, xs = np.nonzero(layer[..., 3] > 20)
            if len(xs) == 0: raise RuntimeError('empty cell r%d c%d' % (r, c))
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            crop = layer[y0:y1, x0:x1]; h = int(y1 - y0)
            yb = max(0, h - max(2, int(h * 0.12)))
            band = crop[yb:h, :, 3].astype(np.float32); wx = band.sum(axis=0); sw = wx.sum()
            fcx = float((wx * np.arange(crop.shape[1])).sum() / sw) if sw > 0 else crop.shape[1] / 2.0
            frames.append({'img': crop, 'ax': fcx, 'h': h, 'w': int(crop.shape[1]), 'bottom': int(y1 - r * (H // 2)), 'ncomp': 1})
    return frames


def split_any(rgba):
    try: return split_frames(rgba, 'atk')
    except RuntimeError: return split_frames_cut(rgba)


def prep_frames(raw_path):
    af = split_any(key_sheet(raw_path))
    amed = float(np.median([f['bottom'] for f in af]))
    for f in af:
        d = amed - f['bottom']
        f['lift_px'] = d if d >= LIFT_TH else 0.0
    return af


def build_variant(cls, fam, q=Q):
    raw = os.path.join(RAW, 'atk12_%s_%s.png' % (cls, fam))
    if not os.path.exists(raw): return 'no raw'
    wjs = json.load(open(os.path.join(ART, 'sheet24_%s.json' % cls)))
    af = prep_frames(raw)
    scale = wjs['scale']
    maxa = max(f['h'] for f in af)
    if maxa * scale > STAND_H * 1.34: scale = STAND_H * 1.34 / float(maxa)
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
    dst = os.path.join(ART, 'atk12_%s_%s.webp' % (cls, fam))
    sheet.save(dst, 'WEBP', quality=q, method=6)
    ren = 96.0 / CELL_FH_REF
    js = {'fw': fw, 'fh': fh, 'cols': 6, 'rows': 2, 'renderH': round(fh * ren, 2), 'px96': round(ren, 6),
          'scale': round(scale, 4), 'frames': meta}
    json.dump(js, open(os.path.join(ART, 'atk12_%s_%s.json' % (cls, fam)), 'w'))
    return '%dx%d cell=%dx%d scale=%.3f ->%dKB' % (sheet.width, sheet.height, fw, fh, scale, os.path.getsize(dst) // 1024)


def build_new(cls, q=84):
    wp = os.path.join(RAW, 'walk12_%s.png' % cls); ap = os.path.join(RAW, 'atk12_%s.png' % cls)
    if not (os.path.exists(wp) and os.path.exists(ap)): return 'no raw'
    wf = split_any(key_sheet(wp)); af = split_any(key_sheet(ap))
    wmed = float(np.median([f['bottom'] for f in wf])); amed = float(np.median([f['bottom'] for f in af]))
    for f in wf:
        d = wmed - f['bottom']; f['lift_px'] = d if d >= LIFT_TH else 0.0
    for f in af:
        d = amed - f['bottom']; f['lift_px'] = d if d >= LIFT_TH else 0.0
    maxw = max(f['h'] for f in wf); maxa = max(f['h'] for f in af)
    scale = STAND_H / float(maxw)
    if maxa * scale > STAND_H * 1.34: scale = STAND_H * 1.34 / float(maxa)
    for f in wf + af:
        im = Image.fromarray(f['img'], 'RGBA')
        w2 = max(1, int(round(im.width * scale))); h2 = max(1, int(round(im.height * scale)))
        f['img_s'] = im.resize((w2, h2), Image.LANCZOS)
        f['ax_s'] = f['ax'] * scale; f['lift_s'] = f['lift_px'] * scale
        f['top_px'] = f['h'] * scale + f['lift_s']
    fh = int(np.ceil(max(f['top_px'] for f in wf + af))) + PAD_TOP + PAD_BOT
    max_l = max(f['ax_s'] for f in wf + af); max_r = max(f['img_s'].width - f['ax_s'] for f in wf + af)
    half = int(np.ceil(max(max_l, max_r))) + PAD_X
    fw = half * 2
    items = [{'kind': 'walk', 'idx': i, 'fr': f, 'row': i // 6, 'col': i % 6} for i, f in enumerate(wf)] + \
            [{'kind': 'atk', 'idx': i, 'fr': f, 'row': 2 + i // 6, 'col': i % 6} for i, f in enumerate(af)]
    sheet, meta = align_and_pack(items, fw, fh, scale, 6, 4)
    dst = os.path.join(ART, 'sheet24_%s.webp' % cls)
    sheet.save(dst, 'WEBP', quality=q, method=6)
    ren = 96.0 / CELL_FH_REF
    js = {'fw': fw, 'fh': fh, 'cols': 6, 'rows': 4, 'renderH': round(fh * ren, 2), 'px96': round(ren, 6),
          'scale': round(scale, 4), 'maxw': maxw, 'maxa': maxa, 'wmed': wmed, 'amed': amed, 'frames': meta}
    json.dump(js, open(os.path.join(ART, 'sheet24_%s.json' % cls), 'w'))
    return '%dx%d cell=%dx%d scale=%.3f walk_h=%d atk_h=%d ->%dKB' % (sheet.width, sheet.height, fw, fh, scale, maxw, maxa, os.path.getsize(dst) // 1024)


def key_hw(path, max_dim=320, q=90):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(r, b); gr = g - mx
    bg = (gr > 40) & (g > 90)
    gy = np.clip((gr - 6.0) / 60.0, 0.0, 1.0)
    g2 = np.minimum(g, mx + 8.0)
    alpha = np.where(bg, 0.0, 1.0 - gy * 0.85); alpha = np.clip(alpha, 0.0, 1.0)
    rgba = np.dstack([r, g2, b, alpha * 255.0]).astype(np.uint8)
    out = Image.fromarray(rgba, 'RGBA')
    bb = out.getbbox()
    if not bb: return None
    x0, y0, x1, y1 = bb; pad = 6
    out = out.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))
    w, h = out.size; sc = min(1.0, max_dim / float(max(w, h)))
    if sc < 1.0:
        out = out.convert('RGBa').resize((max(1, int(round(w * sc))), max(1, int(round(h * sc)))), Image.LANCZOS).convert('RGBA')
    return out


def build_hw(wt, q=90):
    raw = os.path.join(RAW, 'hw_%s_raw.png' % wt)
    if not os.path.exists(raw): return 'no raw'
    im = key_hw(raw)
    if im is None: return 'empty'
    dst = os.path.join(V232, 'hw_%s.webp' % wt)
    im.save(dst, 'WEBP', quality=q, method=6)
    return '%dx%d ->%dKB' % (im.width, im.height, os.path.getsize(dst) // 1024)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:]]
    if any(a.startswith('--q=') for a in args):
        Q = int([a for a in args if a.startswith('--q=')][0].split('=')[1]); args = [a for a in args if not a.startswith('--q=')]
    parts = args or ['atk', 'new', 'hw']
    if 'atk' in parts or 'all' in parts:
        for cls in CLASS_FAMILY:
            for fam in VARIANT_FAMS:
                if fam == CLASS_FAMILY[cls]: continue
                try: msg = build_variant(cls, fam, Q)
                except Exception as e: msg = 'ERR %r' % (e,)
                print('atk  %-13s %-6s %s' % (cls, fam, msg), flush=True)
    if 'new' in parts or 'all' in parts:
        for cls in NEW1:
            try: msg = build_new(cls)
            except Exception as e: msg = 'ERR %r' % (e,)
            print('new  %-13s %s' % (cls, msg), flush=True)
    if 'hw' in parts or 'all' in parts:
        for wt in HW1:
            try: msg = build_hw(wt)
            except Exception as e: msg = 'ERR %r' % (e,)
            print('hw   %-13s %s' % (wt, msg), flush=True)
