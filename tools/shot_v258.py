#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.8 검수 스크린샷 — 심연술사 Q(심연의 촉수)·금서 서기관 Q(금서 해방 · 심연 촉수) 인게임 컷 + 몽타주.
   전체 화면 컷(_qa_v258_abyss_Q.png / _qa_v258_forbidden_scribe_Q.png)은 qa.py AL 섹션에서도 촬영한다."""
import os, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, 'shots')
sys.path.insert(0, BASE)
import qa
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
def font(sz): return ImageFont.truetype(FONT, sz) if os.path.exists(FONT) else ImageFont.load_default()

SETUP = r"""([aim, cls])=>{
  const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=cls; startRun(); showHud(); closeModals();
  player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
  enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
  player.x=480; player.y=470; player.aim=aim||0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.rollT=0; player.recoilT=0; player.skillCd=0; player.swingDir=1;
  App.hitstop=0; App.shake=0; App.paused=true; App.time=2.0;
  const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn) { bn.classList.remove('show'); bn.textContent=''; }
}"""

CAST = r"""(args)=>{
  const [steps, zoom, cx] = args; const T=__NR.test;
  enemies.splice(0);
  const mk=(dx,dy)=>{ const e=spawnEnemy('brute',{x:480+dx, y:470+dy}); e.hp=e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; const hp=enemyHit(e); e.x += 480+dx-hp.x; e.y += 470+dy-hp.y; return e; };
  mk(150,-30); mk(90,40); mk(-110,-20);
  useSkill();
  for (let s=0;s<steps;s++) updateRun(0.02);
  texts.length=0;
  App.zoom=zoom; App.cam.x=480+cx; App.cam.y=470-60; App.time=2.0; App.shake=0; App.hitstop=0; render();
  return {fx:[...new Set(fx.map(f=>f.type))], zones:zones.map(z=>({type:z.type, r:z.r, t:+z.t.toFixed(2)}))};
}"""

CASES = [
    ('abyss', '심연술사', 'Q 「심연의 촉수」 — 공허 룬(fx_void_rune) 위 흑보라 공허 촉수 다발(fx_void_tentacles·빨판 선명)이 꿈틀거림', 34, 70),
    ('forbidden_scribe', '금서 서기관', 'Q 「금서 해방 · 심연 촉수」 — 핏빛 룬(fx_crimson_rune) + 가시 진홍 촉수(fx_crimson_tentacles) + 떠오르는 금서(fx_grimoire_tome)', 16, 92),
]

def shot(pg, name): pg.screenshot(path=os.path.join(SHOTS, name)); print('  [shot]', name)

if __name__ == '__main__':
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ctx = b.new_context(viewport={'width': 1280, 'height': 720})
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
        pg.goto(qa.URL); pg.wait_for_timeout(2000)
        print('gfx v258:', pg.evaluate("()=>['fx_void_rune','fx_void_tentacles','fx_grimoire_tome','fx_crimson_rune','fx_crimson_tentacles'].map(k=>[k, !!GFX[k], GFX[k]?GFX[k].width:0, GFX[k]?GFX[k].height:0])"))
        for (cls, ko, lab, steps, cx) in CASES:
            tile = 'abyss' if cls == 'abyss' else 'forbidden_scribe'
            pg.evaluate(SETUP, [0, cls]); pg.wait_for_timeout(80)
            info = pg.evaluate(CAST, [steps, 1.18, cx]); pg.wait_for_timeout(50)
            shot(pg, '_qa_v258_%s_Q.png' % tile)
            print('   ', cls, info)
            pg.evaluate(SETUP, [0, cls]); pg.wait_for_timeout(80)
            pg.evaluate(CAST, [steps, 2.2, cx]); pg.wait_for_timeout(50)
            shot(pg, '_v258_%s_Q_closeup.png' % tile)
        print('errs', errs[:5])
        ctx.close(); b.close()

    # ---- 몽타주: 인게임 2직업 Q ----
    PAD = 14; CW = 620; CH = 470
    F14 = font(14); F22 = font(22)
    W = PAD * 2 + CW * 2 + 20
    rows = [('_qa_v258_abyss_Q.png', '_v258_abyss_Q_closeup.png', '심연술사(abyss) — ' + CASES[0][2]),
            ('_qa_v258_forbidden_scribe_Q.png', '_v258_forbidden_scribe_Q_closeup.png', '금서 서기관(forbidden_scribe) — ' + CASES[1][2])]
    row_h = CH + 40
    M = Image.new('RGB', (W, 50 + row_h * 2), (16, 12, 14))
    d = ImageDraw.Draw(M)
    d.text((PAD, 10), '《돌이킬 수 없는 길》 v2.5.8 — 촉수 2종 · 금서 고퀄 먹선·셀음영 스프라이트 교체', fill=(255, 220, 170), font=F22)
    for i, (full, close, lab) in enumerate(rows):
        y = 50 + i * row_h
        a = Image.open(os.path.join(SHOTS, full)).convert('RGB').resize((CW, CH), Image.LANCZOS)
        c = Image.open(os.path.join(SHOTS, close)).convert('RGB').resize((CW, CH), Image.LANCZOS)
        M.paste(a, (PAD, y)); M.paste(c, (PAD + CW + 20, y))
        d.text((PAD, y + CH + 6), lab, fill=(230, 210, 190), font=F14)
    M.save(os.path.join(SHOTS, '_v258_ingame_tentacles_2classes.png'))
    print('  [shot] _v258_ingame_tentacles_2classes.png', M.size)
qa.srv.shutdown()
