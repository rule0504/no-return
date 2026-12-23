#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6.4 아트 생성 — 41번째 신규 직업 「불탄 대장간 견습공」(burnt_blacksmith) + 무기 「달궈진 쐐기 망치」(cross_peen_hammer)
   + 42번째 신규 직업 「성당 시계탑 시계지기」(clock_keeper) + 무기 「성당 대분침」(cathedral_clock_hand).
   hero·walk12·atk12·계열 변형 atk12 + w_·hw_ 를 `images`/`images --edit` 로 뽑는다.
   시안: work/murim-shots/no_return_blacksmith_apprentice_v2.png / no_return_clockhand_fencer_v6.png
   사용법:
     python3 tools/gen_v264_art.py [--workers=N] [--force] [job ...]     (hero:* / w:* 먼저 → --finalize → 나머지)
     python3 tools/gen_v264_art.py --finalize                            (hero_raw→art_src/<cls>.webp+edit base, w_raw→art_src/v231/w_<wt>.webp)
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))          # /workspace
OUT = os.path.join(WS, 'work', 'murim-shots', 'v264')
VRAW = os.path.join(BASE, 'art_src', 'v264_raw')
EDIT = os.path.join(BASE, 'art_src', 'v221', 'edit')
V231 = os.path.join(BASE, 'art_src', 'v231')
os.makedirs(OUT, exist_ok=True); os.makedirs(VRAW, exist_ok=True)

sys.path.insert(0, os.path.join(BASE, 'tools'))
from gen_v251_sheets import HW_STYLE, HW_TAIL, ONE, LEATH_G, IRON_G, PALE_H, HEAVY_G, BAND_G  # noqa: F401

NEW_CLS = ['burnt_blacksmith', 'clock_keeper']
NEW_W = ['cross_peen_hammer', 'cathedral_clock_hand']

CLASSES = {
  'burnt_blacksmith': ('a young burnt blacksmith apprentice, stocky and muscular: short messy dark brown hair, a soot-smeared dirty pale face with a grim determined expression, '
                       'strong jaw and thick brows, dirty grey cloth bandage wraps around both muscular bare forearms, '
                       'a ragged sleeveless grey-brown tunic under a scorched dark brown leather blacksmith apron with burn holes and iron rivets, '
                       'a thick leather belt with a plain iron buckle and a small leather pouch, ragged dark leather trousers and heavy worn work boots'),
  'clock_keeper': ('a slender young medieval cathedral clock keeper: a dark charcoal hooded long coat with the hood pulled up over messy dark hair and a pale sharp face, '
                   'a single round brass monocle lens with a clockwork rim over his right eye, leather chest straps with small brass buckles, '
                   'a belt hung with pouches, old brass keys and small round brass clock weights, dark brown leather gloves, '
                   'tattered dark coat hems and worn leather boots'),
}

STYLE = (" Dark fantasy game character portrait in the style of Darkest Dungeon, cute chibi 2.5-head-tall stocky proportions, "
         "thick bold black ink outline, painterly dark gothic cel shading with hard shadow shapes, muted grim palette, "
         "tattered stained clothing, detailed worn textures. NO magic, NO glow, NO aura, pure plain steel and worn leather. "
         "Full body from head to boots, standing in a neutral idle pose, "
         "facing three-quarter to the right, BOTH HANDS EMPTY and hanging at the sides, NO weapon, no props in hands. "
         "Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no cast shadow, no frame, no text, "
         "character fully visible and centered with generous green margin around it.")

PREFIX = ("Sprite animation sheet, 6 columns x 2 rows grid = 12 separate frames of the SAME chibi 2.5-head-tall dark fantasy character "
          "from the reference image: {desc}. Keep the exact character design, proportions, colors and chunky bold black ink outline + "
          "2D cel shading of the reference. NO magic, NO glow, NO aura. "
          "Replace the background with flat pure chroma-key green #00FF00 everywhere, edge to edge, "
          "no ground, no shadow, no text, no labels, no borders, no grid lines. ")
SUFFIX = (" Reading order left to right: top row frames 1-6, bottom row frames 7-12. Every frame the full character is visible, same scale, "
          "centered in its own cell, evenly spaced, facing slightly right front three-quarter view. "
          "Leave clear empty green space between neighboring frames; characters must never touch or overlap each other.")
EMPTY = "Both hands are completely EMPTY, no weapons, no weapon drawn. "

WALK = EMPTY + ("The 12 frames show a looping 12-frame WALK CYCLE toward the right: frame 1 right-foot-forward contact pose, opposite arm swings forward; "
                "frame 2 down pose, body dips lowest; frame 3 passing pose, legs together, body rises; frame 4 up pose, body at its highest; "
                "frame 5 left foot reaches forward; frame 6 left-foot-forward contact pose; frame 7 down pose; frame 8 passing pose, body rises; "
                "frame 9 up pose, body highest; frame 10 right foot reaches forward; frame 11 near contact; frame 12 back to the starting pose. "
                "Apron, hooded coat and straps sway with every step, arms swing naturally.")

FAM_PROMPTS = {
  'heavy': EMPTY + "The 12 frames show a HEAVY WEAPON OVERHEAD SLAM mimed with both empty hands: frame 1 stance; frame 2 both hands grip together low in front of the hip; frame 3 lift both hands overhead as the body rises; frame 4 full high windup, back arched, both arms raised high overhead; frame 5 hanging pause at the top, body coiled; frame 6 SLAM straight down in front with a deep forward lunge, both hands striking the ground; frame 7 deep crouch follow-through, apron and coat flaring; frame 8 hold the low crouch; frame 9 push off and rise; frame 10 drag the hands back up; frame 11 pulling back to guard; frame 12 stance. Huge overhead arc, heavy weight and commitment.",
  'thrust': EMPTY + "The 12 frames show a LONG SPEAR / HALBERD THRUST attack animation with empty hands miming a two-handed polearm: frame 1 ready stance, both hands stacked at the right hip like gripping a shaft; frame 2 pull back and coil the torso; frames 3-4 explosive forward lunge, both arms straightening toward the right in a long thrust, front leg deep lunge; frames 5-7 hold the extended thrust pose with the back leg dragging, coat streaming behind; frames 8-9 wrench the arms back and recover; frames 10-12 step back to ready stance. Strong horizontal lunge shift, streaming coat.",
  'gun': EMPTY + "The 12 frames show a GUN AIM-AND-FIRE WITH RECOIL animation mimed with empty hands: frame 1 relaxed stance; frame 2 right arm thrusts straight out forward at shoulder height, left hand steadying under it, body leaning in, aiming down the arm; frame 3 muzzle kick - arms snap UP from recoil, torso jolting back; frame 4 settle back on target; frame 5 second recoil kick, arms snap up again; frame 6 re-aim; frame 7 third recoil kick; frames 8-9 both hands steady forward holding the aim; frame 10 big final recoil kick, coat billowing back; frames 11-12 lower arms and return to relaxed stance. Sharp aim-recoil-aim rhythm, dramatic backward lean on each shot.",
  'cast': EMPTY + "The 12 frames show a SPELL CASTER CHANNELING AND RELEASE animation with empty hands: frame 1 calm stance; frames 2-3 both hands rise in front of the chest, palms cupped together over an unseen orb; frame 4 lift both arms high overhead, back arching, coat spreading; frame 5 gather power, crouching slightly, elbows pulled in; frames 6-7 thrust both palms forward to the right in a release gesture, body leaning forward, coat blown back; frames 8-9 sustain the cast, arms fully extended, trembling; frames 10-11 sweep arms apart and draw them back to the chest; frame 12 return to calm stance. Flowing arm gestures like an arcane incantation.",
}

CLASS_FAMILY = {'burnt_blacksmith': 'heavy', 'clock_keeper': 'thrust'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']

OWN_ATK = {
  'burnt_blacksmith': EMPTY + "The 12 frames show a BRUTAL TWO-HANDED FORGE HAMMER SMASH attack animation mimed with both empty hands: "
    "frame 1 wide braced stance, both fists together; frame 2 both hands grip low at the right hip; frame 3 swing the clasped hands back over the right shoulder, torso twisting; "
    "frame 4 full high windup behind the shoulder, back arched; frame 5 hanging pause, coiled; "
    "frame 6 explosive diagonal crushing smash down and across the front with a deep forward lunge, both hands slamming low; "
    "frame 7 heavy low follow-through, apron and shoulders flaring; frame 8 hold the low crouch; frame 9 drag the hands back up; "
    "frame 10 recovering to guard; frame 11 guard stance; frame 12 wide braced stance. Mighty blacksmith hammer blows, plain physical force, no glow, no magic.",
  'clock_keeper': EMPTY + "The 12 frames show a RAPID FENCING THRUST AND QUICK SLASH attack animation mimed with the right empty hand as a one-handed sword (left arm held back for balance): "
    "frame 1 poised slim fencing stance, right hand raised; frame 2 draw the right hand back to the hip, torso turning; frame 3 explosive straight thrust forward to the right with a deep forward lunge; "
    "frame 4 pull the hand back quickly; frame 5 second rapid thrust forward; frame 6 recover the wrist; frame 7 quick diagonal downward slash across the front; "
    "frame 8 follow-through low, coat flaring; frame 9 snap back to guard; frame 10 poised guard; frame 11 slight recoil; frame 12 poised fencing stance. "
    "Crisp fast clockwork-like precision, no glow, no magic.",
}

# ---------------- 신규 무기 w_ 프롬프트 ----------------
W_STYLE = (" Painterly hand-painted dark fantasy game weapon art in the style of Darkest Dungeon, thick bold black ink outline, "
           "dark gothic 2D cel shading with hard shadow shapes, worn scratched metal with rust and dried blood stains, muted grim palette, "
           "no hands, no character, no text, no magic aura, no magical glow.")
W_STYLE_HOT = (" Painterly hand-painted dark fantasy game weapon art in the style of Darkest Dungeon, thick bold black ink outline, "
               "dark gothic 2D cel shading with hard shadow shapes, worn scratched metal with soot, rust and dried blood stains, muted grim palette, "
               "no hands, no character, no text, no magic aura — only the heat of red-hot forged metal glowing inside the hammer head. ")
W_GREEN = (" Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no frame, no watermark, "
           "the whole weapon fully visible and centered with margin around it, crisp game asset.")
W_SIDE = " Laid horizontally in side view, the grip/handle is on the LEFT side, the striking end points to the RIGHT."
W_SPEC = {
  'cross_peen_hammer': ("A massive blacksmith's cross-peen forging hammer: a long dark soot-scarred wooden handle wrapped with worn leather near the grip on the LEFT, "
                        "a huge scorched black-iron hammer head on the RIGHT with one side a flat square striking face and the opposite side a pointed wedge-shaped cross-peen, "
                        "the hammer head glowing red-hot with bright orange-red heat cracks and tiny embers along its edges, "
                        "burnt soot, scratches and a few dried blood stains; the glowing hammer head is on the RIGHT." + W_SIDE),
  'cathedral_clock_hand': ("A giant cathedral clock hand torn from a broken clock tower: a long straight sword-like iron clock pointer with a single arrowhead barbed tip like a clock hand, "
                           "aged brass and black iron, ornate openwork filigree cutouts and rivets running along the blade, "
                           "a large circular brass hub ring with a round hole at the base on the LEFT, weathered, scratched, slightly bent, with dried blood stains; "
                           "the long pointed blade tip points to the RIGHT." + W_SIDE),
}

HW_SPEC = {
  'cross_peen_hammer': (LEATH_G, "grip the worn leather-wrapped wooden handle of the glowing cross-peen forging hammer with one hand about one third of the way in from the LEFT pommel end, on the leather-wrapped grip section well away from the glowing hammer head, the other arm not shown; only the hand and a short wrist bracer stub — cut off cleanly right behind the leather wrist bracer, no long forearm, no sleeve cuff, no belt buckle"),
  'cathedral_clock_hand': (LEATH_G, "grip the dark wrapped shaft of the giant cathedral clock hand with one hand just behind the brass hub ring, the other arm not shown"),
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
    if kind == 'w':
        st = W_STYLE_HOT if name == 'cross_peen_hammer' else W_STYLE
        return W_SPEC[name] + st + W_GREEN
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
    if kind in ('hero', 'w'):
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
    """hero_raw → art_src/<cls>.webp (긴 변 560px) + edit base, w_raw → art_src/v231/w_<wt>.webp"""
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
