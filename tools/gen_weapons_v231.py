#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.3.1 고퀄 무기 스프라이트 18종 생성 — images CLI → 크로마키/고립 크롭 → WebP (art_src/v231/w_<type>.webp).

- 캐릭터(먹선·셀음영)와 같은 화풍: 굵은 검은 먹선 + 다크 고딕 셀음영 + 금속/나무/보석 질감 + 핏자국.
- 초록(#00FF00) 크로마키: 초록 후보 픽셀 제거(체인 고리 사이·석궁 현 사이 구멍까지) + 가장자리 스필 완화.
- 가로 방향(자루/손잡이 왼쪽 → 날/총구/머리 오른쪽), 고립 크롭 후 긴 변 320px WebP.
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v231')
RAW = os.path.join(ART, 'raw')
os.makedirs(RAW, exist_ok=True)

STYLE = (" Painterly hand-painted dark fantasy game weapon art in the style of Darkest Dungeon, thick bold black ink outline, "
         "dark gothic 2D cel shading with hard shadow shapes, worn scratched metal with rust and dried blood stains, muted grim palette, "
         "no hands, no character, no text.")
GREEN = (" Solid flat pure chroma green background (#00FF00), no scenery, no ground shadow, no frame, no watermark, "
         "the whole weapon fully visible and centered with margin around it, crisp game asset.")
SIDE = " Laid horizontally in side view, the grip/handle is on the LEFT side, the striking end points to the RIGHT."

SPEC = {
    'greatsword': "A massive blood-stained executioner greatsword, leather-wrapped hilt and heavy iron crossguard on the LEFT, long notched broad steel blade with blood on the RIGHT." + SIDE,
    'axe': "A brutal executioner's war axe, long blood-stained wooden haft with wrapped grip on the LEFT, heavy wide crescent iron axe blade with a spike on the back at the RIGHT end." + SIDE,
    'mace': "A brutal spiked iron mace, leather-wrapped wooden handle on the LEFT, heavy iron flanged spiked head on the RIGHT end." + SIDE,
    'cleaver': "A heavy butcher's flesh cleaver, wrapped handle on the LEFT, massive rectangular notched iron blade with a hanging hole and dried blood on the RIGHT." + SIDE,
    'twin_daggers': "A single slim curved ritual dagger, leather-wrapped grip and small iron crossguard on the LEFT, serrated blood-stained blade pointing RIGHT." + SIDE,
    'halberd': "A long serrated halberd polearm, long dark wooden shaft with iron langets and spiked butt on the LEFT, crescent axe blade, spear tip and hook spike on the RIGHT end." + SIDE,
    'harpoon': "A barbed harpoon spear, long wooden shaft with rope-wrapped grip on the LEFT, barbed iron harpoon head with two backward barbs on the RIGHT." + SIDE,
    'rapier': "A slender blood-stained rapier, ornate swept iron cup-hilt and leather grip on the LEFT, long thin needle-like blade pointing RIGHT." + SIDE,
    'revolver': "A flintlock revolver hand cannon pistol, carved dark wooden grip on the LEFT, iron barrel and rotating cylinder pointing RIGHT." + SIDE,
    'shotgun': "A double-barrel sawed-off shotgun, broken wooden stock and grip on the LEFT, two stacked short iron barrels pointing RIGHT." + SIDE,
    'musket': "A long flintlock musket rifle, dark wooden stock with butt on the LEFT, long rifled iron barrel pointing RIGHT." + SIDE,
    'crossbow': "A heavy dark abyssal crossbow, wooden stock and trigger grip on the LEFT, heavy iron limbs with taut string and a loaded iron bolt pointing RIGHT." + SIDE,
    'flamer': "A brimstone flamethrower hand cannon, leather-wrapped handle and grip on the LEFT, riveted iron fuel tank with hose and a scorched flared nozzle pointing RIGHT, faint ember glow." + SIDE,
    'bone_staff': "A gnarled bone staff topped with a horned beast skull, pale bone shaft wrapped in leather grip on the LEFT half, skull head with a glowing purple eye socket on the RIGHT end." + SIDE,
    'grimoire': "An open ancient blood-stained leather-bound grimoire spellbook seen from above, thick iron clasps and bone corners, aged yellowed pages covered in dark runes, a small glowing violet rune orb above the spine. Laid horizontally, the spine and hand grip on the LEFT, pages opening to the RIGHT.",
    'tarot': "A fanned hand of three ornate tarot cards, dark gold and crimson backs with skull and eye motifs, slightly overlapping and fanned to the RIGHT, the leftmost card edge as grip. Laid horizontally in side view, no text.",
    'whip': "An iron chain whip weapon, leather-wrapped handle grip on the LEFT, segmented barbed iron chain lash curving in a gentle S-shape to the RIGHT, ending in a small iron blade tip." + SIDE,
    'throwing_axes': "A single small balanced throwing axe, short leather-wrapped handle on the LEFT, compact bearded iron blade with blood on the RIGHT." + SIDE,
}
ORDER = list(SPEC.keys())


def key_image(path, max_dim=320, q=86):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(r, b)
    gr = g - mx
    # 초록 크로마키 후보(내부 구멍 포함 전부 제거)
    bg = (gr > 40) & (g > 90)
    # 가장자리 부드러운 알파 + 스필 제거
    gy = np.clip((gr - 6.0) / 60.0, 0.0, 1.0)
    g2 = np.minimum(g, mx + 8.0 + 0.0 * g)
    alpha = np.where(bg, 0.0, 1.0 - gy * 0.85)
    alpha = np.clip(alpha, 0.0, 1.0)
    rgba = np.dstack([r, g2, b, alpha * 255.0]).astype(np.uint8)
    out = Image.fromarray(rgba, 'RGBA')
    bbox = out.getbbox()
    if not bbox:
        return None
    x0, y0, x1, y1 = bbox
    pad = 4
    out = out.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))
    w, h = out.size
    sc = min(1.0, max_dim / float(max(w, h)))
    if sc < 1.0:
        out = out.convert('RGBa').resize((max(1, int(round(w * sc))), max(1, int(round(h * sc)))), Image.LANCZOS).convert('RGBA')
    return out


def process(name, force=False):
    raw = os.path.join(RAW, name + '_raw.png')
    dst = os.path.join(ART, 'w_%s.webp' % name)
    if os.path.exists(dst) and not force and not os.environ.get('FORCE_GEN'):
        return 'cached'
    if not os.path.exists(raw) or os.environ.get('FORCE_GEN'):
        pr = SPEC[name] + STYLE + GREEN
        r = subprocess.run(['images', pr, '--out', os.path.join('work/no-return/art_src/v231/raw', name + '_raw.png')],
                           capture_output=True, text=True, timeout=300)
        if not os.path.exists(raw):
            return 'GENFAIL ' + (r.stdout[-200:] + r.stderr[-200:])
    im = key_image(raw)
    if im is None:
        return 'EMPTY'
    im.save(dst, 'WEBP', quality=86, method=6)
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
    targets = names if names else ORDER

    def run(n):
        t0 = time.time()
        try: msg = process(n, force)
        except Exception as e: msg = 'ERR %r' % (e,)
        return (n, time.time() - t0, msg)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for n, dt, msg in [j.result() for j in [ex.submit(run, n) for n in targets]]:
            print('%-14s %5.1fs %s' % (n, dt, msg), flush=True)
