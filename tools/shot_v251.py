#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.1 검수 스크린샷 도우미 — jobs JSON 목록대로 인게임 클립을 촬영한다.
   v2.3.4 shot_v234.py 기반 + v2.5.1 확장: swingDir(교대 스윙 패리티) 지정, 다중 프레임 촬영."""
import os, sys, json, threading, http.server, socketserver, functools
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SHOTS = os.path.join(BASE, 'shots', '_v251_work')
os.makedirs(SHOTS, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
H = functools.partial(Q, directory=BASE)
class S(socketserver.ThreadingTCPServer):
    allow_reuse_address = True; daemon_threads = True
srv = S(("127.0.0.1", 0), H); PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
URL = f'http://127.0.0.1:{PORT}/index.html'
jobs = json.load(open(sys.argv[1]))
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
    ctx = b.new_context(viewport={'width': 1280, 'height': 720})
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
    pg.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    pg.goto(URL); pg.wait_for_timeout(2200)
    pg.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); T.setTorch(100); player.x=480; player.y=470; player.aim=0; player.moving=false; player.atkAnim=null; App.paused=true; App.time=2.0; document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show'); }""")
    for j in jobs:
        name = j['name']; cls = j.get('cls', 'exec'); wt = j['wt']; rar = j.get('rar', 0); frac = j.get('frac'); left = j.get('left', False); zoom = j.get('zoom', 2.4)
        swing = j.get('swing', 1); aimdeg = j.get('aimdeg', None); clip = j.get('clip', [220, 210, 440, 420])
        pg.evaluate("""([clsId, wt, rar, frac, left, zoom, swing, aimdeg])=>{ const T=__NR.test;
          if (player.cls !== clsId) { App.curClass=clsId; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); T.clearTraps(); T.setTorch(100); }
          T.equip(wt, rar, null); fx.length=0; projectiles.length=0; texts.length=0; parts.length=0; enemies.splice(0);
          player.x=480; player.y=470; player.aim = (aimdeg!=null) ? aimdeg*Math.PI/180 : (left ? Math.PI : 0); player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.rollT=0; player.recoilT=0; App.hitstop=0; App.shake=0; App.paused=true;
          if (frac != null) { player.swingDir = swing; doAttack(); const at=player.atkAnim; if(at) at.t=at.dur*frac; }
          App.zoom=zoom; App.cam.x=480; App.cam.y=470-44; App.camT.x=480; App.camT.y=470-44; App.time=2.0;
          fx.length=0; projectiles.length=0; parts.length=0; render();
          const bn2=document.getElementById('banner'); if(bn2) bn2.classList.remove('show'); const ts2=document.getElementById('toast'); if(ts2) ts2.innerHTML='';
        }""", [cls, wt, rar, frac, left, zoom, swing, aimdeg])
        pg.wait_for_timeout(80)
        vp = pg.viewport_size
        pg.screenshot(path=os.path.join(SHOTS, name), clip={'x': vp['width'] / 2 - clip[0], 'y': vp['height'] / 2 - clip[1], 'width': clip[2], 'height': clip[3]})
    print('errs', errs[:6])
    b.close()
srv.shutdown()
