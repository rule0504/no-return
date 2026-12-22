import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v24'); OUT = os.path.join(BASE, 'shots', '_v251_explore'); os.makedirs(OUT, exist_ok=True)
INSET = 3.6
COL = {'A': (255, 40, 40), 'B': (40, 220, 255), 'L': (255, 230, 0), 'M': (80, 255, 80), 'H': (255, 80, 255), 'T': (255, 160, 60)}

def cands(sheet, f, fw, fh, px96):
    x0 = f['col'] * fw + f['x']; y0 = f['row'] * fh + f['y']
    crop = sheet[y0:y0 + f['h'], x0:x0 + f['w']]; a = crop[..., 3]; h, w = a.shape
    ys, xs = np.nonzero(a > 110)
    if len(xs) == 0: return {}
    X = ((f['x'] + xs) - fw / 2.0) * px96; Y = ((fh - 2 - (f['y'] + ys))) * px96
    out = {}
    def front(mask):
        if not mask.any(): return None
        i = np.argmax(X[mask]); return [round(float(X[mask][i] - INSET), 1), round(float(Y[mask][i]), 1)]
    def top(mask, inset=2.0):
        if not mask.any(): return None
        i = np.argmax(Y[mask]); return [round(float(X[mask][i]), 1), round(float(Y[mask][i] - inset), 1)]
    out['A'] = front((Y >= 10.5) & (Y <= 84))
    out['B'] = top((Y >= 30) & (Y <= 96))
    out['L'] = front((Y >= 7) & (Y < 30))
    out['M'] = front((Y >= 30) & (Y < 50))
    out['H'] = front((Y >= 50) & (Y <= 96))
    return out

def draw(key, kind='atk'):
    sheet = np.asarray(Image.open(os.path.join(ART, key + '.webp')).convert('RGBA'))
    js = json.load(open(os.path.join(ART, key + '.json'))); fw, fh, px96 = js['fw'], js['fh'], js['px96']
    frames = [f for f in js['frames'] if f['kind'] == kind]
    sc = 2.0; W, H = int(fw * sc), int(fh * sc); cols = 6
    sh = Image.new('RGB', (W * cols, (H + 30) * 2), (40, 40, 48)); d = ImageDraw.Draw(sh)
    info = {}
    for i, f in enumerate(frames):
        cell = sheet[f['row'] * fh:(f['row'] + 1) * fh, f['col'] * fw:(f['col'] + 1) * fw]
        im = Image.fromarray(cell, 'RGBA').resize((W, H), Image.LANCZOS); bg = Image.new('RGB', (W, H), (70, 70, 84)); bg.paste(im, (0, 0), im)
        dd = ImageDraw.Draw(bg)
        # 96-coord grid every 15 units
        for gx in range(-45, 60, 15):
            px = (fw / 2.0 + gx / px96) * sc; dd.line([px, 0, px, H], fill=(120, 120, 150), width=1); dd.text((px + 2, 2), str(gx), fill=(150, 150, 190))
        for gy in range(0, 91, 15):
            py = ((fh - 2) - gy / px96) * sc; dd.line([0, py, W, py], fill=(120, 120, 150), width=1); dd.text((2, py - 12), str(gy), fill=(150, 150, 190))
        cy = (i // cols) * (H + 30); sh.paste(bg, ((i % cols) * W, cy))
        cs = cands(sheet, f, fw, fh, px96); info[i] = cs
        for k, v in cs.items():
            if v is None: continue
            ax, ay = v
            gx = (i % cols) * W + (fw / 2.0 + ax / px96) * sc; gy = cy + ((fh - 2) - ay / px96) * sc
            c = COL[k]; d.ellipse([gx - 5, gy - 5, gx + 5, gy + 5], outline=c, width=2); d.text((gx + 6, gy - 7), k, fill=c)
        d.text(((i % cols) * W + 4, cy + H + 2), '%d:' % (i + 1) + ' '.join('%s[%.0f,%.0f]' % (k, v[0], v[1]) for k, v in cs.items() if v), fill=(255, 255, 0))
    sh.save(os.path.join(OUT, key + '.png')); print(key, 'saved', flush=True)

if __name__ == '__main__':
    for k in sys.argv[1:]:
        draw(k)
