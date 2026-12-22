#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.9 아트 생성 — 5대 극단 화신(ruin_avatar·gale_avatar·immortal_avatar·desire_avatar·mind_avatar)
   hero·walk12·atk12·계열 변형 atk12 + 신규 5무기(ruin_maul·wind_claws·blood_tower_shield·avarice_scales·halo_wheel: w_·hw_)
   + 욕망의 화신 Q 슬롯 제단 스프라이트(fx_slot_altar·fx_slot_crown·fx_slot_chalice·fx_slot_skull)를 `images`/`images --edit` 로 뽑는다.
   시안: work/murim-shots/no_return_extreme_str_spd_preview.png · no_return_extreme_3_rework_preview.png · no_return_desire_avatar_v2_preview.png
   사용법:
     python3 tools/gen_v259_art.py [--workers=N] [--force] [job ...]     (hero:* / w:* / fx:* 먼저 → --finalize → 나머지)
     python3 tools/gen_v259_art.py --finalize                            (hero_raw→art_src/<cls>.webp+edit base, w_raw→art_src/v231/w_<wt>.webp, fx_raw→art_src/v259/fx_slot_*.webp)
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))          # /workspace
OUT = os.path.join(WS, 'work', 'murim-shots', 'v259')
VRAW = os.path.join(BASE, 'art_src', 'v259_raw')
EDIT = os.path.join(BASE, 'art_src', 'v221', 'edit')
V231 = os.path.join(BASE, 'art_src', 'v231')
V259 = os.path.join(BASE, 'art_src', 'v259')
os.makedirs(OUT, exist_ok=True); os.makedirs(VRAW, exist_ok=True); os.makedirs(V259, exist_ok=True)

sys.path.insert(0, os.path.join(BASE, 'tools'))
from gen_v251_sheets import HW_STYLE, HW_TAIL, ONE, LEATH_G, IRON_G, PALE_H  # noqa: F401

NEW_CLS = ['ruin_avatar', 'gale_avatar', 'immortal_avatar', 'desire_avatar', 'mind_avatar']
NEW_W = ['ruin_maul', 'wind_claws', 'blood_tower_shield', 'avarice_scales', 'halo_wheel']
NEW_FX = ['fx_slot_altar', 'fx_slot_crown', 'fx_slot_chalice', 'fx_slot_skull']

CLASSES = {
  'ruin_avatar': ('a colossal avatar of ruin, a hulking destroyer in massive blackened obsidian plate armor: a brutal dark iron war-helm crowned with two huge curved black demon horns sweeping upward, '
                  'a glowing molten orange-red eye slit visor, heavy spiked black steel shoulder pauldrons and segmented gauntlets, thick iron chains wrapped criss-cross around the chest and arms '
                  'with links glowing with fiery molten orange light, a tattered charred dark loincloth and ragged crimson cloth hangings from a spiked iron belt, heavy spiked obsidian-plated boots'),
  'gale_avatar': ('a swift avatar of the gale, a lean wind assassin: a ragged dark navy-black hood with a long trailing teal-cyan tattered scarf wrapped around the neck and streaming behind, '
                  'a shadowed hooded face with two glowing bright cyan eyes, a tattered dark charcoal sleeveless hooded mantle with teal cloth wraps, leather chest straps and buckles, '
                  'dark teal cloth wrapped forearm bracers with no blades, torn dark agile trousers with knee wraps, light worn leather boots'),
  'immortal_avatar': ('an immortal bulwark avatar, a massive plain iron knight with NO horns: a rounded rusted iron great-helm with a narrow T-shaped visor slit glowing with two red eyes, '
                      'heavy dinted blood-stained steel plate armor covering the whole body, dirty blood-soaked white linen bandages wrapped tightly around the chest, shoulders, arms and legs over the armor, '
                      'a tattered dark red cloth skirt hanging from a heavy iron-buckled belt, thick iron gauntlets and heavy iron-plated boots'),
  'desire_avatar': ('a sinister medieval lord of greed, the avatar of desire: a deep crimson-red hooded noble mantle with rich gold trim, an ornate crimson half-face mask with glowing golden eyes, '
                    'a gold-embroidered hood, heavy gold chains with gold coins and skull medallions draped across the chest, a crimson-and-gold patterned noble robe and a long flowing dark crimson cape, '
                    'a wide gold-buckled belt with a coin pouch, dark leather boots with gold accents'),
  'mind_avatar': ('a serene avatar of enlightenment, a small hooded holy monk priestess: a pure white hooded robe with golden embroidery and a hanging gold-trimmed stole, '
                  'a clean white cloth blindfold wrapped over the eyes, a calm pale serene face, a golden circular lamp-ring halo with radiant points floating above and behind the head, '
                  'white-and-gold wide sleeves, a brown rope belt with gold beads, a white flowing robe hem and simple sandals'),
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

CLASS_FAMILY = {'ruin_avatar': 'heavy', 'gale_avatar': 'twin', 'immortal_avatar': 'heavy', 'desire_avatar': 'heavy', 'mind_avatar': 'cast'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']

OWN_ATK = {
  'ruin_avatar': FAM_PROMPTS['heavy'],
  'gale_avatar': EMPTY + "The 12 frames show a FAST TWIN CLAW SLASH COMBO mimed with empty hands: frame 1 crouched agile stance, right arm leading; frame 2 pull the right arm back; frame 3 right-hand swipe claw slash across the front with a forward lunge; frame 4 retract and coil; frame 5 left arm pulls back; frame 6 left-hand swipe claw slash across the front; frame 7 both arms cross low; frames 8-9 both arms lunge forward and cross-slash in a flurry of quick cuts; frame 10 hold the cross follow-through; frame 11 recover to guard; frame 12 back to the crouched stance. Fast agile wind-like slashes, scarf streaming.",
  'immortal_avatar': EMPTY + "The 12 frames show a TOWER SHIELD BASH attack mimed with empty hands: frame 1 wide planted braced stance, left arm raised in front like bracing a huge shield, right hand closed behind; frame 2 crouch and coil behind the left arm; frame 3 lean back gathering momentum; frames 4-5 ram forward with the left shoulder and forearm in a heavy shield bash lunge, body driving forward; frame 6 full follow-through of the bash; frames 7-8 hold the braced follow-through; frames 9-10 pull back and recover; frame 11 return to the braced guard; frame 12 stance. Heavy armored forward shove, cape flaring.",
  'desire_avatar': EMPTY + "The 12 frames show a GOLDEN SCALE STAFF SWEEP attack mimed with both empty hands: frame 1 elegant noble stance; frame 2 both hands grip together at the right hip; frame 3 lift the hands back over the right shoulder, torso twisting; frame 4 full windup high behind the shoulder; frame 5 hanging pause; frame 6 heavy wide diagonal sweep down and across the front with a deep lunge; frame 7 low follow-through with the arms swung across to the left, cape swirling; frame 8 hold; frame 9 rise and recover; frame 10 drag the hands back; frame 11 guard; frame 12 stance. Broad heavy sweep, cape furling.",
  'mind_avatar': FAM_PROMPTS['cast'],
}

# ---------------- 신규 무기 w_ 프롬프트 ----------------
W_STYLE = (" Painterly hand-painted dark fantasy game weapon art in the style of Darkest Dungeon, thick bold black ink outline, "
           "dark gothic 2D cel shading with hard shadow shapes, worn scratched metal with rust and dried blood stains, muted grim palette, "
           "no hands, no character, no text.")
W_GREEN = (" Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no frame, no watermark, "
           "the whole weapon fully visible and centered with margin around it, crisp game asset.")
W_SIDE = " Laid horizontally in side view, the grip/handle is on the LEFT side, the striking end points to the RIGHT."
W_SPEC = {
  'ruin_maul': ("A colossal black obsidian maul warhammer: a long thick dark iron-bound shaft with a blood-red leather wrapped grip and iron pommel spike on the LEFT, "
                "an enormous blocky jagged obsidian hammer head studded with sharp black crystal spikes and glowing molten orange lava cracks at the RIGHT end." + W_SIDE),
  'wind_claws': ("A swift three-bladed wind claw katar: a dark teal leather wrapped forearm bracer with buckled straps on the LEFT, "
                 "three long curved glowing cyan-teal talon blades fanned out and pointing to the RIGHT, faint wind wisps trailing around the blades."),
  'blood_tower_shield': ("A massive blood-soaked iron tower shield seen from the front three-quarter view: a tall thick gothic dark steel tower shield with a deep blood-red painted face, "
                         "a pale bone-white tower emblem in the middle, many long black iron thorns and rivets studded all over its face and rim, heavy battle scars and dried blood stains, "
                         "a thick iron grip handle and arm strap protruding on its LEFT side."),
  'avarice_scales': ("An ornate golden balance scale staff: a long dark wood-and-gold shaft with a blood-red wrapped grip and spiked gold butt on the LEFT, "
                     "an elaborate spiked golden balance beam on the RIGHT with two hanging gold pans on gold chains — one pan overflowing with shining gold coins, "
                     "the other pan holding a pale skull — gold coins and red gems dangling from the chains." + W_SIDE),
  'halo_wheel': ("An ornate floating golden holy mandala halo wheel: a large circular golden ring wheel inscribed with sacred runes and radiating sun-ray spikes around its rim, "
                 "a glowing white-gold sun-eye emblem in the center, layered concentric golden rings with small white gems and delicate filigree, "
                 "a small golden handle bracket on the LEFT rim where it is held." + W_SIDE),
}

HW_SPEC = {
  'ruin_maul': (IRON_G, "grip the wrapped shaft of the colossal obsidian maul with one hand about a third of the way in from the pommel end"),
  'wind_claws': (LEATH_G, "a big armored gauntlet fist gripping the rear rim of the teal bracer at its far LEFT (rear) end: the fingers curl around the open cuff rim, the back of the hand and knuckles face the viewer, the wrist is cut off cleanly at the left. The fist sits on the LEFT side of the bracer and sticks out WELL BEYOND the bracer's left outline; the three cyan blades still extend to the right"),
  'blood_tower_shield': (IRON_G, "grip the iron handle on the LEFT side of the massive spiked tower shield with one hand"),
  'avarice_scales': (LEATH_G, "grip the wrapped dark shaft of the golden balance scale staff with one hand about a third of the way up from the butt end"),
  'halo_wheel': (PALE_H, "grip the small golden handle bracket on the LEFT rim of the golden holy mandala halo wheel with one hand"),
}

# ---------------- 욕망의 화신 Q 「욕망의 태엽 슬롯」 스프라이트 ----------------
GREEN = (" Solid flat pure chroma green background (#00FF00) everywhere, edge to edge, no scenery, no ground, no floor, "
         "no characters, no skeletons, no text, no labels, no borders, no frame, no watermark, "
         "the whole object fully visible and centered with generous green margin around it.")
INK = (" Painterly hand-drawn dark fantasy game VFX sprite, thick bold black ink outline, gritty 2D cel shading with hard shadow "
       "shapes, dark muted gothic palette, detailed worn textures, in the style of Darkest Dungeon.")
FX_SPEC = {
  'fx_slot_altar': dict(max_h=560, q=90, prompt=(
      "A sinister medieval gothic clockwork slot machine altar: a tall arched black-iron cathedral shrine shaped like a slot machine cabinet, "
      "three round reel windows in a horizontal row across the middle glowing warm gold inside, a spiked iron crown and pointed gothic spires on top, "
      "exposed brass clockwork gears in the top arch, glowing crimson rune letters carved along the iron frame, "
      "a heavy brass lever with a bone handle on its right side, riveted dark iron plates stained with dried blood and trimmed with worn gold, "
      "a small heap of old gold coins at its base, front view." + INK + GREEN)),
  'fx_slot_crown': dict(max_h=230, q=90, prompt=(
      "A gleaming golden royal crown emblem: a heavy three-pointed gold crown with sharp spiked points, red jewels and a dark iron band, "
      "bright golden shine, front view, centered, symmetrical, game emblem icon." + INK + GREEN)),
  'fx_slot_chalice': dict(max_h=230, q=90, prompt=(
      "A jeweled golden gothic chalice goblet emblem overflowing with dark red blood: an ornate gold goblet studded with red gems, "
      "front view, centered, symmetrical, game emblem icon." + INK + GREEN)),
  'fx_slot_skull': dict(max_h=230, q=90, prompt=(
      "A bleached white human skull emblem: a cracked pale bone skull facing forward with dark hollow eye sockets and a jagged grinning jaw, "
      "front view, centered, symmetrical, game emblem icon." + INK + GREEN)),
}

# ---------------- 경로 ----------------
def out_path(kind, name, fam=None):
    if kind == 'hero': return os.path.join(VRAW, 'hero_%s_raw.png' % name)
    if kind == 'w':    return os.path.join(VRAW, 'w_%s_raw.png' % name)
    if kind == 'fx':   return os.path.join(VRAW, '%s_raw.png' % name)
    if kind == 'hw':   return os.path.join(OUT, 'hw_%s_raw.png' % name)
    if kind == 'walk': return os.path.join(OUT, 'walk12_%s.png' % name)
    if kind == 'own':  return os.path.join(OUT, 'atk12_%s.png' % name)
    if kind == 'atk':  return os.path.join(OUT, 'atk12_%s_%s.png' % (name, fam))
    raise ValueError(kind)

def jobs():
    out = []
    for c in NEW_CLS: out.append(('hero:%s' % c, 'hero', c, None))
    for w in NEW_W: out.append(('w:%s' % w, 'w', w, None))
    for f in NEW_FX: out.append(('fx:%s' % f, 'fx', f, None))
    for c in NEW_CLS:
        out.append(('%s:walk' % c, 'walk', c, None))
        out.append(('%s:own' % c, 'own', c, None))
        for f in VARIANT_FAMS:
            if f == CLASS_FAMILY[c]: continue
            out.append(('%s:%s' % (c, f), 'atk', c, f))
    for w in NEW_W: out.append(('%s:hw' % w, 'hw', w, None))
    return out

def prompt_for(kind, name, fam):
    if kind == 'hero': return CLASSES[name] + STYLE
    if kind == 'walk': return PREFIX.format(desc=CLASSES[name]) + WALK + SUFFIX
    if kind == 'own':  return PREFIX.format(desc=CLASSES[name]) + OWN_ATK[name] + SUFFIX
    if kind == 'atk':  return PREFIX.format(desc=CLASSES[name]) + FAM_PROMPTS[fam] + SUFFIX
    if kind == 'w':    return W_SPEC[name] + W_STYLE + W_GREEN
    if kind == 'fx':   return FX_SPEC[name]['prompt']
    if kind == 'hw':
        glove, action = HW_SPEC[name]
        return (HW_STYLE + "Edit: add " + ONE + " " + glove + ", that " + action + ". "
                + "The fingers wrap around and overlap the front of the handle so the weapon is firmly held in the palm. "
                + "The hand part is drawn as a cut-out part that ends cleanly at the wrist/lower forearm, no body." + HW_TAIL)
    raise ValueError(kind)

def hw_base(wt):
    bd = os.path.join(BASE, 'art_src', 'v232', 'base'); os.makedirs(bd, exist_ok=True)
    out = os.path.join(bd, wt + '_base.png')
    if os.path.exists(out): return out
    im = Image.open(os.path.join(V231, 'w_%s.webp' % wt)).convert('RGBA')
    w, h = im.size; sc = 740.0 / float(max(w, h))
    nw, nh = int(round(w * sc)), int(round(h * sc))
    big = im.resize((nw, nh), Image.LANCZOS)
    CW = CH = 1024
    canvas = Image.new('RGBA', (CW, CH), (0, 255, 0, 255))
    ox = (CW - nw) // 2; oy = max(40, int(CH * 0.5 - nh * 0.62) - 40)
    canvas.alpha_composite(big, (ox, oy))
    canvas.convert('RGB').save(out)
    return out

def run(job, force=False):
    jid, kind, name, fam = job
    dst = out_path(kind, name, fam)
    if os.path.exists(dst) and not force:
        return 'skip'
    pr = prompt_for(kind, name, fam)
    if kind in ('hero', 'w', 'fx'):
        cmd = ['images', pr, '--out', os.path.relpath(dst, WS)]
    elif kind == 'hw':
        base = hw_base(name)
        cmd = ['images', pr, '--edit', os.path.relpath(base, WS), '--out', os.path.relpath(dst, WS)]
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

def key_fx(path, max_h, recolor=None):
    """chroma green → transparent RGBA, crop bbox, resize long edge (v2.5.8 강한 디스필)."""
    import numpy as np
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(r, b); gr = g - mx
    k = np.clip((gr - 4.0) / 28.0, 0.0, 1.0)
    alpha = 1.0 - k
    g2 = np.where(gr > 0, np.minimum(g, mx + 2.0), g)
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
    """hero_raw → art_src/<cls>.webp (긴 변 560px) + edit base, w_raw → art_src/v231/w_<wt>.webp, fx_raw → art_src/v259/fx_slot_*.webp"""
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
    from gen_weapons_v231 import key_image as key_w
    for w in NEW_W:
        raw = os.path.join(VRAW, 'w_%s_raw.png' % w)
        if not os.path.exists(raw): print('w missing', w); continue
        im = key_w(raw)
        im.save(os.path.join(V231, 'w_%s.webp' % w), 'WEBP', quality=88, method=6)
        print('w', w, im.size)
    for k in NEW_FX:
        raw = os.path.join(VRAW, '%s_raw.png' % k)
        if not os.path.exists(raw): print('fx missing', k); continue
        im = key_fx(raw, FX_SPEC[k]['max_h'])
        if im is None: print('EMPTY', k); continue
        im.save(os.path.join(V259, k + '.webp'), 'WEBP', quality=FX_SPEC[k]['q'], method=6)
        bg = Image.new('RGBA', (im.width + 40, im.height + 40), (24, 20, 26, 255))
        bg.alpha_composite(im, (20, 20))
        bg.convert('RGB').save(os.path.join(OUT, k + '_keyed_preview.png'))
        print('fx', k, im.size, os.path.getsize(os.path.join(V259, k + '.webp')) // 1024, 'KB')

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
