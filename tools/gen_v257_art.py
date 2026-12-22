#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.7 아트 생성 — 2차 신규 5직업(sulfur_pyro·forbidden_scribe·citadel_arbalist·freischutz·heavy_gunner:
   hero·walk12·atk12·계열 변형 atk12)를 `images`/`images --edit` 로 뽑는다.
   시안: work/murim-shots/no_return_{flamer_pyro_v2,grimoire_scribe_v2,crossbow_hunter_v4,musket_freischutz,gatling_gunner}_preview.png
   사용법:
     python3 tools/gen_v257_art.py [--workers=N] [--force] [job ...]
     python3 tools/gen_v257_art.py --finalize     (hero_raw→art_src/<cls>.webp+edit base)
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))          # /workspace
OUT = os.path.join(WS, 'work', 'murim-shots', 'v257')
VRAW = os.path.join(BASE, 'art_src', 'v257_raw')
EDIT = os.path.join(BASE, 'art_src', 'v221', 'edit')
os.makedirs(OUT, exist_ok=True); os.makedirs(VRAW, exist_ok=True)

sys.path.insert(0, os.path.join(BASE, 'tools'))
from gen_v251_sheets import HW_STYLE, HW_TAIL, ONE, LEATH_G, IRON_G  # noqa: F401

NEW_CLS = ['sulfur_pyro', 'forbidden_scribe', 'citadel_arbalist', 'freischutz', 'heavy_gunner']

CLASSES = {
  'sulfur_pyro': ('a grim sulfur pyromaniac: a tattered dark leather hood and a riveted iron face-mask with a narrow glowing molten-orange visor grille, '
                  'a hissing brass-and-glass sulfur fuel tank strapped heavily on the back with pressure gauges, valves and rubber hoses glowing with molten orange sulfur inside, '
                  'heavy chains criss-crossed over the chest with two old iron padlocks, '
                  'a filthy scorched dark leather butcher apron over a ragged tattered charcoal tunic with singed edges, '
                  'thick soot-stained gloves, heavy iron-toed boots'),
  'forbidden_scribe': ('a creepy forbidden book scribe: a tall dark pointed bishop miter helmet wrapped in torn parchment prayer strips sealed with red wax stamps, '
                       'a deep dark hood with two glowing crimson eyes in a shadowed face, the lower face wrapped in dirty bandages, '
                       'tattered layered dark charcoal-purple robes hung with chains, parchment talisman ribbons and red wax seal cords, '
                       'a white feather quill and old iron keys hanging from a rope belt, ragged frayed dark hem, wrapped feet and worn sandals'),
  'citadel_arbalist': ('a heavy citadel arbalist crossbowman: a battered steel knight great-helm with a narrow T-shaped dark visor slit and dents, '
                       'scarred dull-steel plate armor with a white-and-purple tabard showing a ragged purple cross emblem, '
                       'a leather bolt quiver full of feathered bolts strapped on the back beside a heavy brass winching gear mechanism, '
                       'spiked riveted pauldrons, leather straps and buckles, chainmail skirt, heavy steel boots'),
  'freischutz': ('a wandering devil-bullet marksman: a wide-brimmed dark battered hunter hat with a long feather and a glowing cyan arcane pentagram medallion pinned on the band, '
                 'messy dark brown hair, a stubbled jaw, one glowing brilliant cyan eye and the other eye in shadow under the hat brim, '
                 'a tattered dark blue-black duster coat with a ragged cloak collar, a leather bandolier of cartridges across the chest, '
                 'worn brown leather gloves, a buckled belt with a small pouch, dark trousers and scuffed leather boots'),
  'heavy_gunner': ('a stout gruff heavy gunner veteran: a riveted steel helmet with brass-rimmed goggles pushed up on the brow, '
                   'a huge bushy dark grey beard and mustache, heavy riveted dark steel plate armor with layered shoulder pauldrons, '
                   'an enormous brass-and-steel ammunition drum backpack with a long belt feed of large brass cartridges, '
                   'a bandolier of brass shells across the chest, thick brown leather gloves and gauntlets, heavy iron-toed boots'),
}

STYLE = (" Dark fantasy game character portrait in the style of Darkest Dungeon, cute chibi 2.5-head-tall stocky proportions, "
         "thick bold black ink outline, painterly dark gothic cel shading with hard shadow shapes, muted grim palette, "
         "tattered stained clothing, detailed worn textures. Full body from head to boots, standing in a neutral idle pose, "
         "facing three-quarter to the right, BOTH HANDS EMPTY and hanging at the sides, NO weapon, no props in hands. "
         "Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no cast shadow, no frame, no text, "
         "character fully visible and centered with generous green margin around it.")

PREFIX = ("Sprite animation sheet, 6 columns x 2 rows grid = 12 separate frames of the SAME chibi 2.5-head-tall dark fantasy character "
          "from the reference image: {desc}. Keep the exact character design, proportions, colors and chunky bold black ink outline + "
          "2D cel shading of the reference. Replace the background with flat pure chroma-key green #00FF00 everywhere, edge to edge, "
          "no ground, no shadow, no text, no labels, no borders, no grid lines. ")
SUFFIX = (" Reading order left to right: top row frames 1-6, bottom row frames 7-12. Every frame the full character is visible, same scale, "
          "centered in its own cell, evenly spaced, facing slightly right front three-quarter view. "
          "Leave clear empty green space between neighboring frames; characters must never touch or overlap each other.")
EMPTY = "Both hands are completely EMPTY, no weapons, no weapon drawn. "

WALK = EMPTY + ("The 12 frames show a looping 12-frame WALK CYCLE toward the right: frame 1 right-foot-forward contact pose, opposite arm swings forward; "
                "frame 2 down pose, body dips lowest; frame 3 passing pose, legs together, body rises; frame 4 up pose, body at its highest; "
                "frame 5 left foot reaches forward; frame 6 left-foot-forward contact pose; frame 7 down pose; frame 8 passing pose, body rises; "
                "frame 9 up pose, body highest; frame 10 right foot reaches forward; frame 11 near contact; frame 12 back to the starting pose. "
                "Cape, coat, scarf and coat tails sway with every step, arms swing naturally.")

FAM_PROMPTS = {
  'heavy': EMPTY + "The 12 frames show a HEAVY WEAPON OVERHEAD SLAM mimed with both empty hands: frame 1 stance; frame 2 both hands grip together low in front of the hip; frame 3 lift both hands overhead as the body rises; frame 4 full high windup, back arched, both arms raised high overhead; frame 5 hanging pause at the top, body coiled; frame 6 SLAM straight down in front with a deep forward lunge, both hands striking the ground; frame 7 deep crouch follow-through, cloak and coat flaring; frame 8 hold the low crouch; frame 9 push off and rise; frame 10 drag the hands back up; frame 11 pulling back to guard; frame 12 stance. Huge overhead arc, heavy weight and commitment.",
  'thrust': EMPTY + "The 12 frames show a LONG SPEAR / HALBERD THRUST attack animation with empty hands miming a two-handed polearm: frame 1 ready stance, both hands stacked at the right hip like gripping a shaft; frame 2 pull back and coil the torso; frames 3-4 explosive forward lunge, both arms straightening toward the right in a long thrust, front leg deep lunge; frames 5-7 hold the extended thrust pose with the back leg dragging, cloak streaming behind; frames 8-9 wrench the arms back and recover; frames 10-12 step back to ready stance. Strong horizontal lunge shift, streaming cloak.",
  'gun': EMPTY + "The 12 frames show a GUN AIM-AND-FIRE WITH RECOIL animation mimed with empty hands: frame 1 relaxed stance; frame 2 right arm thrusts straight out forward at shoulder height, left hand steadying under it, body leaning in, aiming down the arm; frame 3 muzzle kick - arms snap UP from recoil, torso jolting back; frame 4 settle back on target; frame 5 second recoil kick, arms snap up again; frame 6 re-aim; frame 7 third recoil kick; frames 8-9 both hands steady forward holding the aim; frame 10 big final recoil kick, coat billowing back; frames 11-12 lower arms and return to relaxed stance. Sharp aim-recoil-aim rhythm, dramatic backward lean on each shot.",
  'cast': EMPTY + "The 12 frames show a SPELL CASTER CHANNELING AND RELEASE animation with empty hands: frame 1 calm stance; frames 2-3 both hands rise in front of the chest, palms cupped together over an unseen glowing orb; frame 4 lift both arms high overhead, back arching, cloak spreading; frame 5 gather power, crouching slightly, elbows pulled in; frames 6-7 thrust both palms forward to the right in a release gesture, body leaning forward, cloak blown back; frames 8-9 sustain the cast, arms fully extended, trembling; frames 10-11 sweep arms apart and draw them back to the chest; frame 12 return to calm stance. Flowing arm gestures like an arcane incantation.",
}

CLASS_FAMILY = {'sulfur_pyro': 'gun', 'forbidden_scribe': 'cast', 'citadel_arbalist': 'gun',
                'freischutz': 'gun', 'heavy_gunner': 'gun'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']

OWN_ATK = {
  'sulfur_pyro': EMPTY + "The 12 frames show a TWO-HANDED FLAMETHROWER SPRAY attack mimed with empty hands: frame 1 braced wide stance; frames 2-4 both hands grip together in front at hip height like holding a heavy hose nozzle, leaning into it; frames 5-8 sweeping the nozzle arms side to side across the front while leaning forward with small recoil shudders; frames 9-10 hold; frame 11 pull back; frame 12 relaxed stance.",
  'forbidden_scribe': EMPTY + "The 12 frames show a SPELLBOOK CASTING attack mimed with empty hands: frame 1 calm stance; frame 2 the left hand lifts in front of the chest as if supporting an open tome, the right hand hovering above it; frame 3 the right hand traces a glyph in the air; frame 4 raise the free right hand high overhead, back arching, robes spreading; frames 5-6 thrust the right palm forward in a commanding release gesture, body leaning forward; frames 7-8 sustain, arm extended; frame 9 sweep the hand down; frames 10-11 draw back to the chest; frame 12 calm stance.",
  'citadel_arbalist': EMPTY + "The 12 frames show a HEAVY CROSSBOW AIM-AND-FIRE attack mimed with empty hands: frame 1 standing stance; frame 2 both hands rise and brace the stock against the right shoulder, left hand supporting the fore-end forward; frames 3-4 steady aim, body squared; frame 5 the trigger release with a sharp jolt, both arms kicking up from recoil; frames 6-8 settle back on target; frame 9 second recoil; frames 10-11 lower the arms; frame 12 standing stance.",
  'freischutz': EMPTY + "The 12 frames show a MUSKET LONG-RIFLE AIM-AND-SHOOT attack mimed with empty hands: frame 1 standing stance; frame 2 both hands raise together to the right shoulder and cheek, left hand far forward supporting a long barrel, aiming; frames 3-4 steady aim, leaning; frame 5 a huge muzzle blast kick, arms snapping up and torso reeling back, coat billowing; frames 6-8 hold recoil and recover; frames 9-10 re-aim; frames 11-12 lower arms and return to standing stance.",
  'heavy_gunner': EMPTY + "The 12 frames show a HEAVY GATLING BRACE-AND-FIRE attack mimed with empty hands: frame 1 wide braced stance; frame 2 both hands grip together at waist height in front as if holding a heavy multi-barrel gun, knees bent, leaning forward; frames 3-8 continuous firing, arms shaking with rapid recoil jolts while braced wide, body rocking slightly; frames 9-10 hold the braced aim; frame 11 straighten; frame 12 relaxed stance.",
}

def out_path(kind, name, fam=None):
    if kind == 'hero': return os.path.join(VRAW, 'hero_%s_raw.png' % name)
    if kind == 'walk': return os.path.join(OUT, 'walk12_%s.png' % name)
    if kind == 'own':  return os.path.join(OUT, 'atk12_%s.png' % name)
    if kind == 'atk':  return os.path.join(OUT, 'atk12_%s_%s.png' % (name, fam))
    raise ValueError(kind)

def jobs():
    out = []
    for c in NEW_CLS: out.append(('hero:%s' % c, 'hero', c, None))
    for c in NEW_CLS:
        out.append(('%s:walk' % c, 'walk', c, None))
        out.append(('%s:own' % c, 'own', c, None))
        for f in VARIANT_FAMS:
            if f == CLASS_FAMILY[c]: continue
            out.append(('%s:%s' % (c, f), 'atk', c, f))
    return out

def prompt_for(kind, name, fam):
    if kind == 'hero': return CLASSES[name] + STYLE
    if kind == 'walk': return PREFIX.format(desc=CLASSES[name]) + WALK + SUFFIX
    if kind == 'own':  return PREFIX.format(desc=CLASSES[name]) + OWN_ATK[name] + SUFFIX
    if kind == 'atk':  return PREFIX.format(desc=CLASSES[name]) + FAM_PROMPTS[fam] + SUFFIX
    raise ValueError(kind)

def run(job, force=False):
    jid, kind, name, fam = job
    dst = out_path(kind, name, fam)
    if os.path.exists(dst) and not force:
        return 'skip'
    pr = prompt_for(kind, name, fam)
    if kind == 'hero':
        cmd = ['images', pr, '--out', os.path.relpath(dst, WS)]
    else:
        base = os.path.join(EDIT, 'base_%s.png' % name)
        if not os.path.exists(base): return 'NO BASE ' + base
        cmd = ['images', pr, '--edit', os.path.relpath(base, WS), '--out', os.path.relpath(dst, WS)]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=WS, timeout=290)
    ok = os.path.exists(dst)
    if not ok:
        return 'FAIL %s %s' % (r.stdout[-160:], r.stderr[-160:])
    try:
        Image.open(dst).verify()
    except Exception as e:
        os.remove(dst); return 'BADPNG %r' % (e,)
    return 'ok %dKB' % (os.path.getsize(dst) // 1024)

def finalize():
    """hero_raw → art_src/<cls>.webp (긴 변 560px) + art_src/v221/edit/base_<cls>.png"""
    import numpy as np
    def key_image(path, max_h=560):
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
    for c in NEW_CLS:
        raw = os.path.join(VRAW, 'hero_%s_raw.png' % c)
        if not os.path.exists(raw): print('hero missing', c); continue
        im = key_image(raw, 560)
        im.save(os.path.join(BASE, 'art_src', '%s.webp' % c), 'WEBP', quality=90, method=6)
        sc = 600.0 / im.height
        h2 = im.resize((max(1, int(im.width * sc)), 600), Image.LANCZOS)
        bg = Image.new('RGBA', (1280, 720), (0, 255, 0, 255))
        bg.alpha_composite(h2, ((1280 - h2.width) // 2, (720 - 600) // 2))
        bg.convert('RGB').save(os.path.join(EDIT, 'base_%s.png' % c))
        print('hero', c, im.size)

if __name__ == '__main__':
    if '--finalize' in sys.argv:
        finalize(); sys.exit(0)
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    workers = 3; force = '--force' in sys.argv
    for a in sys.argv:
        if a.startswith('--workers='): workers = int(a.split('=')[1])
    allj = jobs()
    if '--list' in sys.argv:
        print('\n'.join(j[0] for j in allj)); sys.exit(0)
    if args:
        sel = [j for j in allj if j[0] in args]
        missing = [n for n in args if n not in [j[0] for j in allj]]
        if missing: print('unknown jobs', missing); sys.exit(2)
    else:
        sel = allj
    def go(j):
        t0 = time.time()
        try: msg = run(j, force)
        except Exception as e: msg = 'ERR %r' % (e,)
        return j[0], time.time() - t0, msg
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(go, j) for j in sel]
        for f in futs:
            jid, dt, msg = f.result()
            print('%-26s %5.1fs %s' % (jid, dt, msg), flush=True)
