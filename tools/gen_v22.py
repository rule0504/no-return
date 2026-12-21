#!/usr/bin/env python3
"""v2.2.0 에셋 생성: 중간보스 16종 + 다크 마법사형 몹 3종 리디자인.
images CLI -> PIL 크로마키/크롭/리사이즈 -> art_src/v22/*.webp
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))
ART = os.path.join(BASE, 'art_src', 'v22')
RAW = os.path.join(ART, 'raw')
os.makedirs(RAW, exist_ok=True)

GREEN = (" Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no frame, no text, no watermark, "
         "centered composition with the whole figure fully visible and margin around it, crisp game asset.")
INK = (" Painterly hand-painted dark fantasy game monster art in the style of Darkest Dungeon, "
       "thick bold black ink outlines, 2D cel shading with hard shadow shapes.")


def P(prompt, max_h, q=88):
    return dict(prompt=prompt + INK + GREEN, max_h=max_h, q=q)


SPEC = {
    # ---------------- 중간보스 1층 ----------------
    'mb_iron_maiden': P("A towering iron-maiden coffin warden miniboss, gaunt executioner in rusted spiked iron-maiden armor with a crown of nails, face hidden behind a barred iron visor, dragging a heavy spiked morningstar flail on a chain, blood dripping, front three-quarter view.", 600),
    'mb_bone_necro': P("A skeletal necromancer miniboss in tattered grave robes holding a crooked staff chained with three hanging bronze funeral bells, bony hand conjuring pale green ghostfire, a large cracked bronze bell hanging on a chain behind his shoulder, front three-quarter view.", 600),
    # ---------------- 중간보스 2층 ----------------
    'mb_plague_pus': P("A massive bloated plague pus colossus miniboss, gigantic swollen corpse covered in yellow-green pus boils and oozing pustules, ragged leather apron, holding a huge rusty butcher cleaver and a dangling censer lantern dripping yellow pus, front three-quarter view.", 620),
    'mb_rat_chimera': P("A grotesque sewer rat chimera miniboss, huge mangy three-headed mutant rat beast with bared fangs, stitched hides, iron spikes and broken pipes driven into its back, long whipping pink tail, front three-quarter view.", 600),
    # ---------------- 중간보스 3층 ----------------
    'mb_blood_zealot': P("A blood altar high-zealot miniboss, fanatic priest in ragged blood-red robes with a horned iron crown and a burning candle shrine strapped to his back, holding a curved ritual dagger raised high, other hand gesturing, fresh blood dripping, front three-quarter view.", 600),
    'mb_flayed_cerb': P("A flayed cerberus hound miniboss, monstrous skinless three-headed hellhound with exposed crimson muscle and ribs, iron collars and broken chains, snarling fanged jaws with glowing eyes, front three-quarter view.", 600),
    # ---------------- 중간보스 4층 ----------------
    'mb_gold_exec': P("A golden spike executioner miniboss, towering knight in ornate black and gold spiked plate armor with a full-face spiked visor and golden thorn crown, holding a huge blood-stained golden executioner greatsword, front three-quarter view.", 620),
    'mb_vault_gargoyle': P("A cursed vault gargoyle miniboss, hulking stone demon gargoyle crouching on a treasure stone pedestal, great leathery bat wings, glowing violet eyes, golden shackles and chains, front three-quarter view.", 600),
    # ---------------- 중간보스 5층 ----------------
    'mb_anchor_diver': P("An abyssal anchor diver miniboss, heavy deep-sea diver in an ancient corroded brass diving suit with round porthole helmet leaking sea tentacles, barnacles on the armor, dragging a massive rusted iron anchor on a chain, front three-quarter view.", 620),
    'mb_kraken_jailer': P("A drowned kraken jailer miniboss, gaunt hooded warden of the abyss in green tattered robes, octopus tentacles instead of a face, holding iron cell keys and a rusted spiked lantern, seaweed and dripping water, front three-quarter view.", 600),
    # ---------------- 중간보스 6층 ----------------
    'mb_bone_weaver': P("A flayed bone weaver miniboss, skeletal spider-centaur monster with a human skull and exposed crimson ribcage torso on long spindly bone spider legs, spiderweb strands stretched between its bony limbs, front three-quarter view.", 600),
    'mb_leech_queen': P("A crimson leech matriarch miniboss, bloated gigantic blood-red leech queen with a crown of bone spikes, lamprey mouth with rings of needle teeth, fat segmented wet body with crawling small leeches, front three-quarter view.", 600),
    # ---------------- 중간보스 7층 ----------------
    'mb_iron_torturer': P("An iron saw torturer miniboss, hulking executioner in a blood-stained leather apron and riveted iron cage helmet, huge muscular arms with razor circular saw blades strapped to his wrists, chains and hooks, front three-quarter view.", 620),
    'mb_brazier_golem': P("A blazing brazier golem miniboss, hulking black iron furnace golem with glowing burning grates in its chest and a furnace-cage head with menacing fire roaring out, massive iron arms holding burning braziers on chains, front three-quarter view.", 620),
    # ---------------- 중간보스 8층 ----------------
    'mb_void_exec': P("A void rift executioner miniboss, tall hooded executioner in black spiked armor with glowing crimson eyes inside a dark cowl, chest cracked open with violet void energy and purple tendrils, holding a massive dark greatsword, front three-quarter view.", 620),
    'mb_eye_herald': P("An eldritch eye herald miniboss, robed cultist herald with a huge golden horned crown surrounding a single giant purple eye for a head, tattered black and gold robes studded with many small eyes, holding a bone staff crowned with an eye, front three-quarter view.", 600),
    # ---------------- 다크 마법사형 몹 3종 리디자인 ----------------
    'mage_cultist': P("A blood cultist priest dark mage, gaunt elder face with a spiked iron halo crown, blood-stained pale robes, chanting with one hand raised, in the other a floating open blood-stained grimoire dripping blood, front three-quarter view.", 440),
    'mage_warlock': P("A hollow bone-caged warlock dark mage, tattered black hooded robe, face a black void with glowing red eyes, exposed skeletal ribcage with inner red glowing light, holding a gnarled bone staff with red thorns, front three-quarter view.", 440),
    'mage_specter': P("A cursed coin specter mage, floating hooded wraith in tattered grey robes bound by heavy chains covered in gold coins, three small skulls floating around its shoulders burning with violet soul-fire, hollow hood face, front three-quarter view.", 440),
}


def _key_im(im):
    im = im.convert('RGBA'); W, H = im.size; px = im.load()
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
    if not bbox: return None
    x0, y0, x1, y1 = bbox; pad = 6
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)))


def process(name, sp, force=False):
    raw = os.path.join(RAW, name + '_raw.png')
    dst = os.path.join(ART, name + '.webp')
    if os.path.exists(dst) and not force:
        return 'cached'
    if not os.path.exists(raw) or force:
        r = subprocess.run(['images', sp['prompt'], '--out', os.path.join('work/no-return/art_src/v22/raw', name + '_raw.png')],
                           capture_output=True, text=True, timeout=240)
        if not os.path.exists(raw):
            return 'GENFAIL ' + (r.stdout[-200:] + r.stderr[-200:])
    im = _key_im(Image.open(raw))
    if im is None: return 'EMPTY'
    w, h = im.size
    mh = sp.get('max_h')
    if mh and h > mh:
        nw = max(1, int(round(w * mh / h)))
        im = im.convert('RGBa').resize((nw, mh), Image.LANCZOS).convert('RGBA')
    im.save(dst, 'WEBP', quality=sp.get('q', 87), method=6)
    return '%s %dKB' % (im.size, os.path.getsize(dst) // 1024)


if __name__ == '__main__':
    args = sys.argv[1:]
    workers = 4
    force = False
    names = []
    for a in args:
        if a == '--force': force = True
        elif a.startswith('--workers='): workers = int(a.split('=')[1])
        else: names.append(a)

    def run_mob(n):
        t0 = time.time()
        try: msg = process(n, SPEC[n], force)
        except Exception as e: msg = 'ERR %r' % (e,)
        return (n, time.time() - t0, msg)

    targets = names if names else list(SPEC.keys())
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for n, dt, msg in [j.result() for j in [ex.submit(run_mob, n) for n in targets]]:
            print('%-18s %5.1fs %s' % (n, dt, msg), flush=True)
