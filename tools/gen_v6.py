#!/usr/bin/env python3
"""v2.0.0 에셋 생성: 1~8층 층별 몹·엘리트 + 5~8층 보스 + 무기 없는 직업 스프라이트(무기 교체 그립용).
images CLI -> PIL 크로마키/크롭/리사이즈 -> art_src/v6/*.webp (직업은 art_src/<cls>.webp 교체)
"""
import os, sys, subprocess, time, shutil
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))          # /workspace
ART = os.path.join(BASE, 'art_src', 'v6')
RAW = os.path.join(ART, 'raw')
OUT = ART
os.makedirs(RAW, exist_ok=True)

GREEN = (" Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no text, no watermark, "
         "centered composition with the whole object fully visible and margin around it, crisp game asset.")
INK = (" Painterly hand-painted dark fantasy game monster art in the style of Darkest Dungeon, "
       "thick bold black ink outlines, 2D cel shading with hard shadow shapes.")


def P(prompt, max_h, q=88):
    return dict(kind='key', prompt=prompt + INK + GREEN, max_h=max_h, q=q)


SPEC = {
    # ---------------- 1F [잊힌 납골당] ----------------
    'coffin_bearer': P("A hunched pale demonic ghoul elite monster carrying a massive blood-stained iron-bound wooden coffin on its back, glowing red eyes, "
                       "long clawed arms, ragged loincloth, front three-quarter view.", 520),
    # ---------------- 2F [역병 하수구] ----------------
    'maggot': P("A bloated pale-green acid bile-maggot, segmented writhing larva body with a gaping circular toothed maw spraying green acid drool, "
                "spiky ridges along its back, front three-quarter view.", 400),
    'pus_abomination': P("A massive bloated plague abomination elite monster covered in swollen yellow-green pus boils and pustules, tiny angry eyes, "
                         "dripping pus, heavy thick arms, front three-quarter view.", 540),
    # ---------------- 3F [피의 광신전] ----------------
    'zealot': P("A candle-headed blood zealot fanatic, burning candles melted onto his head like a crown of flaming wax, screaming face, tattered blood-red robes, "
                "spiked flail in one hand and swinging iron censer lantern in the other, front three-quarter view.", 420),
    'flesh_hound': P("A monstrous flayed flesh-burst hound elite, skinless crimson muscle hound with spindly legs and raised clawed back arms, "
                     "gaping jaws with fangs, exposed ribs, dripping blood, front three-quarter view.", 520),
    # ---------------- 4F [공허의 왕좌] ----------------
    'flesh_giant': P("A hulking fleshy giant of stitched pale meat and muscle, chains wrapped around its torso and wrists, small brutish head, "
                     "holding a heavy spiked club, front three-quarter view.", 480),
    'coin_specter': P("A floating hooded wraith of cursed wealth, dark purple tattered robes, surrounded by orbiting glowing gold coins, holding a golden chalice, "
                      "hollow shadowed face, front three-quarter view.", 440),
    'gold_exec': P("A towering void executor elite in black spiked golden armor with a golden thorn crown, holding a giant blood-stained golden-trimmed executioner axe, "
                   "glowing gold eyes, front three-quarter view.", 560),
    # ---------------- 5F [침수된 철제 감옥] ----------------
    'drowned_crawler': P("A drowned undead chain-crawler, bloated pale blue-grey corpse crawling on all fours, rusted chains and broken anchor hooks piercing its back and limbs, "
                         "gaping drowned mouth, glowing pale eyes, front three-quarter view.", 400),
    'barnacle_leech': P("A huge pale white-grey barnacle-covered sea leech rising upright like a worm, circular mouth with rings of needle teeth, "
                        "barnacle shells along its back, front three-quarter view.", 420),
    'abyss_diver': P("A huge deep-sea diver elite in a corroded brass diving suit and round helmet with glowing porthole, barnacles on the armor, "
                     "dragging a great iron anchor-headed hook and chains, front three-quarter view.", 540),
    'boss_drowned': P("A tall gaunt drowned chain wraith boss, elongated emaciated skeletal body dripping black water, jaw hanging open spewing black brine, "
                      "ragged remnants of prison rags, dragging heavy rusted hook chains from both arms, towering intimidating front-facing silhouette.", 760, 88),
    # ---------------- 6F [피부 벗겨진 카타콤] ----------------
    'blood_leech': P("A huge crimson flayed blood-leech, skinless raw red segmented worm rearing up, gaping lamprey mouth with rings of fangs, dripping fresh blood, "
                     "front three-quarter view.", 400),
    'flayed_torso': P("A skinless crawling torso monster, a flayed human torso dragging itself on long clawed arms, exposed red muscle fibers and ribs, "
                      "screaming skull-like face, no legs, front three-quarter view.", 400),
    'meat_choir': P("A hanging meat-choir abomination elite, a grotesque cluster of screaming human heads fused into a dangling mass of flesh, "
                    "hanging from hooked chains, many reaching hands, front three-quarter view.", 540),
    'boss_choir': P("A towering shrieking flesh amalgam boss, a pyramid-like mass of dozens of screaming faces and reaching arms fused together in raw red flesh, "
                    "one huge central screaming head, dripping blood, towering intimidating front-facing silhouette.", 760, 88),
    # ---------------- 7F [철의 고문 제단] ----------------
    'iron_penitent': P("A gaunt hooded iron-spike penitent, emaciated ascetic with iron spikes driven through his shoulders and back, torn blood-stained loincloth, "
                       "chains, wielding a spiked scourge whip, front three-quarter view.", 420),
    'saw_puppet': P("A rusted saw-puppet automaton, skeletal clockwork wooden and metal marionette with a circular saw blade for one hand, jagged gears, "
                    "crooked limbs, front three-quarter view.", 420),
    'iron_maiden': P("A screaming iron-maiden wheel torture device elite, a huge spiked iron wheel cage with a closed iron maiden coffin, "
                     "a screaming victim fused inside the spikes, blood dripping, front three-quarter view.", 540),
    'boss_seraph': P("A biomechanical torture seraphim boss, skeletal angel with multiple crimson blade wings made of knives and cleavers, "
                     "a halo of bloody iron thorns and nails around a bandaged head, exposed ribs and spine, towering intimidating front-facing silhouette.", 800, 88),
    # ---------------- 8F [공허의 밑바닥] ----------------
    'void_shade': P("A hollow void-shade, floating black shadow wraith with a white screaming mask-like face and tattered ink-like darkness tendrils, "
                    "front three-quarter view.", 420),
    'rift_stalker': P("A faceless rift-stalker, gaunt purple-grey skinless humanoid creature crawling, eyeless smooth head split by a vertical gaping toothed maw, "
                      "long clawed limbs, front three-quarter view.", 420),
    'bell_herald': P("An abyssal bell-herald elite, many-armed hooded horror emerging from tattered black robes, its chest torn open revealing a cracked bronze church bell, "
                     "dozens of pale arms reaching out, front three-quarter view.", 560),
    'boss_unmaker': P("The hollow unmaker boss, a towering hooded void entity in tattered black robes, inside its torn chest cavity a cluster of screaming faces and hands, "
                      "long void tentacles for arms, towering intimidating front-facing silhouette.", 800, 88),
}

CLS_IDS = ['exec', 'powder', 'flag', 'plague', 'abyss', 'grave', 'wraith', 'inq', 'iron', 'fortune', 'hound', 'bank']


def _green_bg_src(cid):
    """기존 직업 스프라이트(무기 포함)를 초록 배경 위에 올려 편집용 소스로 준비."""
    src = os.path.join(BASE, 'art_src', cid + '.webp')
    if not os.path.exists(src):
        src = os.path.join(BASE, 'art_src', 'v6', 'orig_' + cid + '.webp')
    if not os.path.exists(src):
        return None
    im = Image.open(src).convert('RGBA')
    side = max(im.size) + 160
    bg = Image.new('RGBA', (side, side), (0, 254, 0, 255))
    bg.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    dst = os.path.join(RAW, 'cls_' + cid + '_src.png')
    bg.convert('RGB').save(dst)
    return dst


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


def process_cls(cid, force=False):
    dst = os.path.join(BASE, 'art_src', cid + '.webp')
    orig = os.path.join(OUT, 'orig_' + cid + '.webp')
    raw = os.path.join(RAW, 'cls_' + cid + '_nw_raw.png')
    if not os.path.exists(orig) and os.path.exists(dst):
        shutil.copyfile(dst, orig)            # 최초 1회 원본(무기 포함) 백업
    if os.path.exists(os.path.join(OUT, 'cls_' + cid + '_nw.webp')) and not force:
        return 'cached'
    if not os.path.exists(raw) or force:
        src = _green_bg_src(cid)
        if not src: return 'NOSRC'
        prompt = "Redraw this character with both hands empty at his sides, holding nothing. No weapons or tools."
        r = subprocess.run(['images', prompt, '--edit', os.path.relpath(src, WS), '--out', 'work/no-return/art_src/v6/raw/cls_' + cid + '_nw_raw.png'],
                           capture_output=True, text=True, timeout=220)
        if not os.path.exists(raw):
            return 'GENFAIL ' + (r.stdout[-200:] + r.stderr[-200:])
    im = _key_im(Image.open(raw))
    if im is None: return 'EMPTY'
    w, h = im.size
    if h > 560:
        nw = max(1, int(round(w * 560 / h)))
        im = im.convert('RGBa').resize((nw, 560), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(OUT, 'cls_' + cid + '_nw.webp'), 'WEBP', quality=88, method=6)
    return 'ok %s' % (im.size,)


def process(name, sp, force=False):
    raw = os.path.join(RAW, name + '_raw.png')
    dst = os.path.join(OUT, name + '.webp')
    if os.path.exists(dst) and not force and sp.get('kind') != 'hatch':
        return 'cached'
    if not os.path.exists(raw) or force:
        r = subprocess.run(['images', sp['prompt'], '--out', os.path.join('work/no-return/art_src/v6/raw', name + '_raw.png')],
                           capture_output=True, text=True, timeout=220)
        if not os.path.exists(raw):
            return 'GENFAIL ' + (r.stdout[-200:] + r.stderr[-200:])
    im = _key_im(Image.open(raw))
    if im is None: return 'EMPTY'
    w, h = im.size
    mh = sp.get('max_h')
    if mh and h > mh:
        nw = max(1, int(round(w * mh / h)))
        im = im.convert('RGBa').resize((nw, mh), Image.LANCZOS).convert('RGBA')
    im.save(dst, 'WEBP', quality=sp.get('q', 86), method=6)
    return '%s %dKB' % (im.size, os.path.getsize(dst) // 1024)


if __name__ == '__main__':
    args = sys.argv[1:]
    workers = 3
    force = False
    todo_cls = False
    names = []
    for a in args:
        if a == '--cls': todo_cls = True
        elif a == '--force': force = True
        elif a.startswith('--workers='): workers = int(a.split('=')[1])
        else: names.append(a)

    def run_mob(n):
        t0 = time.time()
        try: msg = process(n, SPEC[n], force)
        except Exception as e: msg = 'ERR %r' % (e,)
        return (n, time.time() - t0, msg)

    def run_cls(cid):
        t0 = time.time()
        try: msg = process_cls(cid, force)
        except Exception as e: msg = 'ERR %r' % (e,)
        return ('cls_' + cid, time.time() - t0, msg)

    jobs = []
    targets = names if names else ([] if todo_cls else list(SPEC.keys()))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for n in targets:
            if n in SPEC: jobs.append(ex.submit(run_mob, n))
        if todo_cls:
            for cid in CLS_IDS: jobs.append(ex.submit(run_cls, cid))
        for j in jobs:
            n, dt, msg = j.result()
            print('%-16s %5.1fs %s' % (n, dt, msg), flush=True)
