#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.7 손 좌표 실측 — 2차 신규 5직업(sulfur_pyro·forbidden_scribe·citadel_arbalist·freischutz·heavy_gunner)
   sheet24 걷기/공격 24프레임 + 변형 공격 시트(atk12_<cls>_<fam>) 12프레임.
   measure_hand_anchor_v251 의 후보/구간 선택 규칙을 그대로 재사용. 결과: art_src/v24/_anchors_v257.json
   오버레이 검수 이미지: shots/_v257_anchor/<key>.png"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_hand_anchor_v251 as V
from measure_hand_anchor import IDLE_Y, IDLE_X

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IDLE_X.update({'sulfur_pyro': 20, 'forbidden_scribe': 13, 'citadel_arbalist': 21, 'freischutz': 16, 'heavy_gunner': 23})
IDLE_Y.update({'sulfur_pyro': 33, 'forbidden_scribe': 27, 'citadel_arbalist': 34, 'freischutz': 31, 'heavy_gunner': 35})

NEW1 = ['sulfur_pyro', 'forbidden_scribe', 'citadel_arbalist', 'freischutz', 'heavy_gunner']
CLASS_FAMILY = {'sulfur_pyro': 'gun', 'forbidden_scribe': 'cast', 'citadel_arbalist': 'gun', 'freischutz': 'gun', 'heavy_gunner': 'gun'}
_HAVE = [c for c in NEW1 if os.path.exists(os.path.join(BASE, 'art_src', 'v24', 'sheet24_%s.webp' % c))]
V.ORDER = _HAVE
V.NEW5 = _HAVE
V.CLASS_FAMILY = {c: CLASS_FAMILY[c] for c in _HAVE}
V.SHOT = os.path.join(BASE, 'shots', '_v257_anchor')
os.makedirs(V.SHOT, exist_ok=True)
V.SEL = {}
_selp = os.path.join(BASE, 'tools', 'anchors_sel_v257.json')
if os.path.exists(_selp):
    try: V.SEL = json.load(open(_selp))
    except Exception as e: print('sel load fail', e)

if __name__ == '__main__':
    res = V.run_measure()
    outp = os.path.join(V.ART, '_anchors_v257.json')
    json.dump(res, open(outp, 'w'), separators=(',', ':'))
    print('wrote', outp)
