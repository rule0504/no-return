#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.9 실측 메타를 src/data.js 에 반영한다.
  - art_src/v24/hw_meta_v259.json (measure_hw_v259.py 결과) → HAND_WEAPON_SPRITE
  - art_src/v24/_anchors_v259.json (measure_hand_anchor_v259.py 결과) → HAND_ANCHOR · HAND_ANCHOR_FAM
  - tools/v259_weapon_sprite.json (사람이 w_ 스프라이트 실측으로 확정한 WEAPON_SPRITE 메타) → WEAPON_SPRITE
사용법: python3 tools/apply_v259_meta.py
"""
import os, sys, json, re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, 'src', 'data.js')
V24 = os.path.join(BASE, 'art_src', 'v24')
NEW_CLS = ['ruin_avatar', 'gale_avatar', 'immortal_avatar', 'desire_avatar', 'mind_avatar']
NEW_W = ['ruin_maul', 'wind_claws', 'blood_tower_shield', 'avarice_scales', 'halo_wheel']
CLASS_FAMILY = {'ruin_avatar': 'heavy', 'gale_avatar': 'twin', 'immortal_avatar': 'heavy', 'desire_avatar': 'heavy', 'mind_avatar': 'cast'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']


def strip_v259_blocks(s):
    return re.sub(r"\n  /\* v2\.5\.9 실측[^\n]*\*/\n(?:  [^\n]*\n?)*?(?=\n|\};|\}\n)", "\n", s)


def insert_before_end(s, marker_start, marker_end, block):
    """marker_start ~ marker_end 사이(포함)의 마지막 항목 뒤에 block 삽입. block 은 앞에 쉼표 포함 + 줄바꿈 없음."""
    i = s.index(marker_start)
    j = s.index(marker_end, i)
    seg = s[i:j]
    # 이미 v2.5.9 블록이 있으면 제거 후 재삽입
    seg = re.sub(r",\n  /\* v2\.5\.9 [^\n]*\*/.*$", "", seg, flags=re.S)
    seg = seg.rstrip()
    assert seg.endswith('}'), seg[-60:]
    return s[:i] + seg + block + s[j:]


def main():
    s = open(DATA, encoding='utf-8').read()
    _WLEN = {}
    _wsp = os.path.join(BASE, 'tools', 'v259_weapon_sprite.json')
    if os.path.exists(_wsp):
        _WLEN = {t: m['len'] for t, m in json.load(open(_wsp)).items()}

    # ---------- WEAPON_SPRITE ----------
    wsp = os.path.join(BASE, 'tools', 'v259_weapon_sprite.json')
    if os.path.exists(wsp):
        meta = json.load(open(wsp))
        lines = []
        for t in NEW_W:
            m = meta[t]
            lines.append("  %s: { key: 'w_%s', w: %d, h: %d, grip: [%d, %d], grip2: null, len: %d }" % (t, t, m['w'], m['h'], m['grip'][0], m['grip'][1], m['len']))
        blk = ",\n  /* v2.5.9 실측 — w_ 스프라이트 실측 후 w/h/grip/len 확정 */\n" + ",\n".join(lines)
        s = insert_before_end(s, 'const WEAPON_SPRITE = {', '\n};\n\n/* v2.3.2', blk)
        print('WEAPON_SPRITE applied:', len(lines))

    # ---------- HAND_WEAPON_SPRITE ----------
    hwp = os.path.join(V24, 'hw_meta_v259.json')
    if os.path.exists(hwp):
        meta = json.load(open(hwp))
        lines = []
        for t in NEW_W:
            m = meta.get(t)
            if not m: print('hw missing', t); continue
            wlen = int(m['len']) if m.get('len') else _WLEN.get(t, 0)
            lines.append("  %s: { key: 'hw_%s', w: %d, h: %d, grip: [%d, %d], s: %.4f, len: %d, off: [%d, %d] }" % (t, t, m['w'], m['h'], m['grip'][0], m['grip'][1], m['s'], wlen, m['off'][0], m['off'][1]))
        blk = ",\n  /* v2.5.9 실측 — 파츠 실측 후 w/h/grip/s/off 확정 (긴 변 320px) */\n" + ",\n".join(lines)
        s = insert_before_end(s, 'const HAND_WEAPON_SPRITE = {', '\n};\n\n/* v2.3.0 무기 쥔 손 좌표', blk)
        print('HAND_WEAPON_SPRITE applied:', len(lines))

    # ---------- HAND_ANCHOR ----------
    ancp = os.path.join(V24, '_anchors_v259.json')
    if os.path.exists(ancp):
        anc = json.load(open(ancp))['new5']
        lines = []
        for c in NEW_CLS:
            a = anc[c]
            lines.append("  %s: { idle: [%d, %d], w: [[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f]], a: [[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f],[%.1f,%.1f]] }" % (
                (c, int(a['idle'][0]), int(a['idle'][1])) + tuple(v for pt in a['w'] for v in pt) + tuple(v for pt in a['a'] for v in pt)))
        blk = ",\n  /* v2.5.9 5대 극단 화신 — 실측 HAND_ANCHOR */\n" + ",\n".join(lines)
        s = insert_before_end(s, 'const HAND_ANCHOR = {', '};\n/* v2.5.1 전 17직업 무기 계열', blk)
        print('HAND_ANCHOR applied:', len(lines))

        fam = json.load(open(ancp))['fam']
        lines = []
        for c in NEW_CLS:
            fams = [f for f in VARIANT_FAMS if f != CLASS_FAMILY[c]]
            parts = []
            for f in fams:
                arr = fam[c][f]
                parts.append("%s: [%s]" % (f, ",".join("[%.1f,%.1f]" % (p[0], p[1]) for p in arr)))
            lines.append("  %s: { %s }" % (c, ", ".join(parts)))
        blk = ",\n  /* v2.5.9 5대 극단 화신 — 실측 HAND_ANCHOR_FAM */\n" + ",\n".join(lines)
        s = insert_before_end(s, 'const HAND_ANCHOR_FAM = {', '\n};\n\n/* ---------------- v2.3.0 무기 7계열', blk)
        print('HAND_ANCHOR_FAM applied:', len(lines))

    open(DATA, 'w', encoding='utf-8').write(s)
    print('wrote', DATA)

if __name__ == '__main__':
    main()
