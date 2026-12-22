#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.9 손 좌표 실측 — 5대 극단 화신(ruin_avatar·gale_avatar·immortal_avatar·desire_avatar·mind_avatar)
   sheet24 걷기/공격 24프레임 + 변형 공격 시트(atk12_<cls>_<fam>) 12프레임.
   measure_hand_anchor_v251 의 후보/구간 선택 규칙을 그대로 재사용. 결과: art_src/v24/_anchors_v259.json
   오버레이 검수 이미지: shots/_v259_anchor/<key>.png"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_hand_anchor_v251 as V
from measure_hand_anchor import IDLE_Y, IDLE_X

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IDLE_X.update({'ruin_avatar': 26, 'gale_avatar': 24, 'immortal_avatar': 24, 'desire_avatar': 23, 'mind_avatar': 15})
IDLE_Y.update({'ruin_avatar': 30, 'gale_avatar': 35, 'immortal_avatar': 34, 'desire_avatar': 31, 'mind_avatar': 35})

NEW1 = ['ruin_avatar', 'gale_avatar', 'immortal_avatar', 'desire_avatar', 'mind_avatar']
CLASS_FAMILY = {'ruin_avatar': 'heavy', 'gale_avatar': 'twin', 'immortal_avatar': 'heavy', 'desire_avatar': 'heavy', 'mind_avatar': 'cast'}
_HAVE = [c for c in NEW1 if os.path.exists(os.path.join(BASE, 'art_src', 'v24', 'sheet24_%s.webp' % c))]
V.ORDER = _HAVE
V.NEW5 = _HAVE
V.CLASS_FAMILY = {c: CLASS_FAMILY[c] for c in _HAVE}
V.SHOT = os.path.join(BASE, 'shots', '_v259_anchor')
os.makedirs(V.SHOT, exist_ok=True)
V.SEL = {}
_selp = os.path.join(BASE, 'tools', 'anchors_sel_v259.json')
if os.path.exists(_selp):
    try: V.SEL = json.load(open(_selp))
    except Exception as e: print('sel load fail', e)

if __name__ == '__main__':
    res = V.run_measure()
    outp = os.path.join(V.ART, '_anchors_v259.json')
    json.dump(res, open(outp, 'w'), separators=(',', ':'))
    print('wrote', outp)
