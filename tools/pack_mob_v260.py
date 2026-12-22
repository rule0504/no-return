#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6.0 몹 모션 패커 — work/murim-shots/v260/{walk8,atk8}_<key>.png (4×2 크로마키 8프레임)
   → art_src/v260/{walk8_,atk8_}<key>.webp (4×2 정규화 셀 시트) + art_src/v260/motion_meta.json.

  처리:
   1) 테두리 연결 초록 배경만 제거(v2.3.0 key_sheet 방식) + 초록 스필 디스필
   2) 연결 요소 → 4×2 셀 배정 (셀 경계를 넘나드는 큰 요소는 셀 경계로 칼질)
   3) 프레임별 발바닥 기준선 정렬 · 발 중심 x 를 셀 중앙에 · 공중 프레임 lift 유지
   4) 걷기·공격 같은 스케일(걷기 최대 높이 = 셀 내 캐릭터 높이 ch) · 4×2 WebP + 메타
  usage: python3 tools/pack_mob_v260.py [key ...] [--q=80] [--preview]
"""
import os, sys, json, glob
import numpy as np, cv2
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))
RAW = os.path.join(WS, 'work', 'murim-shots', 'v260')
ART = os.path.join(BASE, 'art_src', 'v260')
os.makedirs(ART, exist_ok=True)

COLS, ROWS = 4, 2
PAD_TOP, PAD_BOT, PAD_X = 4, 3, 6
LIFT_TH = 8
Q = 70

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_mob_v260 import KEYS, ORDER  # noqa: E402

# 셀 내 목표 캐릭터 높이(px) — 티어별 해상도 예산
def target_ch(key):
    h, tier, _ = KEYS[key]
    if tier == 'boss':
        return int(round(min(252, max(196, h * 1.1))))
    if tier == 'mb':
        return int(round(min(152, max(126, h * 1.16))))
    if tier == 'heavy':
        return int(round(min(136, max(112, h * 1.16))))
    return int(round(min(116, max(84, h * 1.3))))

# 묵직한 템포 — 걷기 프레임레이트(8프레임 사이클) · 공격 후 회수 홀드(초)
WFPS_OVERRIDE = {
  'ghoul': 7.0, 'saw_puppet': 7.0, 'stalker': 7.5, 'grave_wraith': 6.5, 'void_shade': 7.0,
  'blood_leech': 6.5, 'rift_stalker': 7.0, 'drowned_crawler': 6.5, 'maggot': 5.5, 'barnacle_leech': 5.5,
  'flayed_torso': 6.0, 'flesh_hound': 7.0, 'mb_rat_chimera': 4.8, 'mb_flayed_cerb': 4.8, 'mb_bone_weaver': 4.8,
  'mb_iron_torturer': 4.2, 'boss_eye': 2.6, 'boss_unmaker': 3.0, 'boss_void': 2.8, 'boss_seraph': 2.8,
  'boss_drowned': 3.0, 'boss_choir': 2.4, 'boss_flesh': 2.6, 'boss_chain': 3.2, 'coffin_bearer': 5.0,
  'abyss_diver': 4.8, 'gold_exec': 5.2, 'pus_abomination': 4.6, 'meat_choir': 4.2, 'bell_herald': 4.4,
  'iron_maiden': 4.4, 'iron_penitent': 6.0, 'zealot': 6.2, 'cultist': 6.0, 'skeleton': 6.2,
  'brute_placeholder': 0,
}
HOLD_BY_TIER = {'mob': 0.30, 'heavy': 0.36, 'mb': 0.44, 'boss': 0.56}


def wfps_for(key):
    if key in WFPS_OVERRIDE and WFPS_OVERRIDE[key] > 0:
        return WFPS_OVERRIDE[key]
    tier = KEYS[key][1]
    return {'mob': 6.4, 'heavy': 5.0, 'mb': 4.1, 'boss': 3.0}[tier]


def hold_for(key):
    return HOLD_BY_TIER[KEYS[key][1]]


def key_sheet(path):
    """-> RGBA uint8 (H,W,4). 테두리와 연결된 크로마 그린만 제거 + 스필 완화."""
    rgb = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    H, W = rgb.shape[:2]
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum(r, b)
    gr = g - mx
    cand = ((gr > 42) & (g > 96)).astype(np.uint8)
    num, lab = cv2.connectedComponents(cand, connectivity=4)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    border.discard(0)
    bg = np.isin(lab, list(border))
    # 몹·보스 원화에는 크로마 그린 렌즈가 없으므로 내부에 갇힌 초록 구멍까지 전부 배경으로 제거
    keep_eye = np.zeros((H, W), bool)
    bg = cand > 0
    bgd = cv2.dilate(bg.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1) > 0
    soft = np.clip(1.0 - (gr - 14.0) / 60.0, 0.0, 1.0)
    alpha = np.ones((H, W), np.float32)
    edge = bgd & (~bg)
    alpha[edge] = soft[edge]
    alpha[bg] = 0.0
    g2 = g.copy()
    spill = (gr > 8) & (~keep_eye)
    g2[spill] = np.minimum(g[spill], mx[spill] + 6.0)
    rgba = np.dstack([r, g2, b, alpha * 255.0]).astype(np.uint8)
    return rgba


def split_frames(rgba):
    """4×2 시트 → 8개 프레임 RGBA tight crop 목록(행 우선). 셀 경계 넘나드는 요소는 경계에서 자른다."""
    H, W = rgba.shape[:2]
    cw, ch = W / float(COLS), H / float(ROWS)
    solid = (rgba[..., 3] > 20).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(solid, connectivity=4)
    cell_area = cw * ch
    layers = [[np.zeros_like(rgba) for _ in range(ROWS)] for _ in range(COLS)]
    GX = np.minimum(COLS - 1, (np.arange(W) / cw).astype(int))
    GY = np.minimum(ROWS - 1, (np.arange(H) / ch).astype(int))
    grid_c = np.broadcast_to(GX[None, :], (H, W)); grid_r = np.broadcast_to(GY[:, None], (H, W))
    small = []
    for i in range(1, n):
        area = stats[i, cv2.CC_STAT_AREA]
        if area < cell_area * 0.0012:
            small.append(i); continue
        m = (lab == i)
        xs = np.nonzero(m.any(axis=0))[0]; ys = np.nonzero(m.any(axis=1))[0]
        bw = xs.max() - xs.min() + 1; bh = ys.max() - ys.min() + 1
        if bw > cw * 1.18 or bh > ch * 1.18:      # 합쳐진 요소 → 셀 경계로 분할
            for cc in np.unique(grid_c[m]):
                for rr in np.unique(grid_r[m]):
                    sel = m & (grid_c == cc) & (grid_r == rr)
                    if sel.any(): layers[cc][rr][sel] = rgba[sel]
        else:
            cx, cy = cent[i]; cc = min(COLS - 1, max(0, int(cx / cw))); rr = min(ROWS - 1, max(0, int(cy / ch)))
            layers[cc][rr][m] = rgba[m]
    for i in small:
        cx, cy = cent[i]; cc = min(COLS - 1, max(0, int(cx / cw))); rr = min(ROWS - 1, max(0, int(cy / ch)))
        m = (lab == i); layers[cc][rr][m] = rgba[m]
    frames = []
    for r in range(ROWS):
        for c in range(COLS):
            layer = layers[c][r]
            ys, xs = np.nonzero(layer[..., 3] > 20)
            if len(xs) == 0: raise RuntimeError('empty cell r%d c%d' % (r, c))
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            crop = layer[y0:y1, x0:x1]; h = int(y1 - y0)
            yb = max(0, h - max(2, int(h * 0.12)))
            band = crop[yb:h, :, 3].astype(np.float32); wx = band.sum(axis=0); sw = wx.sum()
            fcx = float((wx * np.arange(crop.shape[1])).sum() / sw) if sw > 0 else crop.shape[1] / 2.0
            frames.append({'img': crop, 'ax': fcx, 'h': int(h), 'w': int(crop.shape[1]), 'bottom': int(y1 - r * ch)})
    return frames, [float(f['h']) for f in frames]


def prep(key, kind):
    raw = os.path.join(RAW, '%s8_%s.png' % (kind, key))
    fr, hs = split_frames(key_sheet(raw))
    med = float(np.median([f['bottom'] for f in fr]))
    for f in fr:
        d = med - f['bottom']
        f['lift_px'] = d if d >= LIFT_TH else 0.0
    return fr, hs


def build(key, q=Q, verbose=True):
    wf, whs = prep(key, 'walk')
    af, ahs = prep(key, 'atk')
    ch_t = target_ch(key)
    maxw = max(f['h'] for f in wf); maxa = max(f['h'] for f in af)
    scale = ch_t / float(maxw)
    if maxa * scale > ch_t * 1.40:
        scale = ch_t * 1.40 / float(maxa)
    for f in wf + af:
        im = Image.fromarray(f['img'], 'RGBA')
        w2 = max(1, int(round(im.width * scale))); h2 = max(1, int(round(im.height * scale)))
        f['img_s'] = im.resize((w2, h2), Image.LANCZOS)
        f['ax_s'] = f['ax'] * scale; f['lift_s'] = f['lift_px'] * scale
        f['top_px'] = f['h'] * scale + f['lift_s']
    allf = wf + af
    fh = int(np.ceil(max(f['top_px'] for f in allf))) + PAD_TOP + PAD_BOT
    max_l = max(f['ax_s'] for f in allf); max_r = max(f['img_s'].width - f['ax_s'] for f in allf)
    half = int(np.ceil(max(max_l, max_r))) + PAD_X
    fw = half * 2

    def pack(frames, kind):
        sheet = Image.new('RGBA', (fw * COLS, fh * ROWS), (0, 0, 0, 0))
        out = []
        for i, f in enumerate(frames):
            r, c = i // COLS, i % COLS
            im2 = f['img_s']; w, h = im2.size
            ox = int(round(c * fw + half - f['ax_s']))
            oy = int(round(r * fh + (fh - PAD_BOT) - h - f['lift_s']))
            sheet.alpha_composite(im2, (ox, oy))
            out.append({'row': r, 'col': c, 'w': w, 'h': h, 'lift': round(float(f['lift_s']), 2)})
        dst = os.path.join(ART, '%s8_%s.webp' % (kind, key))
        sheet.save(dst, 'WEBP', quality=q, method=6)
        return dst, out

    wp, wmeta = pack(wf, 'walk')
    ap, ameta = pack(af, 'atk')
    ch = int(round(maxw * scale))
    meta = {'key': key, 'tier': KEYS[key][1], 'fw': fw, 'fh': fh, 'ch': ch, 'cols': COLS, 'rows': ROWS,
            'wfps': wfps_for(key), 'ahold': hold_for(key),
            'walk': wmeta, 'atk': ameta,
            'kb': [os.path.getsize(wp) // 1024, os.path.getsize(ap) // 1024]}
    if verbose:
        print('%-18s fw=%3d fh=%3d ch=%3d scale=%.3f walk_h=%3d..%3d atk_h=%3d..%3d  %dKB+%dKB' % (
            key, fw, fh, ch, scale, min(whs), max(whs), min(ahs), max(ahs), meta['kb'][0], meta['kb'][1]))
    return meta


def preview(key, dst):
    """디버그용 — 패킹된 walk8/atk8 시트를 어두운 배경 위에 4×2 로 나란히."""
    w = Image.open(os.path.join(ART, 'walk8_%s.webp' % key)); a = Image.open(os.path.join(ART, 'atk8_%s.webp' % key))
    bg = Image.new('RGB', (w.width + a.width + 24, max(w.height, a.height) + 16), (16, 13, 15))
    bg.paste(w, (8, 8), w); bg.paste(a, (w.width + 16, 8), a)
    bg.save(dst)


def main():
    args = sys.argv[1:]
    q = Q
    for a in args:
        if a.startswith('--q='): q = int(a.split('=')[1])
    keys = [a for a in args if not a.startswith('--')] or ORDER
    metas = {}
    mp = os.path.join(ART, 'motion_meta.json')
    if os.path.exists(mp):
        metas = json.load(open(mp))
    for k in keys:
        if not (os.path.exists(os.path.join(RAW, 'walk8_%s.png' % k)) and os.path.exists(os.path.join(RAW, 'atk8_%s.png' % k))):
            print('%-18s SKIP (raw missing)' % k); continue
        try:
            metas[k] = build(k, q)
        except Exception as e:
            print('%-18s FAIL %r' % (k, e))
    json.dump(metas, open(mp, 'w'), indent=1)
    tot = sum(os.path.getsize(p) // 1024 for p in glob.glob(os.path.join(ART, '*.webp')))
    print('total v260 webp %d KB (%d keys)' % (tot, len(metas)))
    if '--preview' in args:
        pv = os.path.join(WS, 'work', 'murim-shots', 'v260', '_pack_preview')
        os.makedirs(pv, exist_ok=True)
        for k in keys:
            if k in metas: preview(k, os.path.join(pv, k + '.png'))
        print('preview ->', pv)


if __name__ == '__main__':
    main()
