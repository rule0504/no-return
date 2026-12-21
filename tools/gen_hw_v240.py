#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.4.0 신규 무기 9종 '주 손 1개' 일체형 파츠(hw_<type>) 생성 — images CLI(--edit, w_<type> 베이스) → 초록 크로마키 → art_src/v232/hw_<type>.webp.
   · 모든 신규 무기는 한 손 파지(ONE hand only) — 두 번째 손 없음.
   · parry_katana / gatling / chainsaw / horn_cannon / kaleidoscope / leech_hive / jester_scythe / brazier_flail: 손 1개를 자루에 감싸 쥔 파츠.
   · gauntlet: 권갑 자체가 주먹(손) — 추가 손 없이 권갑 파츠를 그대로 hw_gauntlet 으로 사용(손목이 왼쪽).
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))
sys.path.insert(0, os.path.join(BASE, 'tools'))
from gen_hw_v232 import STYLE, IRON_G, LEATH_G, BAND_G, PALE_H, HEAVY_G, ONE, EDIT_TAIL, key_image

SRC231 = os.path.join(BASE, 'art_src', 'v231')
ART = os.path.join(BASE, 'art_src', 'v232')
RAW = os.path.join(BASE, 'art_src', 'v240_raw')
BASED = os.path.join(RAW, 'base')
os.makedirs(BASED, exist_ok=True); os.makedirs(RAW, exist_ok=True)

SPEC = {
 'chainsaw':      (HEAVY_G, "grip the leather-wrapped rear handle of the clockwork chainsaw in a firm firing grip, index finger near the trigger"),
 'horn_cannon':   (PALE_H,  "grip the leather-wrapped stock handle of the screaming horn cannon from below, fingers wrapped tightly around it"),
 'kaleidoscope':  (PALE_H,  "grip the iron rod handle of the kaleidoscope staff firmly with the hand closed around the shaft"),
 'leech_hive':    (BAND_G,  "grip the bone handle of the living leech hive launcher tightly, fingers wrapped around the grip"),
 'jester_scythe': (LEATH_G, "grip the red-and-black wrapped pole of the jester's scythe-halberd tightly, fingers wrapped around the shaft"),
 'brazier_flail': (LEATH_G, "grip the short wooden handle of the brazier flail tightly, fingers wrapped around the grip, a chain ring just in front of the hand"),
 'parry_katana':  (LEATH_G, "grip the black-wrapped hilt of the parry katana tightly, fingers wrapped around the handle just behind the small round guard"),
 'gatling':       (HEAVY_G, "grip the wooden rear handle of the clockwork gatling gun tightly, index finger on the crank trigger area"),
}
ORDER = ['chainsaw', 'horn_cannon', 'kaleidoscope', 'leech_hive', 'jester_scythe', 'brazier_flail', 'parry_katana', 'gatling']

def make_base(name, src_name=None):
    im = Image.open(os.path.join(SRC231, 'w_%s.webp' % (src_name or name))).convert('RGBA')
    w, h = im.size
    sc = 740.0 / float(max(w, h))
    nw, nh = int(round(w * sc)), int(round(h * sc))
    big = im.resize((nw, nh), Image.LANCZOS)
    CW, CH = 1024, 1024
    canvas = Image.new('RGBA', (CW, CH), (0, 255, 0, 255))
    ox = (CW - nw) // 2
    oy = max(40, int(CH * 0.5 - nh * 0.62) - 40)
    # 긴 세로 무기(kaleidoscope 등)는 무기를 살짝 아래-오른쪽으로 둬 손 들어갈 왼쪽/위 여백 확보
    canvas.alpha_composite(big, (ox, oy))
    out = os.path.join(BASED, name + '_base.png')
    canvas.convert('RGB').save(out)
    return out

def process(name, force=False):
    raw = os.path.join(RAW, 'hw_%s_raw.png' % name)
    dst = os.path.join(ART, 'hw_%s.webp' % name)
    if name == 'gauntlet':
        # 권갑은 주먹 자체가 손 — 순수 권갑 파츠를 그대로 1손 파츠로 사용
        im = Image.open(os.path.join(SRC231, 'w_gauntlet.webp')).convert('RGBA')
        im.save(dst, 'WEBP', quality=92, method=6)
        return 'copy gauntlet %s %dKB' % (im.size, os.path.getsize(dst) // 1024)
    if os.path.exists(dst) and not force: return 'cached'
    if not os.path.exists(raw) or force:
        base = make_base(name)
        glove, action = SPEC[name]
        pr = (STYLE + "Edit: add ONE single hand only — " + glove + " — that " + action + ". "
              + "The fingers wrap around and overlap the front of the handle so the weapon is firmly held in the palm. "
              + "There is only ONE hand, NO second hand, NO other arm. "
              + "The hand part is drawn as a cut-out part that ends cleanly at the wrist / short forearm stub, no body. "
              + "The hand is a natural human-proportioned right hand seen from the side, thumb on top toward the weapon's front."
              + EDIT_TAIL)
        r = subprocess.run(['images', pr, '--edit', os.path.relpath(base, WS), '--out', os.path.relpath(raw, WS)], capture_output=True, text=True, timeout=300)
        if not os.path.exists(raw): return 'GENFAIL ' + (r.stdout[-250:] + r.stderr[-250:])
    im = key_image(raw, max_dim=360, q=92)
    if im is None: return 'EMPTY'
    im.save(dst, 'WEBP', quality=92, method=6)
    return '%s %dKB' % (im.size, os.path.getsize(dst) // 1024)

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    force = '--force' in sys.argv
    targets = args or (ORDER + ['gauntlet'])
    def run(n):
        t0 = time.time()
        try: msg = process(n, force)
        except Exception as e: msg = 'ERR %r' % (e,)
        return n, time.time() - t0, msg
    with ThreadPoolExecutor(max_workers=3) as ex:
        for n, dt, msg in [j.result() for j in [ex.submit(run, n) for n in targets]]:
            print('%-14s %5.1fs %s' % (n, dt, msg), flush=True)
