#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.6 아트 생성 — 신규 6직업(blood_knight·horn_halberdier·blind_iaido·monster_butcher·blood_brawler·mask_duelist:
   hero·walk12·atk12·계열 변형 atk12) + 신규 2무기(spiral_lance·double_halberd: w_·hw_)를 `images`/`images --edit` 로 뽑는다.
   시안: work/murim-shots/no_return_{lance_only_v3,lance_throw_v2,double_halberd,katana_hero,cleaver_butcher_v4,gauntlet_brawler,rapier_noble_v2}_preview.png
   사용법:
     python3 tools/gen_v256_art.py [--workers=N] [--force] [job ...]     (hero:* / w:* 먼저 → --finalize → 나머지)
     python3 tools/gen_v256_art.py --finalize                            (hero_raw→art_src/<cls>.webp+edit base, w_raw→art_src/v231/w_<wt>.webp)
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))          # /workspace
OUT = os.path.join(WS, 'work', 'murim-shots', 'v256')
VRAW = os.path.join(BASE, 'art_src', 'v256_raw')
EDIT = os.path.join(BASE, 'art_src', 'v221', 'edit')
V231 = os.path.join(BASE, 'art_src', 'v231')
os.makedirs(OUT, exist_ok=True); os.makedirs(VRAW, exist_ok=True)

sys.path.insert(0, os.path.join(BASE, 'tools'))

NEW_CLS = ['blood_knight', 'horn_halberdier', 'blind_iaido', 'monster_butcher', 'blood_brawler', 'mask_duelist']
NEW_W = ['spiral_lance', 'double_halberd']

# ---------------- 직업 설명 (시안 기반·맨손 빈손) ----------------
CLASSES = {
  'blood_knight': ('a grim blood-sworn oath knight: a battered silver-steel bucket great-helm with a narrow glowing crimson visor eye slit and a crack across the faceplate, '
                   'heavy scarred plate armor stained with dried blood, a tattered blood-red scarf wrapped around the neck trailing behind as a ragged half-cape, '
                   'two broken arrows stuck in the left shoulder pauldron, spiked round pauldrons, an iron-buckled belt with a ragged dark tabard hanging between the legs, '
                   'worn armored gauntlets and steel-plated boots'),
  'horn_halberdier': ('a towering black-horned halberdier knight: a dark rusted iron great-helm crowned with two huge curved black ram horns sweeping up from the sides, '
                      'a narrow dark visor slit, heavy dark spiked iron plate armor with small yellowed skull trophies chained on the chest and belt, '
                      'a tattered crimson-black cape hanging from the shoulders, a ragged cloth strip skirt, dark armored gauntlets and heavy iron boots'),
  'blind_iaido': ('a blind wandering iaido swordsman: messy shoulder-length dark brown-black hair, a dirty blood-stained dark red cloth blindfold wrapped tightly over the eyes, '
                  'a stern scarred pale jaw with stubble, a tattered deep red scarf around the neck with long ragged trailing ends, '
                  'a worn tattered dark brown-black kimono haori coat with frayed hem over a dark undershirt, wrapped cloth forearm guards, a knotted rope belt, '
                  'dark torn hakama trousers and worn straw-and-leather sandals'),
  'monster_butcher': ('a hulking hooded monster butcher: a ragged stitched burlap sack hood with a rough sewn seam over the crown and torn eyeholes, '
                      'a bulky masked face with a stitched leather mouth cover showing a grim jaw and wild pale eyes under the hood, '
                      'a filthy blood-soaked brown leather butcher\'s apron with a chest bib and crossed straps, dangling iron meat hooks and chains on the belt, '
                      'torn dark short-sleeved tunic, thick buckled leather forearm bracers, bloody cloth wraps, heavy worn leather boots'),
  'blood_brawler': ('a muscular blood-stained brawler: short spiky dark brown hair, a scarred rugged face with a black eye and heavy brow, '
                    'a thick battered iron collar shackle bolted around the neck with a short broken chain hanging from it, '
                    'a torn dark leather sleeveless vest hanging open over a bare muscular chest with old scars, chains and spiked leather wraps wound around both forearms and wrists, '
                    'a thick leather belt with a skull buckle, dark torn patched trousers, iron-spiked leather boots'),
  'mask_duelist': ('a chibi masked ballroom duelist noble: a wide dark wide-brimmed cavalier hat with a large crimson feather plume, '
                   'a white porcelain masquerade half-mask with gold trim and a glowing crimson eye slit, long black hair tied back with a crimson ribbon, '
                   'a short crimson half-cape with gold embroidery over one shoulder, a dark navy-black tailored noble coat with gold buttons, high collar and tails, '
                   'a white ruffled cravat with a ruby brooch, a wide leather belt with a rapier scabbard strap, dark trousers and tall leather boots'),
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
          "centered in its own cell, evenly spaced, facing slightly right front three-quarter view.")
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

CLASS_FAMILY = {'blood_knight': 'thrust', 'horn_halberdier': 'heavy', 'blind_iaido': 'lash',
                'monster_butcher': 'heavy', 'blood_brawler': 'twin', 'mask_duelist': 'thrust'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']

OWN_ATK = {
  'blood_knight': FAM_PROMPTS['thrust'],
  'horn_halberdier': EMPTY + "The 12 frames show a HEAVY DOUBLE-CRESCENT HALBERD SWING attack mimed with both empty hands: frame 1 stance; frame 2 both hands grip together at the hip; frame 3 swing the arms back to the right side, torso twisting; frame 4 full windup high over the right shoulder, back arched; frame 5 hanging pause at the top; frame 6 heavy diagonal sweep down and across the front with a deep forward lunge; frame 7 low crouched follow-through with the arms swung across to the left; frame 8 hold the follow-through; frame 9 rise and begin to recover; frame 10 drag the hands back and up; frame 11 guard; frame 12 stance. Huge wide crescent arc, heavy weight and commitment.",
  'blind_iaido': EMPTY + "The 12 frames show an IAIDO BLIND-SLASH attack mimed with empty hands: frame 1 deep crouched iaido ready stance, right hand hovering at the left hip as if on a sheathed hilt; frame 2 sink lower, coiled, blindfolded head bowed; frame 3 tiny coil; frame 4 hold; frame 5 explosive draw-slash - the right arm sweeps from the left hip up and across to the far right in a wide fast arc, body lunging forward, scarf flying; frame 6 full follow-through with the arm extended to the right; frame 7 hold the follow-through; frame 8 begin to straighten; frame 9 bring the arm back across the body; frame 10 slide the hand back to the left hip as if sheathing; frame 11 settle into the crouched stance; frame 12 back to the iaido ready stance.",
  'monster_butcher': EMPTY + "The 12 frames show a BUTCHER CLEAVER CHOP attack mimed with both empty hands: frame 1 hunched stance; frame 2 both hands grip together low at the hip; frame 3 lift both hands up to the right shoulder; frame 4 full high windup behind the head; frame 5 hanging pause at the top; frame 6 heavy chopping smash straight down in front with a deep forward lunge; frame 7 deep crouch follow-through; frame 8 hold low; frame 9 rise; frame 10 drag the hands back up; frame 11 guard; frame 12 stance.",
  'blood_brawler': EMPTY + "The 12 frames show a FAST PUNCH COMBO attack mimed with empty hands: frame 1 crouched boxing stance, both fists up; frame 2 right fist pulls back; frame 3 right straight punch forward with a forward lunge; frame 4 retract; frame 5 left fist pulls back; frame 6 left hook punch forward; frame 7 retract; frame 8 both fists pull back; frames 9-10 heavy right haymaker smash forward with the whole body twisting; frame 11 recover fists to guard; frame 12 back to crouched boxing stance.",
  'mask_duelist': EMPTY + "The 12 frames show a RAPIER LUNGE THRUST attack mimed with empty hands: frame 1 elegant ready stance, left hand tucked behind the back like a duelist; frame 2 pull the right arm back to the hip, leaning back; frames 3-4 explosive long forward lunge thrust with the right arm straight and the front leg deep bent; frames 5-7 hold the extended lunge; frames 8-9 draw the arm back and recover upright; frame 10 step back; frame 11 back to the stance; frame 12 return to ready stance.",
}

# ---------------- 신규 무기 w_ 프롬프트 ----------------
W_STYLE = (" Painterly hand-painted dark fantasy game weapon art in the style of Darkest Dungeon, thick bold black ink outline, "
           "dark gothic 2D cel shading with hard shadow shapes, worn scratched metal with rust and dried blood stains, muted grim palette, "
           "no hands, no character, no text.")
W_GREEN = (" Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no frame, no watermark, "
           "the whole weapon fully visible and centered with margin around it, crisp game asset.")
W_SIDE = " Laid horizontally in side view, the grip/handle is on the LEFT side, the striking end points to the RIGHT."
W_SPEC = {
  'spiral_lance': ("A massive blood-red spiral lance spear: a long dark wooden shaft wrapped in blood-red cord grip with an iron butt spike on the LEFT, "
                   "a round steel guard collar, and a huge tapering conical drill-like lance head of twisted silver-steel spiraling like a corkscrew screw-drill "
                   "with faint glowing blood-red helical grooves and dried blood at its razor tip, pointing to the RIGHT." + W_SIDE),
  'double_halberd': ("A huge blood-stained double-crescent halberd polearm: a long dark wooden shaft with a blood-red wrapped grip and iron butt spike on the LEFT, "
                     "twin large curved silver-steel crescent moon axe blades on both sides of a long central spear point, chipped notched edges with dried blood, "
                     "tattered red cloth strips tied just under the head, the crescent blades and spear point on the RIGHT." + W_SIDE),
}

from gen_v251_sheets import HW_STYLE, HW_TAIL, ONE, LEATH_G, IRON_G
HW_SPEC = {
  'spiral_lance': (IRON_G, "grip the dark wooden shaft of the spiral lance just behind the round steel guard collar at the base of the huge spiral drill head"),
  'double_halberd': (IRON_G, "grip the wrapped dark wooden shaft of the double-crescent halberd with one hand about a third of the way up from the butt end"),
}

# ---------------- 경로 ----------------
def out_path(kind, name, fam=None):
    if kind == 'hero': return os.path.join(VRAW, 'hero_%s_raw.png' % name)
    if kind == 'w':    return os.path.join(VRAW, 'w_%s_raw.png' % name)
    if kind == 'hw':   return os.path.join(OUT, 'hw_%s_raw.png' % name)
    if kind == 'walk': return os.path.join(OUT, 'walk12_%s.png' % name)
    if kind == 'own':  return os.path.join(OUT, 'atk12_%s.png' % name)
    if kind == 'atk':  return os.path.join(OUT, 'atk12_%s_%s.png' % (name, fam))
    raise ValueError(kind)

def jobs():
    out = []
    for c in NEW_CLS: out.append(('hero:%s' % c, 'hero', c, None))
    for w in NEW_W: out.append(('w:%s' % w, 'w', w, None))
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
    if kind == 'hero' or kind == 'w':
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

def finalize():
    """hero_raw → art_src/<cls>.webp (긴 변 560px) + art_src/v221/edit/base_<cls>.png, w_raw → art_src/v231/w_<wt>.webp (긴 변 320px)."""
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
