#!/usr/bin/env python3
"""v1.0.0 에셋 생성: 3·4층 보스 스프라이트 + 단일 화풍(먹선+셀음영) 이펙트 스프라이트.
images CLI -> PIL 크로마키/크롭/리사이즈 -> art_src/v5/*.webp
"""
import os, sys, subprocess, time
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v5')
RAW = os.path.join(ART, 'raw')
OUT = ART
os.makedirs(RAW, exist_ok=True)

GREEN = (" Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no text, no watermark, "
         "centered composition with the whole object fully visible and margin around it, crisp game asset.")
INK = " Painterly hand-drawn dark fantasy combat VFX, thick bold black ink outline, 2D cel shading with hard shadow shapes, in the style of Darkest Dungeon."

SPEC = {
  # ---------------- 3F / 4F bosses ----------------
  'boss_eye': dict(kind='key', max_h=760, q=88, prompt=(
      "A colossal abyssal eye-giant boss monster, a towering hunched mass of writhing dark violet tentacles and pale grey flesh covered in dozens of glowing eyes "
      "of many sizes, one huge central bloodshot eyeball with a glowing crimson slit pupil, dripping black ichor, sharp teeth maw below the eye, menacing front-facing silhouette. "
      "Painterly hand-painted dark fantasy game monster art in the style of Darkest Dungeon, thick bold black ink outlines, 2D cel shading with hard shadow shapes." + GREEN)),
  'boss_void': dict(kind='key', max_h=800, q=88, prompt=(
      "A towering undead void king boss, a gaunt hollow monarch wearing a tall jagged crown forged from cursed gold coins, a tattered black royal robe whose inside is a swirling starless void "
      "with floating gold coins, empty glowing golden eyes, holding a giant scepter topped with a spinning golden coin and golden spikes, imposing front-facing pose. "
      "Painterly hand-painted dark fantasy game monster art in the style of Darkest Dungeon, thick bold black ink outlines, 2D cel shading with hard shadow shapes." + GREEN)),

  # ---------------- ground shockwave rings (dark ink + dried blood brush, no neon) ----------------
  'fx_wave_red': dict(kind='key', max_h=420, q=88, prompt=(
      "Top-down view of a violent ground shockwave ring, rough thick black ink brush strokes smeared with dark dried blood-red paint, flying blood splatters and jagged brush bristle streaks, "
      "gritty hand-painted, dark muted crimson, absolutely no glow, no neon, no light rays, perfectly circular ring with open center."
      + INK + GREEN)),
  'fx_wave_gold': dict(kind='key', max_h=420, q=88, prompt=(
      "Top-down view of a violent ground shockwave ring, rough thick black ink brush strokes smeared with dark aged amber-gold and rust paint, flying flecks and jagged brush bristle streaks, "
      "gritty hand-painted, dark muted antique gold, absolutely no glow, no neon, no light rays, perfectly circular ring with open center."
      + INK + GREEN)),
  'fx_wave_violet': dict(kind='key', max_h=420, q=88, prompt=(
      "Top-down view of a violent ground shockwave ring, rough thick black ink brush strokes smeared with deep dark plum-violet and dried blood-black paint, flying splatters and jagged brush bristle streaks, "
      "gritty hand-painted, very dark muted violet, absolutely no glow, no neon, no light rays, perfectly circular ring with open center."
      + INK + GREEN)),
  'fx_wave_steel': dict(kind='key', max_h=420, q=88, prompt=(
      "Top-down view of a violent ground shockwave ring, rough thick black ink brush strokes smeared with cold dark slate-grey and dirty iron-white paint, flying grit and jagged brush bristle streaks, "
      "gritty hand-painted, dark muted cold grey, absolutely no glow, no neon, no light rays, perfectly circular ring with open center."
      + INK + GREEN)),
  'fx_brush_slash': dict(kind='key', max_h=520, q=90, prompt=(
      "A single huge circular sweeping sword slash brush stroke, thick rough black ink brush strokes heavily smeared with dark crimson blood-red paint, violent calligraphy sweep forming a wide crescent arc "
      "around the right side like a closing parenthesis ) with pointed tips at the top-left and bottom-left, flying blood droplets, splatter and dry brush bristle streaks, dark and gritty. "
      "Painterly hand-drawn dark fantasy combat VFX, thick bold black ink outline, 2D cel-shaded, dark muted blood red, absolutely no glow, no neon, no light rays. "
      "Solid flat pure chroma green background, no characters, no weapons, no text.")),
  'fx_rune_blood': dict(kind='key', max_h=460, q=88, prompt=(
      "Top-down view of a sinister occult ritual circle drawn on the ground in thick rough black ink brush strokes and dark dried blood-red paint, crude runes, a skull sigil and a jagged circle, "
      "gritty hand-painted, dark muted blood red, absolutely no glow, no neon, no light rays, perfectly circular."
      + INK + GREEN)),

  'fx_death': dict(kind='key', max_h=420, q=88, prompt=(
      "A violent burst of dark blood and shattered bone fragments, a dark crimson blood splatter explosion with flying bone shards, grey dust wisps and ragged dark ink brush strokes, "
      "gritty hand-painted, dark muted blood red, absolutely no glow, no neon, no fire."
      + INK + GREEN)),

  # ---------------- weapon / skill fx ----------------
  'fx_muzzle': dict(kind='key', max_h=260, q=88, prompt=(
      "A gun muzzle flash burst, spiky star-shaped orange and yellow fire flash with a white-hot core and dark smoke wisps, pointing to the right, side view."
      + INK + GREEN)),
  'fx_flame': dict(kind='key', max_h=300, q=88, prompt=(
      "A burst of alchemist fire, billowing orange and red flame jet with a bright yellow-white core and small embers, horizontal flame tongue pointing to the right."
      + INK + GREEN)),
  'fx_thorns': dict(kind='key', max_h=460, q=88, prompt=(
      "Top-down view of a circular ring of long blood-red demonic thorns and spikes radiating outward, crimson energy and droplets, perfectly circular."
      + INK + GREEN)),
  'fx_guillotine': dict(kind='key', max_h=520, q=88, prompt=(
      "A gigantic executioner axe blade cleaving straight downward, massive crimson-stained steel axe head with a heavy dark iron spine, blood energy trails and torn red energy slashes, "
      "vertical composition with the cutting edge at the bottom."
      + INK + GREEN)),
  'fx_pillar': dict(kind='key', max_h=560, q=88, prompt=(
      "A tall column of holy golden fire, vertical pillar of incandescent yellow-white flame with radiant rays, floating embers and a bright base, tall vertical composition."
      + INK + GREEN)),
  'fx_crack': dict(kind='key', max_h=420, q=88, prompt=(
      "Top-down view of a ground fissure, a web of jagged glowing red-orange lava cracks radiating from the center across dark broken stone, roughly circular spread."
      + INK + GREEN)),
  'fx_rune_gold': dict(kind='key', max_h=460, q=88, prompt=(
      "Top-down view of a glowing holy golden ritual magic circle, concentric rings with runes, a radiant sun-star and cross in the center, golden yellow and white energy, perfectly circular."
      + INK + GREEN)),
}

def process(name, sp):
    raw = os.path.join(RAW, name + '_raw.png')
    dst = os.path.join(OUT, name + '.webp')
    if os.path.exists(dst) and not os.environ.get('FORCE'):
        return 'cached'
    if not os.path.exists(raw):
        r = subprocess.run(['images', sp['prompt'], '--out', raw], capture_output=True, text=True, timeout=200)
        if not os.path.exists(raw):
            return 'GENFAIL ' + (r.stdout[-300:] + r.stderr[-300:])
    im = Image.open(raw).convert('RGBA')
    W, H = im.size
    px = im.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            ge = g - (r if r > b else b)
            if ge > 96:
                px[x, y] = (0, 0, 0, 0); continue
            if ge < 22: alpha = 1.0
            else: alpha = max(0.0, min(1.0, (96 - ge) / (96 - 22)))
            if alpha < 1.0:
                cap = int((r + b) * 0.5 + 8)
                if g > cap: g = cap
                px[x, y] = (r, g, b, int(round(alpha * 255)))
    bbox = im.getbbox()
    if not bbox: return 'EMPTY'
    x0, y0, x1, y1 = bbox
    pad = 6
    im = im.crop((max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)))
    w, h = im.size
    mh = sp.get('max_h')
    if mh and h > mh:
        nw = max(1, int(round(w * mh / h)))
        im = im.convert('RGBa').resize((nw, mh), Image.LANCZOS).convert('RGBA')
    im.save(dst, 'WEBP', quality=sp.get('q', 86), method=6)
    return '%s %s %dKB' % (dst, im.size, os.path.getsize(dst) // 1024)

if __name__ == '__main__':
    names = sys.argv[1:] or list(SPEC.keys())
    for n in names:
        t0 = time.time()
        try: msg = process(n, SPEC[n])
        except Exception as e: msg = 'ERR %r' % (e,)
        print('%-14s %5.1fs %s' % (n, time.time() - t0, msg), flush=True)
