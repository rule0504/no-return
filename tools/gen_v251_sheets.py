#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.1 전 17직업 무기 계열별 12프레임 공격 시트(atk12_<cls>_<fam>) + 신규 5직업 걷기·기본 공격 시트 생성.
   `images --edit` 로 base_<cls>.png(초록 크로마키 로비 초상) 기반 6×2 크로마키 시트를 뽑는다.
   · variant families: heavy / thrust / gun / cast  (twin→thrust · lash→heavy · throw→cast 로 매핑, 클래스 고유 계열은 sheet24 공격 줄 사용)
   · 신규 5직업(tormentor·violinist·mirror_witch·leech_host·jester): 걷기 12 + 자기 계열 기본 공격 12 → sheet24 재생성용
   사용법: python3 tools/gen_v251_sheets.py [--workers=N] [--force] [job ...]
     job 예: powder:heavy  jester:walk  jester:own  gauntlet:hw ...
"""
import os, sys, subprocess, time, json
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))          # /workspace
OUT = os.path.join(WS, 'work', 'murim-shots', 'v251')
os.makedirs(OUT, exist_ok=True)

PREFIX = ("Sprite animation sheet, 6 columns x 2 rows grid = 12 separate frames of the SAME chibi 2.5-head-tall dark fantasy character "
          "from the reference image: {desc}. Keep the exact character design, proportions, colors and chunky bold black ink outline + "
          "2D cel shading of the reference. Replace the background with flat pure chroma-key green #00FF00 everywhere, edge to edge, "
          "no ground, no shadow, no text, no labels, no borders, no grid lines. ")

SUFFIX = (" Reading order left to right: top row frames 1-6, bottom row frames 7-12. Every frame the full character is visible, same scale, "
          "centered in its own cell, evenly spaced, facing slightly right front three-quarter view.")

EMPTY = "Both hands are completely EMPTY, no weapons, no weapon drawn. "

# ---------------- 17직업 시각 설명 (v2.3.0 gen_v24_frames.py 12종 + v2.4.0 신규 5종) ----------------
CLASSES = {
  'exec': 'hooded executioner in a tattered dark crimson-black cloak, stitched hood, riveted iron plate face mask with a glowing narrow orange eye slit, iron gauntlets, belt with hanging iron chains, padlocks and bone trophies, armored boots',
  'powder': 'stocky gunpowder smith with a wide brown leather field hat, round brass goggles, thick beard, brown leather overcoat with bandolier straps, powder keg on the back',
  'flag': 'gaunt flagellant with bandaged head wrapped in ragged strips, a spiked thorn halo crown above the head, bare bony torso and tattered loincloth, ragged wrappings on the arms',
  'plague': 'plague doctor with a long white-beaked bird mask, round green goggles, dark hooded robe with a ragged feathered mantle',
  'abyss': 'abyssal cultist in a purple hooded robe with glowing violet eyes in the shadowed face and writhing dark tentacles curling at the hem of the robe',
  'grave': 'grave robber in a dark green hood with a bandana mask over the lower face, brown leather assassin jacket with belts and pouches',
  'wraith': 'wraith gunslinger in a wide-brim black hat, pale ghostly blue face with glowing cyan eyes, tattered dark duster coat with trailing blue mist',
  'inq': 'inquisitor in a brown monk robe with golden trim, a golden spiked crown and glowing golden halo above the head, stern pale face',
  'iron': 'iron mask knight in heavy grey steel plate armor, a bolted bucket great-helm with slit visor, riveted shoulder plates and a worn grey cloak',
  'fortune': 'fortune teller in layered purple robes, a purple veil and hood drooping over the face, glowing magenta eyes, coins and charms on the sash',
  'hound': 'houndmaster wearing the skull and white fur pelt of a wolf as a hood, fur-mantled leather hunter armor, ragged brown cloak',
  'bank': 'bankrupt noble in a tall black top hat with gold band, gaunt pale skull-like face, dark tailcoat with gold buttons and coins jingling at the belt',
  'tormentor': 'stocky clockwork torturer in a rust-brown leather apron coat with buckled straps, a riveted brass round-goggle plague mask with two large glowing amber lenses and a small breather valve, wild tufts of white hair sticking out around the brass mask, heavy leather-and-iron bracers and work boots',
  'violinist': 'gaunt pale cursed violinist with messy shoulder-length black hair, a blood-stained white bandage blindfold wrapped over his eyes, tattered dark burgundy-black tailcoat over a ragged stained white shirt, bony bare hands, dark trousers and worn boots',
  'mirror_witch': 'broken mirror witch in a tattered dark blue-grey hooded robe, face hidden in a deep hood shadow with two glowing ice-cyan eyes, jagged glass mirror shards floating around her shoulders and hood, long ragged pale grey robe skirt',
  'leech_host': 'hunched leech host completely wrapped in dirty grey-brown mummy bandages, one dark hollow eye socket with a glowing red eye, glistening blood-red leeches and worms wriggling out of the bandages on the chest and arms, ragged wrappings trailing from the limbs',
  'jester': 'mad jester in a tattered red-and-black two-pointed jester cap with brass bells, chalk-white face with bulging mad eyes and a huge toothy grin, ragged red-and-black motley suit hung with small brass bells, spiked leather bracers, curled-toe brown boots',
}

# ---------------- 계열별 12프레임 동작 프롬프트 (빈손 마임) ----------------
FAM_PROMPTS = {
  'heavy': EMPTY + "The 12 frames show a HEAVY WEAPON OVERHEAD SLAM mimed with both empty hands: frame 1 stance; frame 2 both hands grip together low in front of the hip; frame 3 lift both hands overhead as the body rises; frame 4 full high windup, back arched, both arms raised high overhead; frame 5 hanging pause at the top, body coiled; frame 6 SLAM straight down in front with a deep forward lunge, both hands striking the ground; frame 7 deep crouch follow-through, cloak and coat flaring; frame 8 hold the low crouch; frame 9 push off and rise; frame 10 drag the hands back up; frame 11 pulling back to guard; frame 12 stance. Huge overhead arc, heavy weight and commitment.",
  'thrust': EMPTY + "The 12 frames show a LONG SPEAR / HALBERD THRUST attack animation with empty hands miming a two-handed polearm: frame 1 ready stance, both hands stacked at the right hip like gripping a shaft; frame 2 pull back and coil the torso; frames 3-4 explosive forward lunge, both arms straightening toward the right in a long thrust, front leg deep lunge; frames 5-7 hold the extended thrust pose with the back leg dragging, cloak streaming behind; frames 8-9 wrench the arms back and recover; frames 10-12 step back to ready stance. Strong horizontal lunge shift, streaming cloak.",
  'gun': EMPTY + "The 12 frames show a GUN AIM-AND-FIRE WITH RECOIL animation mimed with empty hands: frame 1 relaxed stance; frame 2 right arm thrusts straight out forward at shoulder height, left hand steadying under it, body leaning in, aiming down the arm; frame 3 muzzle kick - arms snap UP from recoil, torso jolting back; frame 4 settle back on target; frame 5 second recoil kick, arms snap up again; frame 6 re-aim; frame 7 third recoil kick; frames 8-9 both hands steady forward holding the aim; frame 10 big final recoil kick, cloak billowing back; frames 11-12 lower arms and return to relaxed stance. Sharp aim-recoil-aim rhythm, dramatic backward lean on each shot.",
  'cast': EMPTY + "The 12 frames show a SPELL CASTER CHANNELING AND RELEASE animation with empty hands: frame 1 calm stance; frames 2-3 both hands rise in front of the chest, palms cupped together over an unseen orb; frame 4 lift both arms high overhead, back arching, cloak spreading; frame 5 gather power, crouching slightly, elbows pulled in; frames 6-7 thrust both palms forward to the right in a release gesture, body leaning forward, cloak blown back; frames 8-9 sustain the cast, arms fully extended, trembling; frames 10-11 sweep arms apart and draw them back to the chest; frame 12 return to calm stance. Flowing robed arm gestures like an arcane incantation.",
}

WALK = EMPTY + ("The 12 frames show a looping 12-frame WALK CYCLE toward the right: frame 1 right-foot-forward contact pose, opposite arm swings forward; "
                "frame 2 down pose, body dips lowest; frame 3 passing pose, legs together, body rises; frame 4 up pose, body at its highest; "
                "frame 5 left foot reaches forward; frame 6 left-foot-forward contact pose; frame 7 down pose; frame 8 passing pose, body rises; "
                "frame 9 up pose, body highest; frame 10 right foot reaches forward; frame 11 near contact; frame 12 back to the starting pose. "
                "Cloak, coat and robes sway with every step, arms swing naturally.")

# 신규 5직업 자기 계열 기본 공격 12프레임 (CLASS_FAMILY 기준 — 기본 무기: chainsaw/horn_cannon/kaleidoscope/leech_hive/jester_scythe)
OWN_ATK = {
  'tormentor': EMPTY + "The 12 frames show a CHAINSAW REV-AND-RIP attack mimed with both empty hands: frame 1 stance; frames 2-3 both hands grip together low in front at hip level like holding a heavy chainsaw; frames 4-5 thrust both hands forward, body leaning in, shoulders shaking with the roaring saw; frames 6-8 drive the hands forward with a big jolt, torso rocking; frames 9-10 keep sawing forward, arms trembling; frame 11 pull the hands back; frame 12 recover to stance.",
  'violinist': EMPTY + "The 12 frames show a HORN CANNON BLAST animation mimed with both empty hands: frame 1 relaxed stance; frames 2-3 both hands raise a heavy horn up to the shoulder, aiming forward to the right; frame 4 BLAST - arms and torso jolt back from the huge recoil, hair flying; frame 5 settle back; frame 6 second blast, stronger jolt; frames 7-8 hands push forward steadying the weapon; frame 9 third blast; frames 10-11 lower the hands; frame 12 return to stance.",
  'mirror_witch': EMPTY + "The 12 frames show a MIRROR PRISM SPELL CASTING animation with empty hands: frame 1 calm stance; frames 2-3 both hands rise in front of the chest, palms cupped around an unseen shard; frame 4 lift both arms high overhead, hood and robe spreading; frame 5 gather power, crouching slightly, elbows pulled in; frames 6-7 thrust both palms forward to the right in a release gesture, body leaning forward, robe blown back; frames 8-9 sustain the cast, arms fully extended; frames 10-11 sweep arms apart and draw them back to the chest; frame 12 return to calm stance.",
  'leech_host': EMPTY + "The 12 frames show a LEECH HIVE SQUEEZE-BLAST animation mimed with both empty hands: frame 1 hunched stance; frames 2-3 both hands grip together low at hip level like holding a big fleshy sack; frame 4 squeeze hard, body tensing; frame 5 arms jolt back as it bursts forward; frames 6-8 pump the fists forward again and again, torso rocking; frames 9-10 hands shake with effort; frame 11 pull back; frame 12 return to hunched stance.",
  'jester': EMPTY + "The 12 frames show a WILD SCYTHE SWEEP-SLASH attack mimed with empty hands: frame 1 crouched stance; frame 2 winds both arms back to the right behind the shoulder; frames 3-5 big sweeping horizontal slash from right to left across the body, torso spinning, cap tails flying; frames 6-7 spin around with arms wide; frame 8 backhand slash back the other way; frame 9 snaps down at the bottom of the arc; frame 10 follow-through; frame 11 recoil; frame 12 return to the crouched stance.",
}

# ---------------- 신규 9무기 hw_ 일체형 파츠 프롬프트 (art_src/v231/w_<type>.webp → 1024 초록 베이스 위에 --edit) ----------------
IRON_G = "heavy riveted dark iron plate gauntlets with segmented armored fingers and flared cuffs"
LEATH_G = "dark worn leather gloves with stitched knuckles and buckled leather wrist bracers"
BAND_G = "grimy blood-stained cloth bandage-wrapped hands with exposed fingers and frayed wrist wraps"
PALE_H = "pale gaunt bare hands with long bony fingers, faint veins, ragged dark sleeve cuffs at the wrist"
HEAVY_G = "bulky soot-blackened leather-and-iron work gauntlets with brass rivets"
ONE = "ONE hand gripping the handle tightly, fingers wrapped all the way around the handle, the thumb pressing on the side, wrist and lower forearm stub cut off cleanly right behind the hand."
HW_STYLE = ("Darkest Dungeon style dark gothic 2D painterly game part, thick bold black ink outline, hard cel-shaded shadow shapes, "
            "muted grim palette, weathered iron, leather and old blood stains. ")
HW_TAIL = (" Keep the weapon itself EXACTLY as in the input image, same shape, same position, same orientation, same scale, same colors and details. "
           "Add only the hand/arm part on top of the weapon, drawn with thick black ink outline and cel shading matching the weapon art. "
           "The hand part must end cleanly at the wrist / short forearm stub — NO full arm, NO shoulder, NO body, NO torso, NO head, NO sleeve running off the edge. "
           "Keep a solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no frame, no text, no watermark. "
           "The complete hand+weapon part fully visible and centered with margin around it.")
HW_SPEC = {
  'chainsaw':      (HEAVY_G, "grip the front wooden handle loop on the rear housing of the brass-geared chainsaw"),
  'horn_cannon':   (PALE_H,  "grip the leather-wrapped rear grip behind the ribbed bone horn cannon"),
  'kaleidoscope':  (PALE_H,  "grip the dark wrapped rod of the kaleidoscope prism staff at its handle end"),
  'leech_hive':    (BAND_G,  "grip the bandaged rear grip of the fleshy leech hive launcher"),
  'jester_scythe': (LEATH_G, "grip the long wrapped wooden shaft of the crescent jester scythe near its lower end"),
  'gauntlet':      (LEATH_G, "the spiked blood-stained gauntlet IS the fist: add a torn dark leather sleeve cuff and wrist stub on the left cuff opening end, keep the spiked fist unchanged"),
  'brazier_flail': (LEATH_G, "grip the twisted leather-wrapped handle of the chained brazier flail"),
  'parry_katana':  (LEATH_G, "grip the wrapped diamond-pattern hilt of the parry katana just behind the round guard"),
  'gatling':       (HEAVY_G, "grip the wooden rear trigger grip of the brass-geared gatling gun, hand on the handle behind the gear housing"),
}

# ---------------- 작업 목록 ----------------
CLASS_FAMILY = {'exec':'heavy','powder':'gun','flag':'lash','plague':'throw','abyss':'cast','grave':'twin','wraith':'gun',
                'inq':'thrust','iron':'heavy','fortune':'cast','hound':'thrust','bank':'heavy',
                'tormentor':'gun','violinist':'gun','mirror_witch':'cast','leech_host':'gun','jester':'lash'}
VARIANT_FAMS = ['heavy', 'thrust', 'gun', 'cast']
NEW5 = ['tormentor', 'violinist', 'mirror_witch', 'leech_host', 'jester']

def jobs():
    out = []
    # 1) 변형 공격 시트: 각 직업의 고유 계열을 뺀 나머지 계열 (exec 는 이미 twin/thrust/gun/cast 보유 → 0)
    for cls in CLASSES:
        if cls == 'exec':
            continue
        for fam in VARIANT_FAMS:
            if fam == CLASS_FAMILY[cls]:
                continue       # 자기 계열은 sheet24 공격 줄 사용
            out.append(('%s:%s' % (cls, fam), 'atk12', cls, fam))
    # 2) 신규 5직업: 걷기 + 자기 계열 기본 공격 (sheet24 재생성)
    for cls in NEW5:
        out.append(('%s:walk' % cls, 'walk', cls, None))
        out.append(('%s:own' % cls, 'own', cls, None))
    # 3) 신규 9무기 hw_ 파츠
    for wt in HW_SPEC:
        out.append(('%s:hw' % wt, 'hw', wt, None))
    return out

def prompt_for(kind, cls, fam):
    if kind == 'atk12':
        return PREFIX.format(desc=CLASSES[cls]) + FAM_PROMPTS[fam] + SUFFIX
    if kind == 'walk':
        return PREFIX.format(desc=CLASSES[cls]) + WALK + SUFFIX
    if kind == 'own':
        return PREFIX.format(desc=CLASSES[cls]) + OWN_ATK[cls] + SUFFIX
    if kind == 'hw':
        glove, action = HW_SPEC[cls]
        return (HW_STYLE + "Edit: add " + ONE + " " + glove + ", that " + action + ". "
                + "The fingers wrap around and overlap the front of the handle so the weapon is firmly held in the palm. "
                + "The hand part is drawn as a cut-out part that ends cleanly at the wrist/lower forearm, no body." + HW_TAIL)
    raise ValueError(kind)

def out_path(job):
    jid, kind, cls, fam = job
    if kind == 'atk12': return os.path.join(OUT, 'atk12_%s_%s.png' % (cls, fam))
    if kind == 'walk':  return os.path.join(OUT, 'walk12_%s.png' % cls)
    if kind == 'own':   return os.path.join(OUT, 'atk12_%s.png' % cls)
    if kind == 'hw':    return os.path.join(OUT, 'hw_%s_raw.png' % cls)

def hw_base(wt):
    """w_<type>.webp → 1024×1024 순수 초록 캔버스 위 확대 베이스 (gen_hw_v232.make_base 와 동일 규칙)."""
    from PIL import Image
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
    jid, kind, cls, fam = job
    dst = out_path(job)
    if os.path.exists(dst) and not force:
        return 'skip'
    if kind == 'hw':
        base = hw_base(cls); pr = prompt_for(kind, cls, fam)
        edit_in = os.path.relpath(base, WS); out_arg = os.path.relpath(dst, WS)
    else:
        base = os.path.join(BASE, 'art_src', 'v221', 'edit', 'base_%s.png' % cls)
        pr = prompt_for(kind, cls, fam)
        edit_in = os.path.relpath(base, WS); out_arg = os.path.relpath(dst, WS)
    r = subprocess.run(['images', pr, '--edit', edit_in, '--out', out_arg], capture_output=True, text=True, cwd=WS, timeout=280)
    ok = ('"ok": true' in r.stdout) and os.path.exists(dst)
    if not ok:
        return 'FAIL %s %s' % (r.stdout[-200:], r.stderr[-200:])
    return 'ok %dKB' % (os.path.getsize(dst) // 1024)

if __name__ == '__main__':
    args = sys.argv[1:]
    workers = 3; force = False; names = []
    for a in args:
        if a.startswith('--workers='): workers = int(a.split('=')[1])
        elif a == '--force': force = True
        elif a == '--list': print('\n'.join(j[0] for j in jobs())); sys.exit(0)
        else: names.append(a)
    allj = jobs()
    if names:
        sel = [j for j in allj if j[0] in names]
        missing = [n for n in names if n not in [j[0] for j in allj]]
        if missing: print('unknown jobs', missing); sys.exit(2)
    else:
        sel = allj
    def go(j):
        t0 = time.time()
        try: msg = run(j, force)
        except Exception as e: msg = 'ERR %r' % (e,)
        return j[0], time.time() - t0, msg
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for jid, dt, msg in [f.result() for f in [ex.submit(go, j) for j in sel]]:
            print('%-22s %5.1fs %s' % (jid, dt, msg), flush=True)
