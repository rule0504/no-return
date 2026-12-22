#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.4 아트 생성 — 신규 23번째 직업 `cursed_tailor`(저주 재단사: hero·walk12·atk12·계열 변형 3종) +
   신규 32번째 공용 무기 `giant_shears`(고딕 대가위: w_·hw_)를 `images` / `images --edit` 로 뽑아 크로마키 처리한다.
   시안: work/murim-shots/no_return_giant_shears_v4_preview.png
   사용법: python3 tools/gen_v254_art.py [--workers=N] [--force] [job ...]
     job 예: hero:cursed_tailor  cursed_tailor:walk  cursed_tailor:own  cursed_tailor:thrust  w:giant_shears  giant_shears:hw
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))          # /workspace
OUT = os.path.join(WS, 'work', 'murim-shots', 'v254')
VRAW = os.path.join(BASE, 'art_src', 'v254_raw')
EDIT = os.path.join(BASE, 'art_src', 'v221', 'edit')
os.makedirs(OUT, exist_ok=True); os.makedirs(VRAW, exist_ok=True)

sys.path.insert(0, os.path.join(BASE, 'tools'))

NEW_CLS = ['cursed_tailor']
NEW_W = ['giant_shears']

# ---------------- 직업 설명 (시안: no_return_giant_shears_v4_preview — 인간형 창백한 맨얼굴) ----------------
CLASSES = {
  'cursed_tailor': ('human cursed tailor: a pale gaunt bare HUMAN face with NO mask and NO doll face, heavy dark circles under sharp cold narrow eyes, '
                    'a thin red thread scar stitched across one cheek, messy tousled black hair falling over the forehead, '
                    'a dark Victorian high-collared long tailor coat with tattered stained hem, dark waistcoat and a ragged off-white cravat, '
                    'three spools of blood-red thread tucked on the left shoulder and a long yellow measuring tape draped over the shoulder and hanging down, '
                    'buckled dark leather belt with a small measuring-tape roll and thread pouches, dark brown leather gloves, '
                    'dark trousers and worn leather boots'),
}

STYLE = (" Dark fantasy game character portrait in the style of Darkest Dungeon, cute chibi 2.5-head-tall stocky proportions, "
         "thick bold black ink outline, painterly dark gothic cel shading with hard shadow shapes, muted grim palette, "
         "tattered stained clothing, detailed worn textures. Full body from head to boots, standing in a neutral idle pose, "
         "facing three-quarter to the right, BOTH HANDS EMPTY and hanging at the sides, NO weapon, no props in hands. "
         "Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no cast shadow, no frame, no text, "
         "character fully visible and centered with generous green margin around it.")

# ---------------- 6x2 시트 프롬프트 (gen_v253_art 와 동일 규칙) ----------------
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
                "Long tailor coat tails, measuring tape and thread spools sway with every step, arms swing naturally.")

FAM_PROMPTS = {
  'thrust': EMPTY + "The 12 frames show a LONG SPEAR / HALBERD THRUST attack animation with empty hands miming a two-handed polearm: frame 1 ready stance, both hands stacked at the right hip like gripping a shaft; frame 2 pull back and coil the torso; frames 3-4 explosive forward lunge, both arms straightening toward the right in a long thrust, front leg deep lunge; frames 5-7 hold the extended thrust pose with the back leg dragging, coat streaming behind; frames 8-9 wrench the arms back and recover; frames 10-12 step back to ready stance. Strong horizontal lunge shift, streaming coat.",
  'gun': EMPTY + "The 12 frames show a GUN AIM-AND-FIRE WITH RECOIL animation mimed with empty hands: frame 1 relaxed stance; frame 2 right arm thrusts straight out forward at shoulder height, left hand steadying under it, body leaning in, aiming down the arm; frame 3 muzzle kick - arms snap UP from recoil, torso jolting back; frame 4 settle back on target; frame 5 second recoil kick, arms snap up again; frame 6 re-aim; frame 7 third recoil kick; frames 8-9 both hands steady forward holding the aim; frame 10 big final recoil kick, coat billowing back; frames 11-12 lower arms and return to relaxed stance. Sharp aim-recoil-aim rhythm, dramatic backward lean on each shot.",
  'cast': EMPTY + "The 12 frames show a SPELL CASTER CHANNELING AND RELEASE animation with empty hands: frame 1 calm stance; frames 2-3 both hands rise in front of the chest, palms cupped together over an unseen glowing crimson thread spool; frame 4 lift both arms high overhead, back arching, coat spreading; frame 5 gather power, crouching slightly, elbows pulled in; frames 6-7 thrust both palms forward to the right in a release gesture, body leaning forward, coat blown back; frames 8-9 sustain the cast, arms fully extended, trembling; frames 10-11 sweep arms apart and draw them back to the chest; frame 12 return to calm stance. Flowing arm gestures like an arcane incantation.",
}

# 자기 계열(heavy) 기본 공격 12프레임 — 고딕 대가위 양손 싹둑(빈손 마임)
OWN_ATK = {
  'cursed_tailor': EMPTY + "The 12 frames show a GIANT SHEARS DOUBLE-BLADE SNIP attack mimed with both empty hands: frame 1 crouched ready stance; frame 2 both arms spread WIDE apart to the left and right at chest height, palms open like the two open blades of giant scissors; frame 3 wind up wider, leaning back, torso coiled; frame 4 arms at their widest open, hanging pause; frame 5 tiny coil at the widest; frame 6 SNAP both arms together violently in front of the chest in a fast scissor clench with a deep forward lunge, hands crossing at the center; frame 7 follow-through with hands crossed tight, coat flaring; frame 8 hold the crossed follow-through; frame 9 push off and rise; frame 10 draw the hands apart again; frame 11 pull back to guard; frame 12 return to the ready stance. Huge wide-to-center scissor snip, sharp committed snap.",
}

CLASS_FAMILY = {'cursed_tailor': 'heavy'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']

# ---------------- 신규 무기 giant_shears w_ 프롬프트 (시안: no_return_giant_shears_v4_preview) ----------------
W_STYLE = (" Painterly hand-painted dark fantasy game weapon art in the style of Darkest Dungeon, thick bold black ink outline, "
           "dark gothic 2D cel shading with hard shadow shapes, worn scratched metal with rust and dried blood stains, muted grim palette, "
           "no hands, no character, no text.")
W_GREEN = (" Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no frame, no watermark, "
           "the whole weapon fully visible and centered with margin around it, crisp game asset.")
W_SPEC = {
  'giant_shears': ("A pair of massive gothic tailor's shears, giant heirloom scissors: two long broad pointed dark silver steel blades "
                   "crossed in a narrow V at a heavy ornate round iron pivot bolt, large looped finger handles on the LEFT side — two big dark iron rings "
                   "with the grips wrapped in blood-red thread and a small crimson ribbon tied to one ring — gothic filigree engravings along the blades, "
                   "chipped notched steel edges with dried blood at the pointed tips, the open blades extending to the RIGHT. "
                   "Laid horizontally in side view, the looped handles are on the LEFT side, the pointed blade tips point to the RIGHT."),
}

# ---------------- 신규 무기 giant_shears hw_ 일체형 파츠 프롬프트 ----------------
from gen_v251_sheets import HW_STYLE, HW_TAIL, ONE, LEATH_G
HW_SPEC = {
  'giant_shears': (LEATH_G, "grip the front ring handle of the gothic shears near the ornate pivot with one hand, fingers wrapped around the red-thread-wrapped handle just behind the pivot bolt, the long pointed blades extending to the right"),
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
    for c in NEW_CLS:
        out.append(('%s:walk' % c, 'walk', c, None))
        out.append(('%s:own' % c, 'own', c, None))
        for f in VARIANT_FAMS:
            if f == CLASS_FAMILY[c]: continue
            out.append(('%s:%s' % (c, f), 'atk', c, f))
    for w in NEW_W: out.append(('w:%s' % w, 'w', w, None))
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
    im = Image.open(os.path.join(BASE, 'art_src', 'v231', 'w_%s.webp' % wt)).convert('RGBA')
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

if __name__ == '__main__':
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
