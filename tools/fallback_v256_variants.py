#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.6 임시 폴백 — VARIANT 시트가 없는 신규 직업(monster_butcher·blood_brawler·mask_duelist,
   blind_iaido 의 thrust·gun·cast)에 대해 sheet24 공격 줄(rows 2-3)을 6×2 atk12_<cls>_<fam> 시트로 복제.
   ※ 정식 AI 변형 시트가 생기면 해당 파일을 덮어쓴다(임시 발행용)."""
import os, sys, json
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V24 = os.path.join(BASE, 'art_src', 'v24')
NEED = {
    'blind_iaido': ['thrust', 'gun', 'cast'],
    'monster_butcher': ['thrust', 'gun', 'cast'],
    'blood_brawler': ['heavy', 'thrust', 'gun', 'cast'],
    'mask_duelist': ['heavy', 'gun', 'cast'],
}


def build(cls, fam):
    out = os.path.join(V24, 'atk12_%s_%s.webp' % (cls, fam))
    if os.path.exists(out):
        print('skip (exists)', os.path.basename(out)); return
    sheet = Image.open(os.path.join(V24, 'sheet24_%s.webp' % cls)).convert('RGBA')
    W, H = sheet.size
    fw, fh = W // 6, H // 4
    sh2 = Image.new('RGBA', (W, fh * 2), (0, 0, 0, 0))
    sh2.paste(sheet.crop((0, fh * 2, W, fh * 4)), (0, 0))
    sh2.save(out, quality=74, method=4)
    js = json.load(open(os.path.join(V24, 'sheet24_%s.json' % cls)))
    frames = []
    for f in js['frames']:
        if f['kind'] == 'atk':
            g = dict(f); g['row'] = f['row'] - 2; frames.append(g)
    json.dump({'fw': fw, 'fh': fh, 'cols': 6, 'rows': 2, 'px96': js.get('px96', 96.0 / fh), 'frames': frames, 'fallback': True},
              open(os.path.join(V24, 'atk12_%s_%s.json' % (cls, fam)), 'w'), separators=(',', ':'))
    print('fallback variant', os.path.basename(out), sh2.size)


if __name__ == '__main__':
    for c, fams in NEED.items():
        for f in fams:
            build(c, f)
