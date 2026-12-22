#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.8 아트 생성 — 촉수 2종 · 금서 스프라이트를 `images` CLI 로 뽑고 크로마키 → art_src/v258/*.webp.
시안: work/murim-shots/no_return_tentacles_hq_v2_preview.png
사용법:
  python3 tools/gen_v258_art.py [--force] [job ...]
  python3 tools/gen_v258_art.py --finalize
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))
OUT = os.path.join(WS, 'work', 'murim-shots', 'v258')
RAW = os.path.join(BASE, 'art_src', 'v258_raw')
DST = os.path.join(BASE, 'art_src', 'v258')
os.makedirs(OUT, exist_ok=True); os.makedirs(RAW, exist_ok=True); os.makedirs(DST, exist_ok=True)

GREEN = (" Solid flat pure chroma green background (#00FF00) everywhere, edge to edge, no scenery, no ground, no floor, "
         "no characters, no skeletons, no text, no labels, no borders, no frame, no watermark, "
         "the whole object fully visible and centered with generous green margin around it.")
INK = (" Painterly hand-drawn dark fantasy game VFX sprite, thick bold black ink outline, gritty 2D cel shading with hard shadow "
       "shapes, dark muted gothic palette, detailed worn textures, in the style of Darkest Dungeon.")

SPEC = {
  # ---------------- 심연술사 Q 「심연의 촉수」 ----------------
  'fx_void_rune': dict(max_h=460, q=88, prompt=(
      "Top-down view of a sinister purple eldritch abyss rune magic circle etched into broken cracked stone, glowing deep violet and "
      "bright lilac arcane runes around a jagged circular ring, a dark void eye sigil with radiating cracks in the center, "
      "wisps of dark purple void smoke, perfectly circular, centered, symmetrical." + INK + GREEN)),
  'fx_void_tentacles': dict(max_h=640, q=90, prompt=(
      "A cluster of writhing abyssal void tentacles erupting upward out of a dark purple abyss, seven thick black-and-violet eldritch "
      "tentacles curling and twisting in different directions with prominent rows of pale lavender suckers on their undersides, "
      "glistening dark violet slime, purple void mist and tiny purple embers, seen from a slight top-down three-quarter game view, "
      "wide fan-like spread, no ground plane." + INK + GREEN)),
  # ---------------- 금서 서기관 Q 「금서 해방 · 심연 촉수」 ----------------
  'fx_grimoire_tome': dict(max_h=560, q=90, prompt=(
      "A massive ancient open forbidden grimoire floating in the air, facing the viewer: heavy dark blood-stained leather cover bound "
      "with thick rusted iron chains and an old padlock, thick yellowed blood-stained parchment pages covered in glowing crimson "
      "forbidden runes and frantic ink scribbles, a glowing red rune sigil burned into the pages, a few torn parchment pages "
      "fluttering around it, crimson magical embers rising from the open book, wide horizontal spread." + INK + GREEN)),
  'fx_crimson_rune': dict(max_h=460, q=88, prompt=(
      "Top-down view of a circular blood-red occult eldritch magic circle drawn on the ground: jagged crimson runes around a ring "
      "of long blood-red demonic thorn spikes pointing outward, a pool of dark blood in the center with a glowing red sigil, "
      "blood splatters and droplets around, perfectly circular, centered, symmetrical." + INK + GREEN)),
  'fx_crimson_tentacles': dict(max_h=640, q=90, recolor='crimson', prompt=(
      "A cluster of thorny crimson-and-black eldritch tentacles bursting upward out of a dark pool of blood, seven thick blood-red "
      "tentacles covered in jagged black thorny spikes and barbs, curling and twisting in different directions, dripping dark blood, "
      "red fleshy ridges, crimson energy wisps, seen from a slight top-down three-quarter game view, wide fan-like spread, no ground plane."
      + INK + GREEN)),
}

def raw_path(k): return os.path.join(RAW, k + '_raw.png')

def run(job, force=False):
    key = job
    dst = raw_path(key)
    if os.path.exists(dst) and not force: return 'skip'
    pr = SPEC[key]['prompt']
    cmd = ['images', pr, '--out', os.path.relpath(dst, WS)]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=WS, timeout=290)
    if not os.path.exists(dst):
        return 'FAIL %.0fs %s' % (time.time() - t0, (r.stdout[-200:] + r.stderr[-200:]))
    try:
        Image.open(dst).verify()
    except Exception as e:
        os.remove(dst); return 'BADPNG %r' % (e,)
    return 'ok %.0fs %dKB' % (time.time() - t0, os.path.getsize(dst) // 1024)

def key_image(path, max_h, recolor=None):
    """chroma green → transparent RGBA, crop bbox, resize long edge."""
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(r, b); gr = g - mx
    # v2.5.8 — 초록 크로마 잔색(연기·화염 혼색)까지 제거하는 강한 디스필
    k = np.clip((gr - 4.0) / 28.0, 0.0, 1.0)
    alpha = 1.0 - k
    g2 = np.where(gr > 0, np.minimum(g, mx + 2.0), g)
    if recolor == 'crimson':
        # 진홍 촉수 — 초록 배경에 섞인 붉은 화염 꼬리를 황록색 대신 붉은 주황으로 복원
        bad = (k > 0.02) & (g > b)
        g2 = np.where(bad, np.minimum(g2, b + (r - b) * 0.30), g2)
        r = np.where(bad, np.minimum(255.0, r * 1.08 + 8.0), r)
    out = Image.fromarray(np.dstack([r, g2, b, alpha * 255.0]).astype(np.uint8), 'RGBA')
    bbox = out.getbbox()
    if not bbox: return None
    x0, y0, x1, y1 = bbox; pad = 6
    out = out.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))
    w, h = out.size
    sc = min(1.0, max_h / float(h))
    if sc < 1.0:
        out = out.convert('RGBa').resize((max(1, int(round(w * sc))), max_h), Image.LANCZOS).convert('RGBA')
    return out

def finalize():
    for k, sp in SPEC.items():
        p = raw_path(k)
        if not os.path.exists(p): print('missing raw', k); continue
        im = key_image(p, sp['max_h'], sp.get('recolor'))
        if im is None: print('EMPTY', k); continue
        im.save(os.path.join(DST, k + '.webp'), 'WEBP', quality=sp['q'], method=6)
        # preview on dark bg for inspection
        bg = Image.new('RGBA', (im.width + 40, im.height + 40), (24, 20, 26, 255))
        bg.alpha_composite(im, (20, 20))
        bg.convert('RGB').save(os.path.join(OUT, k + '_keyed_preview.png'))
        print('keyed', k, im.size, os.path.getsize(os.path.join(DST, k + '.webp')) // 1024, 'KB')

if __name__ == '__main__':
    if '--finalize' in sys.argv:
        finalize(); sys.exit(0)
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    force = '--force' in sys.argv
    jobs = args or list(SPEC.keys())
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [(j, ex.submit(run, j, force)) for j in jobs]
        for j, f in futs:
            print('%-22s %s' % (j, f.result()), flush=True)
