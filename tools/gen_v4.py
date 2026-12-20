#!/usr/bin/env python3
"""v0.4.0 시안급 에셋 생성: images CLI -> PIL 크로마키/크롭/리사이즈 -> art_src/v4/*.webp"""
import os, sys, json, subprocess, time
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v4')
RAW = os.path.join(ART, 'raw')
OUT = ART
os.makedirs(RAW, exist_ok=True)

STYLE_GREEN = " Thick bold black ink outlines, clean 2D cel shading with hard shadow shapes, hand-painted dark fantasy game art in the style of Darkest Dungeon and Don't Starve. Centered composition, whole object visible with margin. Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no text, no watermark, crisp game asset."
STYLE_OP = " Thick bold black ink outlines, 2D cel shading with hard shadow shapes, painterly hand-painted dark fantasy game art in the style of Darkest Dungeon. No characters, no UI, no text, no watermark."

SPEC = {
  # ---- arena ----
  'floor': dict(kind='opaque', crop=(0, 78, 1344, 756), size=(1120, 560), q=80, prompt=(
      "Top-down 45-degree view of a dark gothic dungeon stone floor, large cracked weathered flagstone slabs with deep cracks and mortar gaps, "
      "scattered dried blood pools and dark red splatters, bone fragments and small skulls, iron chains, dust and grime, heavy black ink outlines, "
      "2D cel-shaded hand-painted dark fantasy game background art like Darkest Dungeon, moody warm torchlight from above, no characters, no UI, no text, wide composition.")),
  'wall': dict(kind='opaque', crop=(0, 205, 1344, 525), size=(1200, 172), q=82, prompt=(
      "Straight-on front view of a long dark gothic dungeon back wall built from huge weathered cracked stone masonry blocks, mossy mortar, "
      "hanging rusted iron chains and shackles, cobwebs, dried bloodstains and claw scratch marks, deep shadows, "
      "thick bold black ink outlines, 2D cel-shaded hand-painted dark fantasy game background art like Darkest Dungeon, "
      "no floor, no characters, no doors, no windows, no UI, no text, a wide horizontal band of stone wall, dark at the top and bottom edges.")),
  'arch': dict(kind='key', max_h=420, q=86, prompt=(
      "An ornate ancient gothic stone archway portal frame, front view, massive rough-hewn stone blocks with a carved skull keystone and runes, "
      "cracked and bloodstained, the empty doorway opening is filled with flat pure chroma green screen, " + STYLE_GREEN)),
  'gate': dict(kind='key', max_h=360, q=86, prompt=(
      "A heavy rusted iron portcullis gate, front view, thick vertical iron bars with rust, crossed iron bands, rivets and a massive iron padlock in the center, "
      "dark gothic dungeon cell gate, bloodstains. " + STYLE_GREEN)),
  'pillar': dict(kind='key', max_h=420, q=86, prompt=(
      "A tall gothic carved stone column pillar, front view, weathered cracked stone shaft with carved skull capital and heavy base, bloodstains, moss and grime. " + STYLE_GREEN)),
  'torch': dict(kind='key', max_h=260, q=86, prompt=(
      "A medieval wrought iron wall sconce torch with a blazing orange flame and glowing embers, front view, ornate dark iron bracket. " + STYLE_GREEN)),
  'sconce': dict(kind='key', max_h=240, q=86, prompt=(
      "An empty dark wrought iron wall sconce bracket, unlit, front view, forged dark iron with rust and skull detail. " + STYLE_GREEN)),

  # ---- props ----
  'chest_closed': dict(kind='key', max_h=260, q=86, prompt=(
      "An ornate gothic treasure chest, closed, dark wood bound with rusted iron bands and rivets, iron skull lock, bloodstains, front three-quarter view slightly from above. " + STYLE_GREEN)),
  'chest_open': dict(kind='key', max_h=280, q=86, prompt=(
      "An ornate gothic treasure chest, lid wide open revealing glittering gold coins and warm golden light pouring out, dark wood bound with rusted iron bands and rivets, front three-quarter view slightly from above. " + STYLE_GREEN)),
  'campfire_a': dict(kind='key', max_h=280, q=86, prompt=(
      "A roaring campfire bonfire, stacked charred logs inside a ring of stones, tall bright orange and yellow flames, embers and sparks, front view slightly from above. " + STYLE_GREEN)),
  'campfire_b': dict(kind='key', max_h=280, q=86, prompt=(
      "A roaring campfire bonfire, stacked charred logs inside a ring of stones, tall bright orange and yellow flames flickering to the side, embers and sparks, front view slightly from above. " + STYLE_GREEN)),
  'altar': dict(kind='key', max_h=320, q=86, prompt=(
      "An ancient gothic stone altar slab with a glowing purple crystal gem floating above it, carved runes and blood channels, small offerings and coins, front three-quarter view slightly from above. " + STYLE_GREEN)),
  'confessional': dict(kind='key', max_h=380, q=86, prompt=(
      "A sinister gothic blood confession booth, dark crimson draped confessional with an ornate wooden lattice screen, iron spikes and a glowing red cross on top, blood dripping down the steps, front view. " + STYLE_GREEN)),
  'rift': dict(kind='key', max_h=320, q=86, prompt=(
      "A tearing purple void rift, jagged eldritch crack in reality with glowing violet energy, swirling dark vortex and floating shards, front view. " + STYLE_GREEN)),
  'remains': dict(kind='key', max_h=220, q=86, prompt=(
      "The fallen remains of an adventurer, a skeleton in torn armor lying on the ground with a small glowing warm lantern beside it, bloodstains, three-quarter view from above. " + STYLE_GREEN)),

  # ---- pickups ----
  'heart': dict(kind='key', max_h=120, q=86, prompt=(
      "An ornate glass heart-shaped potion flask filled with glowing crimson red liquid, metal stopper and chain, front view. " + STYLE_GREEN)),
  'rune': dict(kind='key', max_h=140, q=86, prompt=(
      "A glowing cyan rune ward stone, carved ancient diamond-shaped blue runestone with a bright rune symbol etched in its face, front view. " + STYLE_GREEN)),
  'relic': dict(kind='key', max_h=150, q=86, prompt=(
      "A mysterious ancient relic orb, dark violet amethyst artifact with faint glowing runes and gold filigree and a small skull, front view. " + STYLE_GREEN)),

  # ---- combat fx ----
  'fx_slash_blood': dict(kind='key', max_h=520, q=88, prompt=(
      "A single huge crescent sword slash energy arc, crimson blood-red energy with dark ink outline, flying blood droplets and splatter, glowing bright core along the cutting edge, "
      "the crescent curves around the right side like a closing parenthesis ) with pointed tips pointing toward the top-left and bottom-left. "
      "Painterly hand-drawn dark fantasy combat VFX, thick bold black ink outline, 2D cel-shaded. Solid flat pure chroma green background, no characters, no weapons, no text.")),
  'fx_slash_steel': dict(kind='key', max_h=520, q=88, prompt=(
      "A single huge crescent sword slash energy arc, cold steel-blue and silver energy with dark ink outline, glowing white core along the cutting edge and flying sparks, "
      "the crescent curves around the right side like a closing parenthesis ) with pointed tips pointing toward the top-left and bottom-left. "
      "Painterly hand-drawn dark fantasy combat VFX, thick bold black ink outline, 2D cel-shaded. Solid flat pure chroma green background, no characters, no weapons, no text.")),
  'fx_slash_abyss': dict(kind='key', max_h=520, q=88, prompt=(
      "A single huge crescent sword slash energy arc, dark violet abyss energy with black ink outline, glowing purple and white core along the cutting edge, wisps of shadow, "
      "the crescent curves around the right side like a closing parenthesis ) with pointed tips pointing toward the top-left and bottom-left. "
      "Painterly hand-drawn dark fantasy combat VFX, thick bold black ink outline, 2D cel-shaded. Solid flat pure chroma green background, no characters, no weapons, no text.")),
  'fx_burst': dict(kind='key', max_h=360, q=88, prompt=(
      "An explosive blood and fire burst, jagged radial shockwave burst with crimson blood, incandescent orange core, flying debris and droplets. "
      "Painterly hand-drawn dark fantasy combat VFX, thick bold black ink outline, 2D cel-shaded. Solid flat pure chroma green background, no text.")),
  'fx_magic': dict(kind='key', max_h=420, q=88, prompt=(
      "Top-down view of a glowing arcane ritual magic circle with runes, pentagram and concentric rings, violet purple and white energy, slight glow. "
      "Painterly hand-drawn dark fantasy combat VFX, thick bold black ink outline, 2D cel-shaded, perfectly circular. Solid flat pure chroma green background, no text.")),
  'fx_hit': dict(kind='key', max_h=180, q=88, prompt=(
      "A blood splatter impact burst, dark crimson slash gash with flying red droplets and sharp shards, painterly hand-drawn dark fantasy combat VFX, thick bold black ink outline, 2D cel-shaded. Solid flat pure chroma green background, no text.")),

  # ---- UI / lobby ----
  'lobby_bg': dict(kind='opaque', crop=None, size=(1344, 756), q=80, prompt=(
      "A vast dark gothic cathedral sanctuary interior, ancient stone altar hall with towering arched pillars and pointed arches, burning candles and braziers, "
      "stained glass glowing deep crimson, floating dust and fog, dramatic chiaroscuro torchlight, wide 16:9 composition." + STYLE_OP)),
  'iron_plate': dict(kind='opaque', crop=(294, 0, 1050, 756), size=(512, 512), q=82, prompt=(
      "A seamless dark rusted iron armor plate texture, riveted metal panels with scratches, dents, dried blood splatters and grime, painted 2D dark fantasy game UI texture, flat, moody." + STYLE_OP)),
  'parchment': dict(kind='opaque', crop=None, size=(768, 432), q=80, prompt=(
      "An old blood-stained parchment map sheet, yellowed torn aged paper with dried dark red blood splatters at the corners, faint ink grid lines and faded gothic sketches, painted 2D dark fantasy game UI texture, flat top-down view." + STYLE_OP)),
}

def process(name, sp):
    raw = os.path.join(RAW, name + '_raw.png')
    dst = os.path.join(OUT, name + '.webp')
    if os.path.exists(dst) and not os.environ.get('FORCE'):
        return 'cached'
    if not os.path.exists(raw):
        r = subprocess.run(['images', sp['prompt'], '--out', raw], capture_output=True, text=True, timeout=180)
        if not os.path.exists(raw):
            return 'GENFAIL ' + (r.stdout[-200:] + r.stderr[-200:])
    im = Image.open(raw).convert('RGBA')
    W, H = im.size
    if sp['kind'] == 'opaque':
        if sp.get('crop'):
            im = im.crop(sp['crop'])
        else:
            # center-crop to target aspect
            tw, th = sp['size']
            ta = tw / th; a = W / H
            if a > ta:
                nw = int(H * ta); im = im.crop(((W - nw) // 2, 0, (W - nw) // 2 + nw, H))
            else:
                nh = int(W / ta); im = im.crop((0, (H - nh) // 2, W, (H - nh) // 2 + nh))
        im = im.convert('RGB').resize(sp['size'], Image.LANCZOS)
        im.save(dst, 'WEBP', quality=sp.get('q', 82), method=6)
        return '%s %s %dKB' % (dst, im.size, os.path.getsize(dst) // 1024)
    # chroma key green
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
    pad = 4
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
        try:
            msg = process(n, SPEC[n])
        except Exception as e:
            msg = 'ERR %r' % (e,)
        print('%-16s %5.1fs %s' % (n, time.time() - t0, msg), flush=True)
