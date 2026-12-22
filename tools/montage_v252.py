# -*- coding: utf-8 -*-
"""v2.5.2 — 27종 무기 들고 있는 인게임 크기 몽타주 (_qa_v252_all27_scale.png)
usage: python3 tools/montage_v252.py [out.png]"""
import os, sys, io
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(BASE, 'index.html')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, 'shots', '_qa_v252_all27_scale.png')

# 27종 — 대표 직업(자기 계열) 매핑
WCLASS = {
    'greatsword': 'exec', 'cleaver': 'exec', 'twin_daggers': 'grave', 'mace': 'bank', 'axe': 'iron', 'rapier': 'grave',
    'chainsaw': 'tormentor', 'gauntlet': 'exec', 'jester_scythe': 'jester', 'parry_katana': 'grave',
    'shotgun': 'powder', 'whip': 'flag', 'harpoon': 'hound', 'halberd': 'inq', 'flamer': 'exec', 'throwing_axes': 'plague',
    'kaleidoscope': 'mirror_witch', 'leech_hive': 'leech_host', 'brazier_flail': 'iron',
    'revolver': 'wraith', 'musket': 'wraith', 'bone_staff': 'abyss', 'grimoire': 'abyss', 'crossbow': 'abyss',
    'tarot': 'fortune', 'horn_cannon': 'violinist', 'gatling': 'powder',
}

CELL = 236
COLS = 9

with sync_playwright() as p:
    br = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
    ctx = br.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(2500)
    items = []
    meta = pg.evaluate("()=>WT_IDS.map(t=>{ const hs=HAND_WEAPON_SPRITE[t]||{}, ws=WEAPON_SPRITE[t]||{}; const kw=ws.len/(ws.w*0.86); const k=kw/(hs.s||1); return [t, hs.w, hs.h, hs.s, ws.len, +(hs.w*k).toFixed(1), +(hs.h*k).toFixed(1)]; })")
    for wt in pg.evaluate("()=>WT_IDS.slice()"):
        cls = WCLASS.get(wt, 'exec')
        pg.evaluate("""([clsId, wt])=>{
          const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=clsId; startRun(); showHud(); closeModals(); player.god=true;
          run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
          const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
          T.equip(wt, 0, null); player.x=480; player.y=470; player.aim=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.rollT=0; player.recoilT=0; App.hitstop=0; App.shake=0; App.paused=true;
          App.zoom=2.45; App.cam.x=480; App.cam.y=470-46; App.camT.x=480; App.camT.y=470-46; App.time=2.0; fx.length=0; render();
        }""", [cls, wt])
        pg.wait_for_timeout(70)
        png = pg.screenshot(clip={'x': 640 - 150, 'y': 360 - 150, 'width': 300, 'height': 300})
        items.append((wt, Image.open(io.BytesIO(png)).convert('RGB')))
    ctx.close(); br.close()

rows = (len(items) + COLS - 1) // COLS
W, H = COLS * CELL, rows * (CELL + 24) + 34
sheet = Image.new('RGB', (W, H), (12, 9, 11))
dr = ImageDraw.Draw(sheet)
dr.text((8, 8), 'v2.5.2 — HAND_WEAPON_SPRITE 27 weapons in-game scale (zoom 2.45, rarity 0, exec unless own class) — drawn canvas px WxH', fill=(240, 220, 170))
for i, (wt, im) in enumerate(items):
    cx = (i % COLS) * CELL; cy = 34 + (i // COLS) * (CELL + 24)
    im2 = im.resize((CELL, CELL), Image.LANCZOS)
    sheet.paste(im2, (cx, cy))
    dr.rectangle([cx, cy, cx + CELL - 1, cy + CELL - 1], outline=(60, 48, 50))
    dr.text((cx + 6, cy + CELL + 4), wt, fill=(255, 225, 170))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sheet.save(OUT)
print('saved', OUT, sheet.size)
for m in meta:
    print(m)
if errs: print('ERRS', errs[:3])
