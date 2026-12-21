#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.4.0 신규 공용 이색 무기 9종 순수 스프라이트 생성 — images CLI → 크로마키 → art_src/v231/w_<type>.webp (긴 변 320px)."""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))
sys.path.insert(0, os.path.join(BASE, 'tools'))
from gen_weapons_v231 import key_image, STYLE, GREEN, SIDE

ART = os.path.join(BASE, 'art_src', 'v231')
RAW = os.path.join(BASE, 'art_src', 'v240_raw')
os.makedirs(RAW, exist_ok=True)

SPEC = {
 'chainsaw': "A brutal clockwork chainsaw, leather-wrapped handle grip and brass gear housing with a winding key and small steam pipe on the LEFT, long serrated steel chain blade in an iron guide bar pointing to the RIGHT, rusted brass gears, dried blood and oil stains on the teeth." + SIDE,
 'horn_cannon': "A screaming horn cannon arm-cannon, bone-wrapped stock and leather grip on the LEFT, a huge flaring brass and bone horn barrel like a war trumpet horn opening wide to the RIGHT, glowing crimson sonic rings and red vibration glow inside the horn mouth, dried blood." + SIDE,
 'kaleidoscope': "A refraction kaleidoscope arcane staff, iron rod handle with a pointed pommel on the LEFT, ornate round brass prism lens head in the center with glowing red and cyan light beams radiating outward and floating sharp glass shards around it, the lens pointing to the RIGHT, blood-red crystal core." + SIDE,
 'leech_hive': "A grotesque living leech hive launcher, bone handle grip on the LEFT, bulbous ribbed crimson flesh cannon body with iron straps, glass blood vials and several writhing red leeches and fleshy feeding tubes pointing to the RIGHT, dripping dark blood, wet organic texture." + SIDE,
 'jester_scythe': "A mad jester's acrobatic scythe-halberd, long crooked iron-bound pole with a red-and-black wrapped grip and small brass jester bells on the LEFT, an exaggerated sweeping crescent scythe blade with a hooked tip and a tarnished bell at the end on the RIGHT, red and pale steel with bloodstains." + SIDE,
 'gauntlet': "A single blood-stained spiked iron knuckle gauntlet forged into a clenched fist, worn leather straps and brown cloth wraps around the wrist on the LEFT, riveted iron plates with long sharp spikes on the knuckles pointing to the RIGHT, dried blood dripping, empty without a hand." + SIDE,
 'brazier_flail': "A chained torture brazier flail, short leather-wrapped wooden handle grip with an iron ring on the LEFT, a heavy iron chain curving to a large spiked iron cage brazier ball on the RIGHT, glowing burning orange coals and small flames inside the spiked cage, embers and smoke." + SIDE,
 'parry_katana': "A slender curved parry katana sword, long black-wrapped hilt with a small round iron guard and a worn red cord tassel on the LEFT, long slightly curved single-edged blood-stained steel blade with a sharp glinting edge pointing to the RIGHT." + SIDE,
 'gatling': "A clockwork gatling gun, wooden rear grip with a brass hand crank and gear housing on the LEFT, heavy riveted brass-and-iron rotating drum body with exposed clockwork gears, a cluster of six long rotating gun barrels pointing to the RIGHT, hanging ammo belt and a wisp of smoke." + SIDE,
}
ORDER = list(SPEC.keys())

def process(name, force=False):
    raw = os.path.join(RAW, 'w_%s_raw.png' % name)
    dst = os.path.join(ART, 'w_%s.webp' % name)
    if os.path.exists(dst) and not force: return 'cached'
    if not os.path.exists(raw) or force:
        r = subprocess.run(['images', SPEC[name] + STYLE + GREEN, '--out', os.path.relpath(raw, WS)], capture_output=True, text=True, timeout=300)
        if not os.path.exists(raw): return 'GENFAIL ' + (r.stdout[-200:] + r.stderr[-200:])
    im = key_image(raw)
    if im is None: return 'EMPTY'
    im.save(dst, 'WEBP', quality=88, method=6)
    return '%s %dKB' % (im.size, os.path.getsize(dst) // 1024)

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    force = '--force' in sys.argv
    targets = args or ORDER
    def run(n):
        t0 = time.time()
        try: msg = process(n, force)
        except Exception as e: msg = 'ERR %r' % (e,)
        return n, time.time() - t0, msg
    with ThreadPoolExecutor(max_workers=3) as ex:
        for n, dt, msg in [j.result() for j in [ex.submit(run, n) for n in targets]]:
            print('%-14s %5.1fs %s' % (n, dt, msg), flush=True)
