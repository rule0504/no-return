#!/usr/bin/env python3
"""v2.2.1 로비 hero_<cls> 완전 일치 멀티 프레임 시트 (12직업 × 4×2 8프레임).
- 로비 초상(ASSET_URI[cls])을 그대로 초록 배경 베이스로 저장 -> `images --edit` 로 4×2 시트 생성
  (로비와 100% 같은 2등신 SD 비율·얼굴·후드·의상·색감 유지, 양손 빈손)
- 크로마키(테두리 flood-fill: 눈·렌즈가 초록빛이어도 캐릭터 내부는 보존)
- 4×2 분할 -> 발밑 기준선 + 발 중심 가로 정렬 -> WebP (프레임 높이 148px)
"""
import base64, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from collections import deque

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))
ART = os.path.join(BASE, 'art_src', 'v221')
RAW = os.path.join(ART, 'raw')
EDIT = os.path.join(ART, 'edit')
for d in (ART, RAW, EDIT):
    os.makedirs(d, exist_ok=True)
FRAME_H = 148
ORDER = ['exec', 'powder', 'flag', 'plague', 'abyss', 'grave', 'wraith', 'inq', 'iron', 'fortune', 'hound', 'bank']

PROMPT = ("Turn this single character into a character animation sprite sheet. Keep the EXACT same character as the reference image: "
          "the identical short chunky 2-head-tall chibi survivor with the same oversized hood or hat, face or mask, outfit, colors, "
          "thick black ink outline and painterly dark fantasy cel shading. Do NOT change its proportions, height, head size or design. "
          "Draw the same character 8 times in an exact 4-column by 2-row grid of equal cells on a solid flat pure chroma green background (#00FF00), "
          "no borders, no grid lines, no text, no labels, no ground shadow, no weapons, both hands empty, generous green margin around every figure, "
          "every figure the same scale with its feet on the same baseline. "
          "Top row: 4 frames of a heavy weighty walking cycle (1 feet together, 2 left foot stomping forward, 3 weight shifting through, 4 right foot stomping forward). "
          "Bottom row: 4 frames of a heavy melee attack with empty hands (1 windup leaning back and crouching with the right hand pulled back, "
          "2 lunging forward, 3 heavy downward strike with the right arm swung down in front, 4 recovering to stance). "
          "Widescreen 16:9 image fully filled by the 4x2 grid.")


def hero_uris():
    s = open(os.path.join(BASE, 'src', 'assets.js'), encoding='utf-8').read()
    d = json.loads(re.search(r'const ASSET_URI = (\{.*\});', s, re.S).group(1))
    return {k: base64.b64decode(d[k].split(',')[1]) for k in ORDER}


def make_bases():
    for k, b in hero_uris().items():
        mp = os.path.join(EDIT, 'hero_%s.webp' % k)
        open(mp, 'wb').write(b)
        h = Image.open(mp).convert('RGBA')
        sc = 600.0 / h.height
        h2 = h.resize((max(1, int(h.width * sc)), 600), Image.LANCZOS)
        bg = Image.new('RGBA', (1280, 720), (0, 255, 0, 255))
        bg.alpha_composite(h2, ((1280 - h2.width) // 2, (720 - 600) // 2))
        bg.convert('RGB').save(os.path.join(EDIT, 'base_%s.png' % k))


def gen_raw(cid, force=False):
    out = os.path.join(RAW, 'sheet_%s_raw.png' % cid)
    if os.path.exists(out) and not force:
        return 'cached'
    rel = os.path.relpath(out, WS)
    r = subprocess.run(['images', PROMPT, '--edit', os.path.relpath(os.path.join(EDIT, 'base_%s.png' % cid), WS), '--out', rel],
                       capture_output=True, text=True, timeout=280)
    if not os.path.exists(out):
        return 'GENFAIL ' + (r.stdout[-200:] + r.stderr[-200:])
    return 'ok %dKB' % (os.path.getsize(out) // 1024)


def key_bg(im):
    """테두리에서 연결된 초록 배경만 flood-fill 로 제거(캐릭터 내부의 초록빛 렌즈·발광 보존)."""
    im = im.convert('RGBA'); W, H = im.size; px = im.load()
    def is_green(r, g, b):
        return (g - max(r, b)) > 70 and g > 110
    seen = bytearray(W * H)
    dq = deque()
    for x in range(W):
        for y in (0, H - 1):
            if not seen[y * W + x] and is_green(*px[x, y][:3]): seen[y * W + x] = 1; dq.append((x, y))
    for y in range(H):
        for x in (0, W - 1):
            if not seen[y * W + x] and is_green(*px[x, y][:3]): seen[y * W + x] = 1; dq.append((x, y))
    while dq:
        x, y = dq.popleft(); px[x, y] = (0, 0, 0, 0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and not seen[ny * W + nx] and is_green(*px[nx, ny][:3]):
                seen[ny * W + nx] = 1; dq.append((nx, ny))
    # 가장자리 초록 스필 제거 (투명 픽셀에 인접한 초록끼)
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a == 0: continue
            ge = g - max(r, b)
            if ge > 26:
                cap = int(max(r, b) * 0.92 + 10)
                if g > cap: g = cap
                # 스필이 심한 가장자리는 반투명
                if ge > 60 and ((x > 0 and px[x - 1, y][3] == 0) or (x < W - 1 and px[x + 1, y][3] == 0) or (y > 0 and px[x, y - 1][3] == 0) or (y < H - 1 and px[x, y + 1][3] == 0)):
                    px[x, y] = (0, 0, 0, 0); continue
                px[x, y] = (r, g, b, a)
    return im


def _bbox(im, thr=40):
    a = im.getchannel('A').point(lambda v: 255 if v > thr else 0)
    return a.getbbox()


def _foot_cx(im, bb):
    """발밑(하단 12%) 픽셀 무게중심 x — 프레임 간 몸통 중심 흔들림 방지."""
    x0, y0, x1, y1 = bb; h = y1 - y0; yb = int(y1 - max(2, h * 0.12))
    a = im.crop((x0, yb, x1, y1)).getchannel('A')
    W, H = a.size; px = a.load(); sx = 0; sw = 0
    for y in range(H):
        for x in range(W):
            v = px[x, y]
            if v > 60: sx += x * v; sw += v
    return (x0 + sx / sw) if sw else (x0 + x1) / 2.0


def build_sheet(cid, force=False):
    src = os.path.join(RAW, 'sheet_%s_raw.png' % cid)
    dst = os.path.join(ART, 'sheet_%s.webp' % cid)
    meta = os.path.join(ART, 'sheet_%s.json' % cid)
    if os.path.exists(dst) and os.path.exists(meta) and not force: return 'cached'
    im = Image.open(src).convert('RGB'); W, H = im.size
    im = key_bg(im)
    cells = []; info = []
    for r in range(2):
        for c in range(4):
            x0, x1 = int(c * W / 4), int((c + 1) * W / 4)
            y0, y1 = int(r * H / 2), int((r + 1) * H / 2)
            cell = im.crop((x0, y0, x1, y1))
            bb = _bbox(cell)
            if not bb: return 'EMPTY_CELL r%d c%d' % (r, c)
            cut = cell.crop(bb)
            cells.append((cut, bb, _foot_cx(cell, bb)))
    max_h = max(c.height for (c, b, fx) in cells)
    sc = FRAME_H / float(max_h)
    scaled = []
    for (cut, bb, fcx) in cells:
        w = max(1, int(round(cut.width * sc))); h = max(1, int(round(cut.height * sc)))
        scaled.append((cut.resize((w, h), Image.LANCZOS), (fcx - bb[0]) * sc))
    fh = FRAME_H + 4
    # 공통 프레임 폭: 발중심 기준 좌우 최대 확장 + 여유
    max_l = max(fx for (im2, fx) in scaled); max_r = max(im2.width - fx for (im2, fx) in scaled)
    half = int(max(max_l, max_r)) + 6
    fw = half * 2
    sheet = Image.new('RGBA', (fw * 4, fh * 2), (0, 0, 0, 0))
    fr_meta = []
    for i, (im2, fx) in enumerate(scaled):
        col, row = i % 4, i // 4
        ox = col * fw + half - int(round(fx))
        oy = row * fh + (fh - 2 - im2.height)
        sheet.alpha_composite(im2, (ox, oy))
        fr_meta.append({'row': row, 'col': col, 'w': im2.width, 'h': im2.height, 'x': half - int(round(fx)), 'y': fh - 2 - im2.height})
    sheet.save(dst, 'WEBP', quality=90, method=6)
    json.dump({'fw': fw, 'fh': fh, 'frame_h': FRAME_H, 'frames': fr_meta}, open(meta, 'w'))
    return '%dx%d %dKB cell=%dx%d' % (sheet.width, sheet.height, os.path.getsize(dst) // 1024, fw, fh)


if __name__ == '__main__':
    args = sys.argv[1:]; force = '--force' in args; gen_force = '--regen' in args
    names = [a for a in args if not a.startswith('--')] or ORDER
    if '--bases' in args: make_bases()
    if '--gen' in args:
        with ThreadPoolExecutor(max_workers=3) as ex:
            futs = {ex.submit(gen_raw, n, gen_force): n for n in names}
            for f in futs:
                try: msg = f.result()
                except Exception as e: msg = 'ERR %r' % e
                print('GEN %-8s %s' % (futs[f], msg), flush=True)
    for n in names:
        try: print('BUILD %-8s %s' % (n, build_sheet(n, force)), flush=True)
        except Exception as e: print('BUILD %-8s ERR %r' % (n, e), flush=True)
