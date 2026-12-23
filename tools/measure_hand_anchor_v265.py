#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6.5 손 좌표 실측 — 탈영한 성벽 궁수(longbow_archer)
   sheet24 걷기/공격 24프레임 + 변형 공격 시트(atk12_<cls>_<fam>) 12프레임.
   measure_hand_anchor_v251 의 후보/구간 선택 규칙을 그대로 재사용. 결과: art_src/v24/_anchors_v265.json
   오버레이 검수 이미지: shots/_v264_anchor/<key>.png"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_hand_anchor_v251 as V
from measure_hand_anchor import IDLE_Y, IDLE_X

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IDLE_X.update({'longbow_archer': 21})
IDLE_Y.update({'longbow_archer': 30})

NEW1 = ['longbow_archer']
CLASS_FAMILY = {'longbow_archer': 'gun'}
_HAVE = [c for c in NEW1 if os.path.exists(os.path.join(BASE, 'art_src', 'v24', 'sheet24_%s.webp' % c))]
V.ORDER = _HAVE
V.NEW5 = _HAVE
V.CLASS_FAMILY = {c: CLASS_FAMILY[c] for c in _HAVE}
V.SHOT = os.path.join(BASE, 'shots', '_v265_anchor')
os.makedirs(V.SHOT, exist_ok=True)
V.SEL = {}
_selp = os.path.join(BASE, 'tools', 'anchors_sel_v265.json')
if os.path.exists(_selp):
    try: V.SEL = json.load(open(_selp))
    except Exception as e: print('sel load fail', e)

if __name__ == '__main__':
    res = V.run_measure()
    outp = os.path.join(V.ART, '_anchors_v265.json')
    json.dump(res, open(outp, 'w'), separators=(',', ':'))
    print('wrote', outp)
