#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6.4 손 좌표 실측 — 불탄 대장간 견습공(burnt_blacksmith) · 성당 시계탑 시계지기(clock_keeper)
   sheet24 걷기/공격 24프레임 + 변형 공격 시트(atk12_<cls>_<fam>) 12프레임.
   measure_hand_anchor_v251 의 후보/구간 선택 규칙을 그대로 재사용. 결과: art_src/v24/_anchors_v264.json
   오버레이 검수 이미지: shots/_v264_anchor/<key>.png"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_hand_anchor_v251 as V
from measure_hand_anchor import IDLE_Y, IDLE_X

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IDLE_X.update({'burnt_blacksmith': 21, 'clock_keeper': 16})
IDLE_Y.update({'burnt_blacksmith': 30, 'clock_keeper': 32})

NEW1 = ['burnt_blacksmith', 'clock_keeper']
CLASS_FAMILY = {'burnt_blacksmith': 'heavy', 'clock_keeper': 'thrust'}
_HAVE = [c for c in NEW1 if os.path.exists(os.path.join(BASE, 'art_src', 'v24', 'sheet24_%s.webp' % c))]
V.ORDER = _HAVE
V.NEW5 = _HAVE
V.CLASS_FAMILY = {c: CLASS_FAMILY[c] for c in _HAVE}
V.SHOT = os.path.join(BASE, 'shots', '_v264_anchor')
os.makedirs(V.SHOT, exist_ok=True)
V.SEL = {}
_selp = os.path.join(BASE, 'tools', 'anchors_sel_v264.json')
if os.path.exists(_selp):
    try: V.SEL = json.load(open(_selp))
    except Exception as e: print('sel load fail', e)

if __name__ == '__main__':
    res = V.run_measure()
    outp = os.path.join(V.ART, '_anchors_v264.json')
    json.dump(res, open(outp, 'w'), separators=(',', ':'))
    print('wrote', outp)
