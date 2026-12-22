#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.1 손 좌표 실측 — 전 17직업 변형 공격 시트(atk12_<cls>_<fam>) 12프레임 + 신규 5직업 sheet24 걷기/공격.
   measure_hand_anchor.py 의 anchor_for_frame 규칙(팔 높이 밴드의 가장 앞쪽 돌출부)을 그대로 쓰되,
   계열별 수동 보정(OVR)을 적용한다. 결과: art_src/v24/_anchors_v251.json
   오버레이 검수 이미지: shots/_v251_anchor/<key>.png (12프레임 + 빨간 점 = 손 좌표)
"""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure_hand_anchor import anchor_for_frame, IDLE_Y, IDLE_X, ORDER, EXEC_FAM

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v24')
SHOT = os.path.join(BASE, 'shots', '_v251_anchor')
os.makedirs(SHOT, exist_ok=True)
CLASS_FAMILY = {'exec':'heavy','powder':'gun','flag':'lash','plague':'throw','abyss':'cast','grave':'twin','wraith':'gun',
                'inq':'thrust','iron':'heavy','fortune':'cast','hound':'thrust','bank':'heavy',
                'tormentor':'gun','violinist':'gun','mirror_witch':'cast','leech_host':'gun','jester':'lash'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']
NEW5 = ['tormentor', 'violinist', 'mirror_witch', 'leech_host', 'jester']

SEL = {}
_selp = os.path.join(BASE, 'tools', 'anchors_sel_v251.json')
if os.path.exists(_selp):
    try: SEL = json.load(open(_selp))
    except Exception as e: print('sel load fail', e)

# 계열·프레임별 수동 보정: OVR[(cls,fam)][idx] = [x96, y96]  (없으면 자동)
OVR = {}
# 신규 5직업 sheet24 수동 보정: NEW_OVR[cls]['w'|'a'][idx] = [x96,y96]
NEW_OVR = {}

# ---- v2.5.1 후보 기반 손 좌표 선택 ----------------------------------------------------
# 자동 규칙(anchor_for_frame)은 '팔 높이 밴드의 가장 앞쪽 돌출부'만 봐서 머리 위로 든 손·쌍수·후광/모자에 취약하다.
# 그래서 매 프레임 후보 6종(A 밴드앞·F 중단앞·L 하단앞·M 허리앞·H 상단앞·B 최상단)을 계산하고,
# 계열·프레임 구간별 기본 선택(zone) + sel.json 수동 선택([x,y] 또는 후보 문자)을 적용한다.
INSET = 3.6
def _cands(sheet, f, fw, fh, px96):
    x0 = f['col'] * fw + f['x']; y0 = f['row'] * fh + f['y']
    crop = sheet[y0:y0 + f['h'], x0:x0 + f['w']]; a = crop[..., 3]; h, w = a.shape
    ys, xs = np.nonzero(a > 110)
    if len(xs) == 0: return {}
    X = ((f['x'] + xs) - fw / 2.0) * px96; Y = ((fh - 2 - (f['y'] + ys))) * px96
    out = {}
    def front(mask):
        if not mask.any(): return None
        i = np.argmax(X[mask]); return [round(float(X[mask][i] - INSET), 1), round(float(Y[mask][i]), 1)]
    def top(mask):
        if not mask.any(): return None
        i = np.argmax(Y[mask]); return [round(float(X[mask][i]), 1), round(float(Y[mask][i] - 5.0), 1)]
    out['A'] = front((Y >= 10.5) & (Y <= 84))
    out['F'] = front((Y >= 26) & (Y <= 56))
    out['L'] = front((Y >= 7) & (Y < 30))
    out['M'] = front((Y >= 28) & (Y < 52))
    out['H'] = front((Y >= 50) & (Y <= 96))
    out['B'] = top((Y >= 30) & (Y <= 96))
    return out

# 계열·프레임 기본 선택 구간 (12프레임: 0..11)
ZONE = {
  'heavy':  ['mid', 'mid', 'high', 'high', 'high', 'low', 'low', 'low', 'mid', 'mid', 'mid', 'mid'],
  'thrust': ['mid', 'mid', 'front', 'front', 'front', 'front', 'front', 'front', 'mid', 'mid', 'mid', 'mid'],
  'cast':   ['mid', 'mid', 'mid', 'high', 'mid', 'front', 'front', 'front', 'front', 'mid', 'mid', 'mid'],
  'gun':    ['mid', 'A', 'A', 'A', 'A', 'A', 'A', 'A', 'A', 'A', 'A', 'mid'],
  'walk':   ['auto'] * 12,
  's24atk': ['auto'] * 12,
}
HALO_CLS = ('flag', 'inq')     # 머리 위 후광·관이 최상단(B)을 차지하는 직업

def pick_anchor(cands, zone, cls):
    def get(k):
        v = cands.get(k); return v
    if zone == 'high':
        if cls in HALO_CLS:
            return get('H') or get('B') or get('A')
        return get('B') or get('H') or get('A')
    if zone == 'low': return get('L') or get('M') or get('A')
    if zone == 'mid': return get('M') or get('L') or get('A')
    if zone == 'front': return get('F') or get('A')
    if zone == 'A': return get('A')
    return get('A')

def measure_atk_sheet(key, cls, zone_key):
    sheet = np.asarray(Image.open(os.path.join(ART, key + '.webp')).convert('RGBA'))
    js = json.load(open(os.path.join(ART, key + '.json')))
    fw, fh, px96 = js['fw'], js['fh'], js['px96']
    zones = ZONE[zone_key]
    out = []
    for i, f in enumerate(js['frames']):
        cs = _cands(sheet, f, fw, fh, px96)
        out.append(pick_anchor(cs, zones[i], cls) or anchor_for_frame(sheet, f, fw, fh, px96, (IDLE_Y_CUR, IDLE_X_CUR)))
    return out, js, sheet

def overlay(key, anchors, js, sheet, kind='atk'):
    """12프레임 + 빨간 점(손 좌표) + 좌표 라벨."""
    fw, fh, px96 = js['fw'], js['fh'], js['px96']
    frames = [f for f in js['frames'] if f['kind'] == kind]
    cols, rows = 6, 2
    sc = 2.0
    W, H = int(fw * sc), int(fh * sc)
    sh = Image.new('RGB', (W * cols, (H + 14) * rows), (40, 40, 48))
    d = ImageDraw.Draw(sh)
    for i, f in enumerate(frames):
        cell = sheet[f['row'] * fh:(f['row'] + 1) * fh, f['col'] * fw:(f['col'] + 1) * fw]
        im = Image.fromarray(cell, 'RGBA').resize((W, H), Image.LANCZOS)
        bg = Image.new('RGB', (W, H), (70, 70, 84)); bg.paste(im, (0, 0), im)
        cy = (i // cols) * (H + 14)
        sh.paste(bg, ((i % cols) * W, cy))
        # 손 좌표 → 셀 픽셀: px = fw/2 + x96/px96 ; py = (fh - 2) - y96/px96
        ax, ay = anchors[i]
        px = (fw / 2.0 + ax / px96) * sc
        py = ((fh - 2) - ay / px96) * sc
        gx = (i % cols) * W + px; gy = cy + py
        d.ellipse([gx - 4, gy - 4, gx + 4, gy + 4], outline=(255, 40, 40), width=2)
        d.line([gx - 8, gy, gx + 8, gy], fill=(255, 40, 40), width=1)
        d.line([gx, gy - 8, gx, gy + 8], fill=(255, 40, 40), width=1)
        d.text(((i % cols) * W + 4, cy + H), '%d [%.0f,%.0f]' % (i + 1, ax, ay), fill=(255, 255, 0))
    sh.save(os.path.join(SHOT, key + '.png'))

def run_measure(only=None):
    global IDLE_Y_CUR, IDLE_X_CUR
    res = {'new5': {}, 'fam': {}}
    for cls in ORDER:
        IDLE_Y_CUR, IDLE_X_CUR = IDLE_Y[cls], IDLE_X[cls]
        if cls in NEW5:
            # 신규 5직업 sheet24 — 걷기·공격 24프레임 재실측 (푸펫 → AI 시트 교체)
            sheet = np.asarray(Image.open(os.path.join(ART, 'sheet24_%s.webp' % cls)).convert('RGBA'))
            js = json.load(open(os.path.join(ART, 'sheet24_%s.json' % cls)))
            fw, fh, px96 = js['fw'], js['fh'], js['px96']
            out = {'w': [], 'a': []}
            sel_a = SEL.get('sheet24_' + cls); sel_w = SEL.get('sheet24_%s_walk' % cls)
            ia = iw = 0
            for f in js['frames']:
                if f['kind'] == 'idle': continue
                kk = 'w' if f['kind'] == 'walk' else 'a'
                v = pick_anchor(_cands(sheet, f, fw, fh, px96), 'auto', cls) or anchor_for_frame(sheet, f, fw, fh, px96, (IDLE_Y[cls], IDLE_X[cls]))
                sl = (sel_w[iw] if (kk == 'w' and sel_w) else (sel_a[ia] if (kk == 'a' and sel_a) else None))
                if kk == 'w': iw += 1
                else: ia += 1
                if sl is not None:
                    if isinstance(sl, str):
                        cs = _cands(sheet, f, fw, fh, px96)
                        if cs.get(sl): v = cs[sl]
                    else: v = [float(sl[0]), float(sl[1])]
                out[kk].append(v)
            for i, p in NEW_OVR.get(cls, {}).get('w', {}).items(): out['w'][i] = [float(p[0]), float(p[1])]
            for i, p in NEW_OVR.get(cls, {}).get('a', {}).items(): out['a'][i] = [float(p[0]), float(p[1])]
            res['new5'][cls] = {'idle': [IDLE_X[cls], IDLE_Y[cls]], 'w': out['w'], 'a': out['a']}
            overlay('sheet24_' + cls, out['a'], js, sheet, 'atk')
            overlay('sheet24_%s_walk' % cls, out['w'], js, sheet, 'walk')
        for fam in VARIANT_FAMS:
            if fam == CLASS_FAMILY[cls]: continue
            if cls == 'exec' and fam in EXEC_FAM: continue    # 기존 exec 4종은 HAND_ANCHOR_FAM 유지
            key = 'atk12_%s_%s' % (cls, fam)
            if not os.path.exists(os.path.join(ART, key + '.webp')): continue
            if only and key not in only: continue
            anchors, js, sheet = measure_atk_sheet(key, cls, fam)
            selj = SEL.get(key)
            if selj:
                sheet_arr = np.asarray(Image.open(os.path.join(ART, key + '.webp')).convert('RGBA'))
                frames = [f for f in js['frames'] if f['kind'] == 'atk']
                for i, sv in enumerate(selj):
                    if sv is None: continue
                    if isinstance(sv, str):
                        cs = _cands(sheet_arr, frames[i], js['fw'], js['fh'], js['px96'])
                        if cs.get(sv): anchors[i] = cs[sv]
                    else: anchors[i] = [float(sv[0]), float(sv[1])]
            for i, p in OVR.get((cls, fam), {}).items(): anchors[i] = [float(p[0]), float(p[1])]
            res['fam'].setdefault(cls, {})[fam] = anchors
            overlay(key, anchors, js, sheet, 'atk')
            print('%-30s' % key, ''.join('[%.0f,%.0f]' % (a[0], a[1]) for a in anchors), flush=True)
    return res

if __name__ == '__main__':
    only = set(sys.argv[1:]) or None
    res = run_measure(only)
    outp = os.path.join(ART, '_anchors_v251.json')
    if only and os.path.exists(outp):
        old = json.load(open(outp)); old['fam'].update(res['fam']); old['new5'].update(res['new5']); res = old
    json.dump(res, open(outp, 'w'), separators=(',', ':'))
    print('wrote', outp)
