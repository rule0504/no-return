# -*- coding: utf-8 -*-
"""v2.6.4 라이브(GitHub Pages) 스모크 — GAME.ver·42직업·42무기·신규 2직업 로비/Q·콘솔 에러 0 + 라이브 스크린샷."""
import os, sys, json
from playwright.sync_api import sync_playwright

LIVE = 'https://rule0504.github.io/no-return/'
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 1280, 'height': 720})
    pg = ctx.new_page(); errs = []
    pg.on('console', lambda m: errs.append('console::' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror::' + str(e)))
    pg.goto(LIVE, wait_until='load'); pg.wait_for_timeout(2500)
    out = pg.evaluate(r"""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll();
      const bb=CLASS_MAP.burnt_blacksmith, ck=CLASS_MAP.clock_keeper;
      App.curClass='clock_keeper'; renderLobby();
      const g=document.getElementById('classGrid'); if(g) g.scrollTop=g.scrollHeight;
      const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; } closeModals();
      const r={ ver:GAME.ver, nCls:CLASSES.length, nW:Object.keys(WTYPES).length, tiles:document.querySelectorAll('.classTile').length,
        badge:(document.querySelector('#panelClasses h2 small')||{}).textContent||'',
        ck: ck?ck.ko:null, bb: bb?bb.ko:null,
        ckDesc:(document.getElementById('heroSkillDesc')||{}).textContent||'',
        lastTile: document.querySelectorAll('.classTile')[document.querySelectorAll('.classTile').length-1].dataset.cls };
      return r; }""")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT, '_v264_live_lobby_clock_keeper.png'))
    q = pg.evaluate(r"""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='burnt_blacksmith'; startRun(); showHud(); closeModals(); player.god=true;
      run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0;
      const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
      player.x=440; player.y=470; player.aim=0; player.skillCd=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0};
      for (let i=0;i<4;i++){ const e=spawnEnemy('brute',{x:440+80+70*Math.cos(i*1.5),y:470+70*Math.sin(i*1.5)}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0; }
      const el=document.getElementById('toast'); if(el) el.innerHTML='';
      App.zoom=1.9; App.cam.x=500; App.cam.y=440; App.camT.x=500; App.camT.y=440; App.time=2.0; useSkill(); App.time=2.06; render();
      const out={ cc:player.skillCd, fxT:Array.from(new Set(fx.map(f=>f.type))), hp:player.maxHp, stun:enemies[0].stun, burn:enemies[0].burn, forge:fx.some(f=>f.type==='slash'&&f.style==='forge'), rune:fx.some(f=>f.type==='rune') };
      return out; }""")
    pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(OUT, '_v264_live_blacksmith_Q.png'))
    q2 = pg.evaluate(r"""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='clock_keeper'; startRun(); showHud(); closeModals(); player.god=true;
      run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0;
      const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
      player.x=480; player.y=470; player.aim=0; player.skillCd=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0};
      for (let i=0;i<5;i++){ const e=spawnEnemy('brute',{x:480+100*Math.cos(i*1.2566),y:470-20+100*Math.sin(i*1.2566)}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0; }
      App.zoom=1.9; App.cam.x=480; App.cam.y=440; App.camT.x=480; App.camT.y=440; App.time=2.0;
      let nSl=0,nSc=0; const oP=fx.push.bind(fx); fx.push=function(o){ if(o&&o.type==='slash'&&o.style==='clock') nSl++; if(o&&o.type==='scratch') nSc++; return oP(o); };
      useSkill(); let guard=100; while(player.clockQ && guard-->0) updateRun(0.02); fx.push=oP; App.time=2.2; render();
      return { sl:nSl, sc:nSc, hp:player.maxHp, bleed:enemies[0].bleed, cd:+player.skillCd.toFixed(2), rune:fx.some(f=>f.type==='rune'), pending:!!player.clockQ }; }""")
    pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(OUT, '_v264_live_clock_keeper_Q.png'))
    print(json.dumps({'lobby': out, 'bbQ': q, 'ckQ': q2, 'errs': errs[:5]}, ensure_ascii=False, indent=1))
    b.close()
