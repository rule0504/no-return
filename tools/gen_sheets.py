#!/usr/bin/env python3
"""v2.2.0 멀티 프레임 스프라이트 시트 (12직업 × 4×2 8프레임: 윗줄 걷기 4 / 아랫줄 공격 4).
images CLI -> 크로마키 -> 4×2 분할 -> 프레임별 bottom-center 정렬 -> WebP (프레임 높이 148px)
"""
import os, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))
ART = os.path.join(BASE, 'art_src', 'v22')
RAW = os.path.join(ART, 'raw')
os.makedirs(RAW, exist_ok=True)
FRAME_H = 148

GREEN = (" Character animation sprite sheet for a dark fantasy dungeon crawler, exactly 4 columns and 2 rows of 8 equal frames in a clean grid "
         "on a solid flat pure chroma green background (#00FF00), no borders, no grid lines, no text, no labels, no ground shadow, "
         "generous green margin around every frame, every frame shows the same character at the same scale with boots on the same baseline. "
         "Top row: four frames of a heavy weighty walking cycle (left foot stomping down, weight shifting forward, right foot stomping down, weight settling). "
         "Bottom row: four frames of a heavy dark fantasy melee attack (windup pulling back and crouching with a fist raised, lunging forward, heavy downward strike, heavy recovery). ")
INK = (" Painterly hand-painted dark fantasy game art in the style of Darkest Dungeon, thick bold black ink outlines, 2D cel shading with hard shadow shapes, gritty dark palette.")

DESC = {
    'powder': "A burly dwarven gunpowder smith with a wide-brimmed leather hat with brass goggles on the brim, thick braided beard, leather apron and a bandolier of shotgun shells, both hands empty.",
    'flag': "A gaunt hooded flagellant in a pale grey blood-stained ragged hood and torn robes, bare bony arms wrapped in bandages, both hands empty.",
    'plague': "A plague doctor in a dark green hooded cloak with a long white bird-beak mask and small round glass eye lenses, both hands empty.",
    'abyss': "A slender hooded abyssal mage in deep purple tattered robes, glowing violet eyes under the hood, dark tentacle tendrils along the hem, both hands empty.",
    'grave': "A nimble grave robber in an olive-green hood and bandana mask, leather straps and pouches, glowing yellow eyes, both hands empty.",
    'wraith': "A gunslinger in a tattered grey-blue duster coat and wide-brimmed hat, pale blue ghostly glow around his hands and coat hem, glowing ice-blue eyes, both hands empty.",
    'inq': "An inquisitor in a dark red-brown cassock and a tall golden bishop mitre crown, stern scarred face, both hands empty.",
    'iron': "A heavy knight in riveted grey plate armor with a flat iron mask helmet with narrow eye slits, both hands empty.",
    'fortune': "A fortune teller in ornate violet robes and hood with a gold coin-like third eye on the forehead and many gold necklaces, glowing magenta eyes, both hands empty.",
    'hound': "A rugged beast hunter with a wolf-skull pelt hood over his head, fur mantle and ragged brown leather, both hands empty.",
    'bank': "A gaunt pale banker in a ragged black tattered suit and tall top hat, gold coins sewn on the lapels, sunken glowing yellow eyes, both hands empty."
}
ORDER = ['exec', 'powder', 'flag', 'plague', 'abyss', 'grave', 'wraith', 'inq', 'iron', 'fortune', 'hound', 'bank']


def _key_cell(im):
    """RGB/green -> RGBA chroma key"""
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
    return im


def _alpha_bbox(im):
    a = im.getchannel('A').point(lambda v: 255 if v > 40 else 0)
    return a.getbbox()


def build_sheet(src_path, dst_path, force=False):
    if os.path.exists(dst_path) and not force: return 'cached'
    im = Image.open(src_path).convert('RGB'); W, H = im.size
    cells = []
    for r in range(2):
        for c in range(4):
            x0, x1 = int(c * W / 4), int((c + 1) * W / 4)
            y0, y1 = int(r * H / 2), int((r + 1) * H / 2)
            cell = _key_cell(im.crop((x0, y0, x1, y1)))
            bb = _alpha_bbox(cell)
            if not bb: return 'EMPTY_CELL r%d c%d' % (r, c)
            cells.append(cell.crop(bb))
    # normalize: common scale by tallest frame -> FRAME_H
    max_h = max(c.height for c in cells)
    scale = FRAME_H / float(max_h)
    scaled = [c.resize((max(1, int(round(c.width * scale))), max(1, int(round(c.height * scale)))), Image.LANCZOS) for c in cells]
    fw = max(c.width for c in scaled) + 10
    fh = FRAME_H + 4
    sheet = Image.new('RGBA', (fw * 4, fh * 2), (0, 0, 0, 0))
    # bottom-center align, with consistent baseline
    for i, c in enumerate(scaled):
        col, row = i % 4, i // 4
        ox = col * fw + (fw - c.width) // 2
        oy = row * fh + (fh - 2 - c.height)
        sheet.alpha_composite(c, (ox, oy))
    sheet.save(dst_path, 'WEBP', quality=88, method=6)
    return '%dx%d %dKB frames_h=%d' % (sheet.width, sheet.height, os.path.getsize(dst_path) // 1024, max(c.height for c in scaled))


def gen_raw(cid, force=False):
    raw = os.path.join(RAW, 'sheet_%s_raw.png' % cid)
    if not os.path.exists(raw) or force:
        r = subprocess.run(['images', DESC[cid] + INK + GREEN, '--out', os.path.join('work/no-return/art_src/v22/raw', 'sheet_%s_raw.png' % cid)],
                           capture_output=True, text=True, timeout=240)
        if not os.path.exists(raw):
            return 'GENFAIL ' + (r.stdout[-160:] + r.stderr[-160:])
    return build_sheet(raw, os.path.join(ART, 'sheet_%s.webp' % cid), force)


if __name__ == '__main__':
    args = sys.argv[1:]
    force = '--force' in args
    workers = 4
    names = []
    for a in args:
        if a == '--force': continue
        if a.startswith('--workers='): workers = int(a.split('=')[1]); continue
        names.append(a)
    # exec from approved preview sheet
    if not names or 'exec' in names:
        prev = os.path.join(WS, 'work/murim-shots/no_return_sprite_sheet_preview.png')
        print('%-8s %s' % ('exec', build_sheet(prev, os.path.join(ART, 'sheet_exec.webp'), force)), flush=True)
    targets = [n for n in (names if names else ORDER[1:]) if n != 'exec']
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(gen_raw, n, force): n for n in targets}
        for f in futs:
            try: msg = f.result()
            except Exception as e: msg = 'ERR %r' % (e,)
            print('%-8s %s' % (futs[f], msg), flush=True)
