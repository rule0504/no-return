#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.3.2 '손+무기' 일체형 파츠 18종 생성 — images CLI(--edit, 기존 w_<type> 베이스) → 초록 크로마키/고립 크롭 → WebP.

- 베이스: art_src/v231/w_<type>.webp (고퀄 먹선·셀음영 무기)를 순수 초록(#00FF00) 캔버스 위에 확대 배치.
- 편집: 무기는 입력 그대로 두고, 무기 계열에 어울리는 어두운 장갑·손(철제 건틀릿/가죽 장갑/붕대 손/창백한 손)이
  자루를 꽉 감싸 쥔 '손목/아래팔 끝에서 깔끔히 끊긴' 손+무기 일체형 파츠로 다시 그리게 한다.
- 양손 무기 11종(대검·도끼·철퇴·도살도·할버드·작살·해골 지팡이·산탄총·머스킷·석궁·화염방사기)은 앞손+뒷손 두 손.
- 쌍단검은 한 손 + 단검 1자루 파츠(인게임에서 양손에 하나씩 배치).
- 산출물: art_src/v232/hw_<type>.webp (긴 변 320px) + art_src/v232/raw/<type>_raw.png
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'tools'))
try:
    from trim_hw_v233 import trim_wrist as _trim_wrist_v233   # v2.3.3 손목 선 밖 아래팔·커프스 정리 후처리
except Exception:
    _trim_wrist_v233 = None
SRC231 = os.path.join(BASE, 'art_src', 'v231')
ART = os.path.join(BASE, 'art_src', 'v232')
RAWDIR = os.path.join(ART, 'raw')
BASEDIR = os.path.join(ART, 'base')
for d in (ART, RAWDIR, BASEDIR):
    os.makedirs(d, exist_ok=True)

GREEN_HEX = '#00FF00'

STYLE = ("Darkest Dungeon style dark gothic 2D painterly game part, thick bold black ink outline, hard cel-shaded shadow shapes, "
         "muted grim palette, weathered iron, leather and old blood stains. ")

# 손 종류: 무기 계열에 어울리는 어두운 장갑/손
IRON_G = "heavy riveted dark iron plate gauntlets with segmented armored fingers and flared cuffs"
LEATH_G = "dark worn leather gloves with stitched knuckles and buckled leather wrist bracers"
BAND_G = "grimy blood-stained cloth bandage-wrapped hands with exposed fingers and frayed wrist wraps"
PALE_H = "pale gaunt bare hands with long bony fingers, faint veins, ragged dark sleeve cuffs at the wrist"
HEAVY_G = "bulky soot-blackened leather-and-iron work gauntlets with brass rivets"

ONE = "ONE hand gripping the handle tightly, fingers wrapped all the way around the handle, the thumb pressing on the side, wrist and lower forearm stub cut off cleanly right behind the hand."
TWO = "TWO hands gripping the handle tightly, the front hand and the back hand both wrapped firmly around the handle one behind the other, each wrist and lower forearm stub cut off cleanly right behind the hand."

SPEC = {
    'greatsword':    ("A", IRON_G, TWO, "grip the leather-wrapped hilt of the greatsword"),
    'axe':           ("A", IRON_G, TWO, "grip the long wooden haft of the war axe (front hand near the axe head side, back hand further down the haft)"),
    'mace':          ("A", LEATH_G, TWO, "grip the leather-wrapped wooden handle of the spiked mace"),
    'cleaver':       ("A", LEATH_G, TWO, "grip the wrapped handle of the butcher's cleaver"),
    'twin_daggers':  ("A", BAND_G, ONE, "grip the leather-wrapped handle of the curved ritual dagger in a reverse grip"),
    'halberd':       ("A", LEATH_G, TWO, "grip the long dark wooden shaft of the halberd firmly with both hands spaced apart"),
    'harpoon':       ("A", LEATH_G, TWO, "grip the long wooden shaft of the barbed harpoon with both hands spaced apart"),
    'rapier':        ("A", LEATH_G, ONE, "grip the ornate swept cup-hilt of the rapier"),
    'revolver':      ("A", LEATH_G, ONE, "grip the carved wooden handle of the flintlock revolver, index finger on the trigger"),
    'shotgun':       ("A", LEATH_G, TWO, "grip the sawed-off double-barrel shotgun with the trigger hand on the wooden grip and the other hand forward under the barrels"),
    'musket':        ("A", LEATH_G, TWO, "grip the long flintlock musket with the trigger hand on the wooden stock grip and the other hand forward under the barrel"),
    'crossbow':      ("A", LEATH_G, TWO, "grip the heavy crossbow with the trigger hand on the wooden stock grip and the other hand forward on the stock"),
    'flamer':        ("A", HEAVY_G, TWO, "grip the brimstone flamethrower with the trigger hand on the leather-wrapped handle and the other hand on the forward grip under the tank"),
    'bone_staff':    ("A", PALE_H, TWO, "grip the pale bone shaft of the horned-skull staff with both pale hands spaced apart"),
    'grimoire':      ("A", PALE_H, ONE, "hold the open blood-stained grimoire from below with one pale hand, fingers spread over the leather cover and spine"),
    'tarot':         ("A", LEATH_G, ONE, "hold the fanned hand of tarot cards from below with one leather-gloved hand, thumb on the front card edge"),
    'whip':          ("A", LEATH_G, ONE, "grip the leather-wrapped handle of the barbed iron chain whip"),
    'throwing_axes': ("A", LEATH_G, ONE, "grip the short leather-wrapped handle of the small throwing axe"),
}
ORDER = list(SPEC.keys())

EDIT_TAIL = (" Keep the weapon itself EXACTLY as in the input image, same shape, same position, same orientation, same scale, same colors and details. "
             "Add only the hand/arm part on top of the weapon, drawn with thick black ink outline and cel shading matching the weapon art. "
             "The hand part must end cleanly at the wrist / short forearm stub — NO full arm, NO shoulder, NO body, NO torso, NO head, NO sleeve running off the edge. "
             "Keep a solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no frame, no text, no watermark. "
             "The complete hand+weapon part fully visible and centered with margin around it.")


def make_base(name):
    """w_<type>.webp → 순수 초록 캔버스 위 확대 베이스(1024px 폭 기준, 손 들어갈 여백 포함)."""
    im = Image.open(os.path.join(SRC231, 'w_%s.webp' % name)).convert('RGBA')
    w, h = im.size
    # 확대: 긴 변 1024 * 0.72 = 740px 정도로 놓고 주변에 손/아래팔 들어갈 여백 확보
    target = 740.0
    sc = target / float(max(w, h))
    nw, nh = int(round(w * sc)), int(round(h * sc))
    big = im.resize((nw, nh), Image.LANCZOS)
    CW, CH = 1024, 1024
    canvas = Image.new('RGBA', (CW, CH), (0, 255, 0, 255))
    # 무기를 캔버스 중앙보다 약간 위-오른쪽에 둬서 왼쪽/아래(손목·보조 손 자리)에 여백을 둔다
    ox = (CW - nw) // 2
    oy = int(CH * 0.5 - nh * 0.62) - 40
    oy = max(40, oy)
    canvas.alpha_composite(big, (ox, oy))
    out = os.path.join(BASEDIR, name + '_base.png')
    canvas.convert('RGB').save(out)
    return out


def key_image(path, max_dim=320, q=88):
    """초록(#00FF00) 크로마키 — 기존 v231 key_image와 동일 계열 + 테두리 스필 완화."""
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(r, b)
    gr = g - mx
    bg = (gr > 40) & (g > 90)
    gy = np.clip((gr - 6.0) / 60.0, 0.0, 1.0)
    g2 = np.minimum(g, mx + 8.0)
    alpha = np.where(bg, 0.0, 1.0 - gy * 0.85)
    alpha = np.clip(alpha, 0.0, 1.0)
    rgba = np.dstack([r, g2, b, alpha * 255.0]).astype(np.uint8)
    out = Image.fromarray(rgba, 'RGBA')
    bbox = out.getbbox()
    if not bbox:
        return None
    x0, y0, x1, y1 = bbox
    pad = 6
    out = out.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))
    w, h = out.size
    sc = min(1.0, max_dim / float(max(w, h)))
    if sc < 1.0:
        out = out.convert('RGBa').resize((max(1, int(round(w * sc))), max(1, int(round(h * sc)))), Image.LANCZOS).convert('RGBA')
    return out


def process(name, force=False):
    raw = os.path.join(RAWDIR, name + '_raw.png')
    dst = os.path.join(ART, 'hw_%s.webp' % name)
    if os.path.exists(dst) and not force and not os.environ.get('FORCE_GEN'):
        return 'cached'
    if not os.path.exists(raw) or os.environ.get('FORCE_GEN'):
        base = make_base(name)
        _, glove, hands, action = SPEC[name]
        pr = (STYLE + "Edit: add " + hands + " " + glove + ", that " + action + ". "
              + "The fingers wrap around and overlap the front of the handle so the weapon is firmly held in the palm. "
              + "The hand part is drawn as a cut-out part that ends cleanly at the wrist/lower forearm, no body."
              + EDIT_TAIL)
        r = subprocess.run(['images', pr, '--edit', os.path.relpath(base, os.path.dirname(os.path.dirname(BASE))),
                            '--out', os.path.relpath(raw, os.path.dirname(os.path.dirname(BASE)))],
                           capture_output=True, text=True, timeout=300)
        if not os.path.exists(raw):
            return 'GENFAIL ' + (r.stdout[-300:] + r.stderr[-300:])
    im = key_image(raw)
    if im is None:
        return 'EMPTY'
    # v2.3.3: 손목 선 밖으로 길게 삐져나온 아래팔·소매 끝을 잘라 단면에 먹선 마감
    if _trim_wrist_v233 is not None:
        im = _trim_wrist_v233(im, name)
    im.save(dst, 'WEBP', quality=92, method=6)
    return '%s %dKB' % (im.size, os.path.getsize(dst) // 1024)


if __name__ == '__main__':
    args = sys.argv[1:]
    workers = 4
    force = False
    names = []
    for a in args:
        if a == '--force': force = True
        elif a == '--base': pass
        elif a.startswith('--workers='): workers = int(a.split('=')[1])
        else: names.append(a)
    targets = names if names else ORDER

    def run(n):
        t0 = time.time()
        try: msg = process(n, force)
        except Exception as e: msg = 'ERR %r' % (e,)
        return (n, time.time() - t0, msg)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for n, dt, msg in [j.result() for j in [ex.submit(run, n) for n in targets]]:
            print('%-14s %5.1fs %s' % (n, dt, msg), flush=True)
