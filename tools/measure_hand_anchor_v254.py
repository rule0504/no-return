#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.4 손 좌표 실측 — 신규 23번째 직업 cursed_tailor(저주 재단사)
   sheet24 걷기/공격 24프레임 + 변형 공격 시트(atk12_cursed_tailor_<fam>) 12프레임 (heavy 자기 계열 제외 thrust·gun·cast).
   measure_hand_anchor_v251 의 후보/구간 선택 규칙을 그대로 재사용. 결과: art_src/v24/_anchors_v254.json
   오버레이 검수 이미지: shots/_v254_anchor/<key>.png"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_hand_anchor_v251 as V
from measure_hand_anchor import IDLE_Y, IDLE_X

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IDLE_X.update({'cursed_tailor': 12})
IDLE_Y.update({'cursed_tailor': 31})

NEW1 = ['cursed_tailor']
CLASS_FAMILY = {'cursed_tailor': 'heavy'}
V.ORDER = NEW1
V.NEW5 = NEW1
V.CLASS_FAMILY = CLASS_FAMILY
V.SHOT = os.path.join(BASE, 'shots', '_v254_anchor')
os.makedirs(V.SHOT, exist_ok=True)
V.SEL = {}
_selp = os.path.join(BASE, 'tools', 'anchors_sel_v254.json')
if os.path.exists(_selp):
    try: V.SEL = json.load(open(_selp))
    except Exception as e: print('sel load fail', e)

if __name__ == '__main__':
    res = V.run_measure()
    outp = os.path.join(V.ART, '_anchors_v254.json')
    json.dump(res, open(outp, 'w'), separators=(',', ':'))
    print('wrote', outp)
