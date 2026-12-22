# -*- coding: utf-8 -*-
"""v2.5.2 빠른 진단 — 뷰포트별 로비/인게임 스크린샷 + 경계 박스 출력"""
import os, sys, json
from playwright.sync_api import sync_playwright
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(BASE, 'index.html')
OUT = os.path.join(BASE, 'shots')
os.makedirs(OUT, exist_ok=True)
VPS = [(1200, 800), (1024, 600), (1180, 820), (1024, 680), (1280, 720)]
if len(sys.argv) > 1:
    VPS = [tuple(int(x) for x in a.split('x')) for a in sys.argv[1:]]

BOX_JS = """() => {
  const r = (sel) => { const e = document.querySelector(sel); if (!e) return null;
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') return null;
    const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; };
  const out = { W: innerWidth, H: innerHeight, body: document.body.className };
  for (const s of ['#lobbyHead','#lobbyMain','#panelClasses','#panelHero','#panelStats','#classGrid','#heroName','#hudTL','.hudPlate','#hudTR','#miniWrap','#hudBL','#slot1','#slot2','#slot3','#hudBtns','#btnSkill','#btnRoll','#hudBR','#touchBtns','#joy','#tAttack','#tSkill','#tRoll','#tSwap','#interactHint','#btnDoors'])
    out[s] = r(s);
  const ct = document.querySelector('.classTile[data-cls="banshee"] .cName') || document.querySelector('.classTile .cName');
  if (ct) { const b = ct.getBoundingClientRect(); out.tileName = [Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom)]; out.tileLines = Math.round(b.height / parseFloat(getComputedStyle(ct).lineHeight || 12)); }
  return out;
}"""

with sync_playwright() as p:
    br = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
    for (w, h) in VPS:
        for mobile in ([False, True] if w <= 1200 else [False]):
            ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
            pg = ctx.new_page()
            errs = []
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(URL); pg.wait_for_timeout(1200)
            tag = '%dx%d%s' % (w, h, '_touch' if mobile else '')
            print('==', tag, json.dumps(pg.evaluate(BOX_JS), ensure_ascii=False))
            pg.screenshot(path=os.path.join(OUT, '_probe_%s_lobby.png' % tag))
            # enter run
            pg.evaluate("window.__NR.test && window.__NR.test.enter ? window.__NR.test.enter() : null")
            pg.goto(URL); pg.wait_for_timeout(600)
            pg.click('#btnEnter'); pg.wait_for_timeout(900)
            try:
                ensure = pg.evaluate("window.__NR.state().modal")
                if ensure: pg.keyboard.press('Escape')
            except Exception: pass
            pg.wait_for_timeout(400)
            print('   run:', json.dumps(pg.evaluate(BOX_JS), ensure_ascii=False))
            pg.screenshot(path=os.path.join(OUT, '_probe_%s_game.png' % tag))
            if errs: print('   errs:', errs[:3])
            ctx.close()
    br.close()
