#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.1 패커 — work/murim-shots/v251/ 의 크로마키 6×2 시트를 아트 에셋으로 정리한다.
  1) 변형 공격 시트 atk12_<cls>_<fam>.png → art_src/v24/atk12_<cls>_<fam>.webp(+.json, 6×2)
     · 클래스별 sheet24_<cls>.json 의 scale 을 그대로 써서 몸 크기·셀 좌표계를 기존 시트와 일치시킨다.
  2) 신규 5직업 walk12_<cls>.png + atk12_<cls>.png → art_src/v24/sheet24_<cls>.webp(+.json, 6×4)
  3) 신규 9무기 hw_<type>_raw.png → art_src/v232/hw_<type>.webp (긴 변 320px, 초록 크로마키)
사용법: python3 tools/gen_atk12_v251.py [--q=80] [atk|new5|hw|all ...]
"""
import os, sys, json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_sheets_v24 import key_sheet, split_frames, align_and_pack, STAND_H, CELL_FH_REF, PAD_TOP, PAD_BOT, PAD_X, LIFT_TH

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v24')
RAW = os.path.join(BASE, 'art_src', 'v24', '..', '..', '..', 'murim-shots', 'v251')
RAW = os.path.normpath(os.path.join(BASE, '..', 'murim-shots', 'v251'))
V232 = os.path.join(BASE, 'art_src', 'v232')
CLASS_FAMILY = {'exec':'heavy','powder':'gun','flag':'lash','plague':'throw','abyss':'cast','grave':'twin','wraith':'gun',
                'inq':'thrust','iron':'heavy','fortune':'cast','hound':'thrust','bank':'heavy',
                'tormentor':'gun','violinist':'gun','mirror_witch':'cast','leech_host':'gun','jester':'lash'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']
NEW5 = ['tormentor', 'violinist', 'mirror_witch', 'leech_host', 'jester']
HW9 = ['chainsaw', 'horn_cannon', 'kaleidoscope', 'leech_hive', 'jester_scythe', 'gauntlet', 'brazier_flail', 'parry_katana', 'gatling']
Q = 80


def prep_frames(raw_path):
    af = split_frames(key_sheet(raw_path), 'atk')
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


def build_new5(cls, q=88):
    wp = os.path.join(RAW, 'walk12_%s.png' % cls); ap = os.path.join(RAW, 'atk12_%s.png' % cls)
    if not (os.path.exists(wp) and os.path.exists(ap)): return 'no raw'
    wf = split_frames(key_sheet(wp), 'walk'); af = split_frames(key_sheet(ap), 'atk')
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
    parts = args or ['atk', 'new5', 'hw']
    if 'atk' in parts or 'all' in parts:
        for cls in CLASS_FAMILY:
            if cls == 'exec': continue
            for fam in VARIANT_FAMS:
                if fam == CLASS_FAMILY[cls]: continue
                try: msg = build_variant(cls, fam, Q)
                except Exception as e: msg = 'ERR %r' % (e,)
                print('atk  %-13s %-6s %s' % (cls, fam, msg), flush=True)
    if 'new5' in parts or 'all' in parts:
        for cls in NEW5:
            try: msg = build_new5(cls)
            except Exception as e: msg = 'ERR %r' % (e,)
            print('new5 %-13s %s' % (cls, msg), flush=True)
    if 'hw' in parts or 'all' in parts:
        for wt in HW9:
            try: msg = build_hw(wt)
            except Exception as e: msg = 'ERR %r' % (e,)
            print('hw   %-13s %s' % (wt, msg), flush=True)
