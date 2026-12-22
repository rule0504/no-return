#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.6 손 좌표 실측 — 신규 6직업(blood_knight·horn_halberdier·blind_iaido·monster_butcher·blood_brawler·mask_duelist)
   sheet24 걷기/공격 24프레임 + 변형 공격 시트(atk12_<cls>_<fam>) 12프레임 (heavy 자기 계열 제외 thrust·gun·cast).
   measure_hand_anchor_v251 의 후보/구간 선택 규칙을 그대로 재사용. 결과: art_src/v24/_anchors_v256.json
   오버레이 검수 이미지: shots/_v256_anchor/<key>.png"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_hand_anchor_v251 as V
from measure_hand_anchor import IDLE_Y, IDLE_X

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IDLE_X.update({'blood_knight': 14, 'horn_halberdier': 16, 'blind_iaido': 14, 'monster_butcher': 14, 'blood_brawler': 16, 'mask_duelist': 14})
IDLE_Y.update({'blood_knight': 33, 'horn_halberdier': 33, 'blind_iaido': 32, 'monster_butcher': 32, 'blood_brawler': 34, 'mask_duelist': 32})

NEW1 = ['blood_knight', 'horn_halberdier', 'blind_iaido', 'monster_butcher', 'blood_brawler', 'mask_duelist']
CLASS_FAMILY = {'blood_knight': 'thrust', 'horn_halberdier': 'heavy', 'blind_iaido': 'lash', 'monster_butcher': 'heavy', 'blood_brawler': 'twin', 'mask_duelist': 'thrust'}
_HAVE = [c for c in NEW1 if os.path.exists(os.path.join(BASE, 'art_src', 'v24', 'sheet24_%s.webp' % c))]
V.ORDER = _HAVE
V.NEW5 = _HAVE
V.CLASS_FAMILY = {c: CLASS_FAMILY[c] for c in _HAVE}
V.SHOT = os.path.join(BASE, 'shots', '_v256_anchor')
os.makedirs(V.SHOT, exist_ok=True)
V.SEL = {}
_selp = os.path.join(BASE, 'tools', 'anchors_sel_v256.json')
if os.path.exists(_selp):
    try: V.SEL = json.load(open(_selp))
    except Exception as e: print('sel load fail', e)

if __name__ == '__main__':
    res = V.run_measure()
    outp = os.path.join(V.ART, '_anchors_v256.json')
    json.dump(res, open(outp, 'w'), separators=(',', ':'))
    print('wrote', outp)
