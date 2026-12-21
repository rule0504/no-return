#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.4.0 신규 5직업 로비 초상화(빈손 idle) 생성 — images CLI → 크로마키 → art_src/<cls>.webp (긴 변 560px)."""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))
RAW = os.path.join(BASE, 'art_src', 'v240_raw')
os.makedirs(RAW, exist_ok=True)

STYLE = (" Dark fantasy game character portrait in the style of Darkest Dungeon, cute chibi 2.5-head-tall stocky proportions, "
         "thick bold black ink outline, painterly dark gothic cel shading with hard shadow shapes, muted grim palette, "
         "tattered stained clothing, detailed worn textures. Full body from head to boots, standing in a neutral idle pose, "
         "facing three-quarter to the right, BOTH HANDS EMPTY and hanging at the sides, NO weapon, no props in hands. "
         "Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no cast shadow, no frame, no text, "
         "character fully visible and centered with generous green margin around it.")
P = {
 'tormentor': "A stocky clockwork torturer: a round rusted brass diving-helmet / gas-mask head with two large circular glowing amber goggle lenses and small brass steam vents, messy white wild hair sticking out from the top of the helmet, wearing a filthy brown leather butcher's apron with crossed straps and buckles over a dark padded tunic, heavy iron-riveted work gloves, dark trousers and heavy leather boots, faint wisps of steam.",
 'violinist': "A pale gaunt cursed violinist: messy shaggy black hair, a dirty blood-stained white bandage blindfold wrapped across the eyes, a tattered dark plum-black tailcoat with frayed tails and a stained grey vest over a ruffled dirty white shirt, long pale bony hands hanging empty, dark torn trousers and cracked boots.",
 'mirror_witch': "A pale hooded broken mirror witch: a deep dark blue-grey tattered hooded cloak and veil shadowing her face with one faintly glowing pale cyan eye visible, ragged long pale grey dress with torn hem, several sharp floating shattered mirror glass shards hovering around her shoulders and one empty open pale hand raised slightly, faint cyan glow on the glass shards, dark boots.",
 'leech_host': "A thin leech host wrapped head-to-toe in filthy grey-brown bandages like a mummy, loosened bandages hanging down, only one dark hollow bloodshot eye and a sliver of grey jaw visible through the wraps, a ragged dark cloth scarf around the neck, hunched crooked posture, dark torn trousers and wrapped legs, empty bandaged hands hanging low, a few tiny dark red worms peeking from under the wraps.",
 'jester': "A mad human court jester driven insane: NOT a skull, a human face with chalk-white makeup, wide unhinged twisted grin showing teeth, bulging bloodshot eyes with tiny rolled pupils, a red-and-black two-pointed jester hat with small tarnished brass bells, tattered red and black jester motley with ragged collar points and bells, spiked leather bracers, empty gloved hands hanging at his sides, dark torn tights and curled boots.",
}
ORDER = list(P.keys())

def key_image(path, max_h=560, q=90):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(r, b); gr = g - mx
    bg = (gr > 40) & (g > 90)
    gy = np.clip((gr - 6.0) / 60.0, 0.0, 1.0)
    g2 = np.minimum(g, mx + 8.0)
    alpha = np.where(bg, 0.0, 1.0 - gy * 0.85); alpha = np.clip(alpha, 0.0, 1.0)
    out = Image.fromarray(np.dstack([r, g2, b, alpha * 255.0]).astype(np.uint8), 'RGBA')
    bbox = out.getbbox()
    if not bbox: return None
    x0, y0, x1, y1 = bbox; pad = 6
    out = out.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))
    w, h = out.size
    sc = min(1.0, max_h / float(h))
    if sc < 1.0:
        out = out.convert('RGBa').resize((max(1, int(round(w * sc))), max(1, int(round(h * sc)))), Image.LANCZOS).convert('RGBA')
    return out

def process(name, force=False):
    raw = os.path.join(RAW, 'hero_%s_raw.png' % name)
    dst = os.path.join(BASE, 'art_src', '%s.webp' % name)
    if os.path.exists(dst) and not force: return 'cached'
    if not os.path.exists(raw) or force:
        pr = P[name] + STYLE
        r = subprocess.run(['images', pr, '--out', os.path.relpath(raw, WS)], capture_output=True, text=True, timeout=300)
        if not os.path.exists(raw): return 'GENFAIL ' + (r.stdout[-200:] + r.stderr[-200:])
    im = key_image(raw)
    if im is None: return 'EMPTY'
    im.save(dst, 'WEBP', quality=90, method=6)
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
