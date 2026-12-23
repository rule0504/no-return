# -*- coding: utf-8 -*-
"""v2.6.3 — compact #hudTL 실측 + 스크린샷 (844x390 / 667x375)"""
import os, sys, json, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, 'shots')
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
Handler = functools.partial(Quiet, directory=BASE)
class QS(socketserver.ThreadingTCPServer):
    allow_reuse_address = True; daemon_threads = True
srv = QS(("127.0.0.1", 0), Handler); PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{PORT}/index.html'

JS = r"""()=>{
  const R=(sel)=>{ const e=document.querySelector(sel); if(!e) return null; const r=e.getBoundingClientRect(); return {x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),r:+r.right.toFixed(1),b:+r.bottom.toFixed(1)}; };
  const out={};
  for (const s of ['#hudTL','.hudPlate','.vialWrap','#hudCounts','#buffRow','#synRow','#hudTR','#miniWrap','#hudBR','#joy','#touchBtns','#tSkill']) out[s]=R(s);
  out.chips=[...document.querySelectorAll('#buffRow .buffChip')].map(c=>{const r=c.getBoundingClientRect(); const cs=getComputedStyle(c); return {txt:c.textContent, w:+r.width.toFixed(1), h:+r.height.toFixed(1), y:+r.y.toFixed(1), x:+r.x.toFixed(1), fs:cs.fontSize, ws:cs.whiteSpace, ov:cs.overflow, to:cs.textOverflow, disp:cs.display, sw:c.scrollWidth, cw:c.clientWidth};});
  out.syns=[...document.querySelectorAll('#synRow .synChip')].map(c=>{const r=c.getBoundingClientRect(); return {txt:c.textContent, w:+r.width.toFixed(1), h:+r.height.toFixed(1)};});
  out.bodyCls=document.body.className;
  out.ver=GAME.ver;
  return out;
}"""

SETUP = r"""(cls)=>{
  const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=cls; startRun(); showHud(); closeModals(); player.god=true;
  run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); fx.length=0;
  player.hp = Math.floor(player.maxHp*0.45);      // 기사도 발동 조건
  player.buffs.oathGuard=4; player.buffs.oathWard=2; run.swordXp=24;
  player.relics=['chalice','ring','mask','coin','seal','nail'];
  syncSynergies();
  const bn=document.getElementById('banner'); if(bn){bn.classList.remove('show'); bn.style.display='none';}
  const t=document.getElementById('toast'); if(t) t.innerHTML='';
  updateHud();
  // 캔버스가 그려지도록 한 프레임 대기용
  return true;
}"""

def run(vp, cls, outpng, desktop=False):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ctx = browser.new_context(viewport={'width': vp[0], 'height': vp[1]}, device_scale_factor=1, is_mobile=not desktop, has_touch=not desktop)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append('console::'+m.text) if m.type=='error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror::'+str(e)))
        pg.goto(URL); pg.wait_for_timeout(900)
        pg.click('#btnEnter'); pg.wait_for_timeout(800)
        pg.evaluate(SETUP, cls)
        pg.wait_for_timeout(400)
        pg.evaluate("()=>{ App.paused=true; App.time=2; render(); }")
        pg.wait_for_timeout(200)
        res = pg.evaluate(JS)
        print(json.dumps({'vp':vp, 'cls':cls, 'res':res, 'errs':errs[:3]}, ensure_ascii=False, indent=1))
        if outpng:
            pg.screenshot(path=os.path.join(SHOTS, outpng))
        ctx.close(); browser.close()

if __name__ == '__main__':
    vp = (844, 390) if len(sys.argv) < 2 else tuple(int(x) for x in sys.argv[1].split('x'))
    cls = sys.argv[2] if len(sys.argv) > 2 else 'nameless_knight'
    png = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != '-' else None
    desktop = len(sys.argv) > 4 and sys.argv[4] == 'desktop'
    try:
        run(vp, cls, png, desktop)
    finally:
        srv.shutdown()
