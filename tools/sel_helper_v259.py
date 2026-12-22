#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.9 5대 극단 화신 손 좌표 후보 계산 + 미리보기 오버레이 (sheet24 걷기/공격 + 변형 atk12)."""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v24')
SHOT = os.path.join(BASE, 'shots', '_v259_anchor'); os.makedirs(SHOT, exist_ok=True)
CLS = ['ruin_avatar', 'gale_avatar', 'immortal_avatar', 'desire_avatar', 'mind_avatar']
FAM = {'ruin_avatar': 'heavy', 'gale_avatar': 'twin', 'immortal_avatar': 'heavy', 'desire_avatar': 'heavy', 'mind_avatar': 'cast'}
VARS = ['heavy', 'thrust', 'gun', 'cast']
COL = {'h': (255, 60, 60), 'l': (60, 220, 255), 'f': (80, 255, 80), 'B': (255, 80, 255)}

def cands(sheet, f, fw, fh, px):
    x0 = f['col'] * fw + f['x']; y0 = f['row'] * fh + f['y']
    crop = sheet[y0:y0 + f['h'], x0:x0 + f['w']]; a = crop[..., 3]
    ys, xs = np.nonzero(a > 110)
    if len(xs) == 0: return {}
    X = ((f['x'] + xs) - fw / 2.0) * px; Y = ((fh - 2 - (f['y'] + ys))) * px
    def front(lo, hi, ins=3.2):
        m = (Y >= lo) & (Y <= hi)
        if not m.any(): return None
        i = np.argmax(X[m]); return [round(float(X[m][i] - ins), 1), round(float(Y[m][i]), 1)]
    out = {'h': front(26, 38), 'l': front(10, 26), 'f': front(24, 56)}
    m = (Y >= 30)
    if m.any():
        i = np.argmax(Y[m]); out['B'] = [round(float(X[m][i]), 1), round(float(Y[m][i]), 1)]
    return out

def overlay(key, cand_list, js, sheet, kind, rows=2):
    fw, fh, px = js['fw'], js['fh'], js['px96']
    frames = [f for f in js['frames'] if f['kind'] == kind]
    cols = 6; sc = 2.0; W, H = int(fw * sc), int(fh * sc)
    sh = Image.new('RGB', (W * cols, (H + 16) * rows), (40, 40, 48)); d = ImageDraw.Draw(sh)
    for i, f in enumerate(frames):
        cell = sheet[f['row'] * fh:(f['row'] + 1) * fh, f['col'] * fw:(f['col'] + 1) * fw]
        im = Image.fromarray(cell, 'RGBA').resize((W, H), Image.LANCZOS)
        bg = Image.new('RGB', (W, H), (70, 70, 84)); bg.paste(im, (0, 0), im)
        cy = (i // cols) * (H + 16); sh.paste(bg, ((i % cols) * W, cy))
        cs = cand_list[i]
        txt = []
        for k, v in cs.items():
            if v is None: continue
            gx = (i % cols) * W + (fw / 2.0 + v[0] / px) * sc; gy = cy + ((fh - 2) - v[1] / px) * sc
            c = COL[k]; d.ellipse([gx - 4, gy - 4, gx + 4, gy + 4], outline=c, width=2)
            d.text((gx + 5, gy - 6), k, fill=c)
            txt.append('%s[%.0f,%.0f]' % (k, v[0], v[1]))
        d.text(((i % cols) * W + 3, cy + H + 1), '%d ' % (i + 1) + ' '.join(txt), fill=(255, 255, 0))
    sh.save(os.path.join(SHOT, 'cand_' + key + '.png'))

if __name__ == '__main__':
    out = {}
    for cls in CLS:
        sheet = np.asarray(Image.open(os.path.join(ART, 'sheet24_%s.webp' % cls)).convert('RGBA'))
        js = json.load(open(os.path.join(ART, 'sheet24_%s.json' % cls)))
        fw, fh, px = js['fw'], js['fh'], js['px96']
        for kind, key in (('walk', 'sheet24_%s_walk' % cls), ('atk', 'sheet24_%s' % cls)):
            frames = [f for f in js['frames'] if f['kind'] == kind]
            cl = [cands(sheet, f, fw, fh, px) for f in frames]
            out[key] = cl
            overlay(key, cl, js, sheet, kind)
            print(key, json.dumps(cl))
        for fam in VARS:
            if fam == FAM[cls]: continue
            k = 'atk12_%s_%s' % (cls, fam)
            p = os.path.join(ART, k + '.webp')
            if not os.path.exists(p): continue
            sheet = np.asarray(Image.open(p).convert('RGBA'))
            js = json.load(open(os.path.join(ART, k + '.json')))
            fw, fh, px = js['fw'], js['fh'], js['px96']
            frames = [f for f in js['frames'] if f['kind'] == 'atk']
            cl = [cands(sheet, f, fw, fh, px) for f in frames]
            out[k] = cl
            overlay(k, cl, js, sheet, 'atk')
            print(k, json.dumps(cl))
    json.dump(out, open(os.path.join(BASE, 'tools', 'anchors_sel_cands_v259.json'), 'w'), indent=1)
