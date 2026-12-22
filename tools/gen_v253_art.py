#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.3 아트 생성 — 신규 4직업(hero·walk12·atk12·계열 변형 atk12) + 신규 공용 무기 3종(w_·hw_)을
   `images` / `images --edit` 로 뽑아 크로마키 처리한다.
   사용법: python3 tools/gen_v253_art.py [--workers=N] [--force] [job ...]
     job 예: hero:bloodmoon  bloodmoon:walk  bloodmoon:own  bloodmoon:heavy  w:chakram  chakram:hw
"""
import os, sys, subprocess, time, json
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))          # /workspace
OUT = os.path.join(WS, 'work', 'murim-shots', 'v253')
VRAW = os.path.join(BASE, 'art_src', 'v253_raw')
EDIT = os.path.join(BASE, 'art_src', 'v221', 'edit')
os.makedirs(OUT, exist_ok=True); os.makedirs(VRAW, exist_ok=True)

sys.path.insert(0, os.path.join(BASE, 'tools'))

NEW4 = ['bloodmoon', 'ash_keeper', 'chain_warden', 'bone_collector', 'thorn_chainer']
NEW3W = ['chakram', 'meteor_hammer', 'bone_boomerang', 'kusarigama']

# ---------------- 직업 설명 (시안: no_return_chakram_char_preview / extra_3_classes_preview / chain_warden_rework_preview) ----------------
CLASSES = {
  'bloodmoon': ('lithe hooded bloodmoon dancer assassin: a tattered dark charcoal hood and a long ragged blood-red scarf trailing behind, '
                'a cracked silver crescent half-mask covering one half of the face with a narrow glowing crimson eye slit, the other eye glowing crimson, '
                'a tattered blood-red half-cloak, dark leather assassin armor with brass buckles, straps and pouches, bandage-wrapped forearms, '
                'torn dark trousers with iron knee guards and wrapped leather boots'),
  'ash_keeper': ('blindfolded ash keeper ember monk: a dirty off-white cloth bandage blindfold wrapped over the eyes, a calm stern scarred face, '
                 'a tattered grey-brown hooded monk robe with a deep crimson inner sash and soot-stained ragged hem, '
                 'a string of dark wooden prayer beads around the neck, a rope belt with a tassel, ragged wide sleeves, hands wrapped in cloth bandages, '
                 'dark trousers and straw-wrapped sandals, a few tiny glowing embers drifting around the robe'),
  'chain_warden': ('hulking muscular grave warden convict: a dark tattered hood pulled over a grim scarred bare-chested hardened man with a heavy brow and stubble, '
                   'NO helmet, a broken cracked heavy iron neck collar shackle bolted around the neck with a short snapped chain link hanging from it, '
                   'thick rusty iron chains wrapped diagonally across the bare scarred torso and wound around the forearms and wrists, crude iron shackle cuffs, '
                   'ragged torn dark trousers hung from a chain belt, heavy worn iron-shod boots, bare clenched fists'),
  'bone_collector': ('wild feral bone collector hunter: a great horned beast skull worn as a helmet with two long curved horns, shaggy dark hair spilling out beneath it, '
                     'a fierce grinning human face with sharp teeth visible below the skull snout, chest armor made of a pale ribcage with spine bones and bone shoulder pads, '
                     'a ragged brown fur pelt mantle over the shoulders, leather loincloth, bone-tooth necklaces, bandage-wrapped forearms, bare wrapped feet, hands bare and empty'),
  'thorn_chainer': ('ragged thorn chainer penitent: a crown of cruel twisted dark thorny bramble spikes biting into the head, messy spiky wild black hair sticking out, '
                    'a dirty blood-stained cloth bandage blindfold wrapped tightly over the eyes with blood seeping through, a grim clenched jaw, '
                    'a ragged dark crow-feather mantle cape over the shoulders, a tattered dark tunic, bandage-wrapped arms with rusted iron chains and red-stained shackle cuffs wound around the forearms, '
                    'a leather belt with pouches, torn dark trousers and wrapped leather boots, bare bandaged hands hanging empty'),
}

STYLE = (" Dark fantasy game character portrait in the style of Darkest Dungeon, cute chibi 2.5-head-tall stocky proportions, "
         "thick bold black ink outline, painterly dark gothic cel shading with hard shadow shapes, muted grim palette, "
         "tattered stained clothing, detailed worn textures. Full body from head to boots, standing in a neutral idle pose, "
         "facing three-quarter to the right, BOTH HANDS EMPTY and hanging at the sides, NO weapon, no props in hands. "
         "Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no cast shadow, no frame, no text, "
         "character fully visible and centered with generous green margin around it.")

# ---------------- 6x2 시트 프롬프트 (gen_v251_sheets 와 동일 규칙) ----------------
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
                "Cloak, coat and robes sway with every step, arms swing naturally.")

FAM_PROMPTS = {
  'heavy': EMPTY + "The 12 frames show a HEAVY WEAPON OVERHEAD SLAM mimed with both empty hands: frame 1 stance; frame 2 both hands grip together low in front of the hip; frame 3 lift both hands overhead as the body rises; frame 4 full high windup, back arched, both arms raised high overhead; frame 5 hanging pause at the top, body coiled; frame 6 SLAM straight down in front with a deep forward lunge, both hands striking the ground; frame 7 deep crouch follow-through, cloak and coat flaring; frame 8 hold the low crouch; frame 9 push off and rise; frame 10 drag the hands back up; frame 11 pulling back to guard; frame 12 stance. Huge overhead arc, heavy weight and commitment.",
  'thrust': EMPTY + "The 12 frames show a LONG SPEAR / HALBERD THRUST attack animation with empty hands miming a two-handed polearm: frame 1 ready stance, both hands stacked at the right hip like gripping a shaft; frame 2 pull back and coil the torso; frames 3-4 explosive forward lunge, both arms straightening toward the right in a long thrust, front leg deep lunge; frames 5-7 hold the extended thrust pose with the back leg dragging, cloak streaming behind; frames 8-9 wrench the arms back and recover; frames 10-12 step back to ready stance. Strong horizontal lunge shift, streaming cloak.",
  'gun': EMPTY + "The 12 frames show a GUN AIM-AND-FIRE WITH RECOIL animation mimed with empty hands: frame 1 relaxed stance; frame 2 right arm thrusts straight out forward at shoulder height, left hand steadying under it, body leaning in, aiming down the arm; frame 3 muzzle kick - arms snap UP from recoil, torso jolting back; frame 4 settle back on target; frame 5 second recoil kick, arms snap up again; frame 6 re-aim; frame 7 third recoil kick; frames 8-9 both hands steady forward holding the aim; frame 10 big final recoil kick, cloak billowing back; frames 11-12 lower arms and return to relaxed stance. Sharp aim-recoil-aim rhythm, dramatic backward lean on each shot.",
  'cast': EMPTY + "The 12 frames show a SPELL CASTER CHANNELING AND RELEASE animation with empty hands: frame 1 calm stance; frames 2-3 both hands rise in front of the chest, palms cupped together over an unseen orb; frame 4 lift both arms high overhead, back arching, cloak spreading; frame 5 gather power, crouching slightly, elbows pulled in; frames 6-7 thrust both palms forward to the right in a release gesture, body leaning forward, cloak blown back; frames 8-9 sustain the cast, arms fully extended, trembling; frames 10-11 sweep arms apart and draw them back to the chest; frame 12 return to calm stance. Flowing robed arm gestures like an arcane incantation.",
}

# 자기 계열 기본 공격 12프레임 (CLASS_FAMILY: bloodmoon throw · ash_keeper heavy · chain_warden heavy · bone_collector throw)
OWN_ATK = {
  'bloodmoon': EMPTY + "The 12 frames show a THROWING CHAKRAM FLING attack mimed with empty hands: frame 1 ready stance; frame 2 right arm swings back holding an unseen ring blade low; frame 3 wind up, torso twisting back, left arm pointing forward; frame 4-5 whip the right arm forward in a fast sidearm throw, body lunging forward; frame 6 release, arm fully extended toward the right; frames 7-8 follow through, cloak and scarf whipping around; frame 9-10 recovering, right hand reaching back as if catching a returning ring; frame 11 catch pose at the hip; frame 12 back to ready stance.",
  'ash_keeper': EMPTY + "The 12 frames show a MACE SWING SMASH attack mimed with both empty hands: frame 1 stance; frame 2 both hands grip together low at the hip; frame 3 lift both hands up to the right shoulder; frame 4 full high windup behind the head; frame 5 hanging pause at the top; frame 6 heavy overhead smash straight down in front, deep lunge; frame 7 deep crouch follow-through; frame 8 hold low; frame 9 rise; frame 10 drag the hands back up; frame 11 guard; frame 12 stance.",
  'chain_warden': EMPTY + "The 12 frames show a FLAIL / HAMMER SWING SLAM attack mimed with both empty hands: frame 1 wide stance; frame 2 both hands grip together at the hip; frame 3 swing both arms back to the right side; frame 4 wind up high over the shoulder, torso twisted; frame 5 hanging pause at the top; frame 6 violent overhead slam down in front with a deep forward lunge; frame 7 deep crouch follow-through; frame 8 hold; frame 9 push off and rise; frame 10 drag the hands back up; frame 11 guard; frame 12 wide stance.",
  'bone_collector': EMPTY + "The 12 frames show a CURVED BOOMERANG THROW attack mimed with empty hands: frame 1 crouched stance; frame 2 right arm cocks back over the shoulder holding an unseen curved blade; frame 3 wind up, torso twisted back; frame 4 whip the arm forward in a wide sidearm throw; frame 5 release, arm extended forward; frames 6-7 follow through, leaning forward, fur pelt flying; frame 8 right hand reaching out to the right as if catching the returning blade; frame 9 catch at the side; frame 10 recoil; frame 11 back to guard; frame 12 crouched stance.",
  'thorn_chainer': EMPTY + "The 12 frames show a KUSARIGAMA CHAIN-SICKLE SLASH attack mimed with empty hands: frame 1 crouched ready stance; frame 2 right arm draws back to the side with an unseen sickle; frame 3 wind up, torso coiled; frames 4-5 a fast sweeping diagonal slash from upper right down across the body to the left; frame 6 follow-through across the body; frame 7 whip the arm forward and up as if flinging an unseen chain; frames 8-9 the arm extended forward with a chain lash follow-through, body leaning in; frame 10 pull the arm back; frame 11 recover to guard; frame 12 return to crouched ready stance.",
}

CLASS_FAMILY = {'bloodmoon': 'throw', 'ash_keeper': 'heavy', 'chain_warden': 'heavy', 'bone_collector': 'throw', 'thorn_chainer': 'lash'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']

# ---------------- 신규 무기 3종 w_ 프롬프트 (시안: no_return_chakram_weapons_preview.png) ----------------
W_STYLE = (" Painterly hand-painted dark fantasy game weapon art in the style of Darkest Dungeon, thick bold black ink outline, "
           "dark gothic 2D cel shading with hard shadow shapes, worn scratched metal with rust and dried blood stains, muted grim palette, "
           "no hands, no character, no text.")
W_GREEN = (" Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no frame, no watermark, "
           "the whole weapon fully visible and centered with margin around it, crisp game asset.")
W_SIDE = " Laid horizontally in side view, the grip/handle is on the LEFT side, the striking end points to the RIGHT."
W_SPEC = {
  'chakram': ("A bloodmoon chakram throwing ring weapon: one large circular bladed ring of cracked dark silver steel forged like a crescent moon, "
              "cruel hooked crescent-moon teeth all around the outer rim, carved red crescent runes glowing faintly inside the band, "
              "blood-red glow and thin crimson energy wisps around the edge, a blood-soaked red cloth wrap around part of the inner ring rim, "
              "the inner rim is open in the middle. The round ring stands centered, seen straight on."),
  'meteor_hammer': ("A chained iron meteor hammer: a short leather-wrapped wooden handle grip with an iron ring pommel on the LEFT, "
                    "a medium length of heavy dark rusted iron chain looping down and to the right, ending in a massive round spiked iron wrecking ball "
                    "covered in long sharp iron spikes on the RIGHT, dark rusted steel with dried blood." + W_SIDE),
  'bone_boomerang': ("A vicious bone saw-toothed boomerang: a curved crescent shaped throwing blade made from a huge pale femur bone, "
                     "its middle wrapped tightly with dark blood-stained leather cord, both curved ends sheathed with jagged serrated iron saw-blade edges "
                     "dripping dried blood, barbed teeth along the curve." + W_SIDE),
  'kusarigama': ("A blood-rune kusarigama chain-sickle: a curved hooked dark iron sickle blade with a jagged back notch and glowing crimson runes carved along the flat, "
                 "a glowing red reptilian eye gem set in an iron socket where the blade meets the handle, a leather-wrapped dark wooden handle, "
                 "an iron ring pommel at the LEFT end with a length of dark iron chain and a small spiked iron weight hanging down from the left, "
                 "the hooked sickle blade curving to the RIGHT, dried blood on the blade." + W_SIDE),
}

# ---------------- 신규 무기 3종 hw_ 일체형 파츠 프롬프트 ----------------
from gen_v251_sheets import HW_STYLE, HW_TAIL, ONE, LEATH_G, BAND_G, PALE_H
WRAP_H = "a bare scarred muscular hand with dirty knuckles and crude cloth wraps around the wrist"
HW_SPEC = {
  'chakram':       (BAND_G, "grip the inner leather-wrapped rim of the circular bladed chakram ring on its left inner edge, fingers wrapped around the inner ring with the thumb pressing the inside"),
  'meteor_hammer': (WRAP_H, "grip the short leather-wrapped wooden handle of the chained meteor hammer tightly, fingers wrapped around the grip, the iron ring pommel just left of the hand"),
  'bone_boomerang': (BAND_G, "grip the leather-cord-wrapped middle of the curved bone boomerang tightly, fingers wrapped all the way around the bone grip, the curved serrated ends extending left and right of the hand"),
  'kusarigama':     (BAND_G, "grip the leather-wrapped wooden handle of the rune kusarigama chain-sickle tightly just below the red eye gem and blade, fingers wrapped around the handle, the chain trailing away to the left"),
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
    for c in NEW4: out.append(('hero:%s' % c, 'hero', c, None))
    for c in NEW4:
        out.append(('%s:walk' % c, 'walk', c, None))
        out.append(('%s:own' % c, 'own', c, None))
        for f in VARIANT_FAMS:
            out.append(('%s:%s' % (c, f), 'atk', c, f))
    for w in NEW3W: out.append(('w:%s' % w, 'w', w, None))
    for w in NEW3W: out.append(('%s:hw' % w, 'hw', w, None))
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
    from PIL import Image as _I
    bd = os.path.join(BASE, 'art_src', 'v232', 'base'); os.makedirs(bd, exist_ok=True)
    out = os.path.join(bd, wt + '_base.png')
    if os.path.exists(out): return out
    im = _I.open(os.path.join(BASE, 'art_src', 'v231', 'w_%s.webp' % wt)).convert('RGBA')
    w, h = im.size; sc = 740.0 / float(max(w, h))
    nw, nh = int(round(w * sc)), int(round(h * sc))
    big = im.resize((nw, nh), _I.LANCZOS)
    CW = CH = 1024
    canvas = _I.new('RGBA', (CW, CH), (0, 255, 0, 255))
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
    # verify PNG readable
    try:
        Image.open(dst).verify()
    except Exception as e:
        os.remove(dst); return 'BADPNG %r' % (e,)
    return 'ok %dKB' % (os.path.getsize(dst) // 1024)

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not (a.startswith('--') and not a.startswith('--force'))]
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
