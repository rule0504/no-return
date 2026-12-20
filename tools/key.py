#!/usr/bin/env python3
"""Chroma-key green sprite sheet -> transparent cropped WebP asset."""
import sys, os
from PIL import Image

def key_out(src, dst, max_h=None, quality=86, pad=6):
    im = Image.open(src).convert('RGBA')
    W, H = im.size
    px = im.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            ge = g - (r if r > b else b)
            if ge > 96:
                px[x, y] = (0, 0, 0, 0)
                continue
            if ge < 22:
                alpha = 1.0
            else:
                alpha = max(0.0, min(1.0, (96 - ge) / (96 - 22)))
            if alpha < 1.0:
                # despill green fringe
                cap = int((r + b) * 0.5 + 8)
                if g > cap: g = cap
                px[x, y] = (r, g, b, int(round(alpha * 255)))
    # crop to content bbox
    bbox = im.getbbox()
    if not bbox:
        raise SystemExit('empty after key: ' + src)
    x0, y0, x1, y1 = bbox
    x0 = max(0, x0 - pad); y0 = max(0, y0 - pad); x1 = min(W, x1 + pad); y1 = min(H, y1 + pad)
    im = im.crop((x0, y0, x1, y1))
    w, h = im.size
    if max_h and h > max_h:
        nw = max(1, int(round(w * max_h / h)))
        # premultiplied resize to avoid halos
        r, g, b, a = im.split()
        im = Image.merge('RGBA', (r, g, b, a))
        im = im.convert('RGBa').resize((nw, max_h), Image.LANCZOS).convert('RGBA')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if dst.lower().endswith('.webp'):
        im.save(dst, 'WEBP', quality=quality, method=6)
    else:
        im.save(dst, 'PNG', optimize=True)
    return im.size

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    mh = int(sys.argv[3]) if len(sys.argv) > 3 else None
    q = int(sys.argv[4]) if len(sys.argv) > 4 else 86
    sz = key_out(src, dst, mh, q)
    print(dst, sz, os.path.getsize(dst) // 1024, 'KB')
