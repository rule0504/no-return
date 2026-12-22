#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.3 손 좌표 실측 — 신규 5직업(bloodmoon·ash_keeper·chain_warden·bone_collector·thorn_chainer)
   sheet24 걷기/공격 24프레임 + 변형 공격 시트(atk12_<cls>_<fam>) 12프레임.
   measure_hand_anchor_v251 의 후보/구간 선택 규칙을 그대로 재사용. 결과: art_src/v24/_anchors_v253.json
   오버레이 검수 이미지: shots/_v253_anchor/<key>.png"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_hand_anchor_v251 as V
from measure_hand_anchor import IDLE_Y, IDLE_X

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IDLE_X.update({'bloodmoon': 24, 'ash_keeper': 20, 'chain_warden': 26, 'bone_collector': 23, 'thorn_chainer': 23})
IDLE_Y.update({'bloodmoon': 39, 'ash_keeper': 35, 'chain_warden': 36, 'bone_collector': 25, 'thorn_chainer': 36})

NEW5 = ['bloodmoon', 'ash_keeper', 'chain_warden', 'bone_collector', 'thorn_chainer']
CLASS_FAMILY = {'bloodmoon': 'throw', 'ash_keeper': 'heavy', 'chain_warden': 'heavy', 'bone_collector': 'throw', 'thorn_chainer': 'lash'}
V.ORDER = NEW5
V.NEW5 = NEW5
V.CLASS_FAMILY = CLASS_FAMILY
V.SHOT = os.path.join(BASE, 'shots', '_v253_anchor')
os.makedirs(V.SHOT, exist_ok=True)
V.SEL = {}
_selp = os.path.join(BASE, 'tools', 'anchors_sel_v253.json')
if os.path.exists(_selp):
    try: V.SEL = json.load(open(_selp))
    except Exception as e: print('sel load fail', e)

if __name__ == '__main__':
    res = V.run_measure()
    outp = os.path.join(V.ART, '_anchors_v253.json')
    json.dump(res, open(outp, 'w'), separators=(',', ':'))
    print('wrote', outp)
