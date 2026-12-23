# -*- coding: utf-8 -*-
"""v2.6.5 라이브(GitHub Pages) 스모크 — GAME.ver·43직업·43무기·탈영한 성벽 궁수 로비/차지/Q·콘솔 에러 0 + 라이브 스크린샷."""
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
      const la=CLASS_MAP.longbow_archer, w=WTYPES.wall_longbow;
      App.curClass='longbow_archer'; renderLobby();
      const g=document.getElementById('classGrid'); if(g) g.scrollTop=g.scrollHeight;
      const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; } closeModals();
      const r={ ver:GAME.ver, nCls:CLASSES.length, nW:Object.keys(WTYPES).length, tiles:document.querySelectorAll('.classTile').length,
        badge:(document.querySelector('#panelClasses h2 small')||{}).textContent||'',
        la: la?la.ko+' / '+la.en:null, w: w?w.ko+' / '+w.cat+' '+w.dmg:null,
        sn:(document.getElementById('heroSkillName')||{}).textContent||'',
        lastTile: document.querySelectorAll('.classTile')[document.querySelectorAll('.classTile').length-1].dataset.cls };
      return r; }""")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT, '_v265_live_lobby_longbow_archer.png'))
    # Q 「성벽의 화살비」
    q = pg.evaluate(r"""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='longbow_archer'; startRun(); showHud(); closeModals(); player.god=true;
      run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0;
      const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
      player.x=380; player.y=470; player.aim=0; player.skillCd=0; player.bowCharge=null; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; App.mouse.down=false;
      for (let i=0;i<5;i++){ const e=spawnEnemy('brute',{x:570+70*Math.cos(i*1.2566-0.8),y:440+60*Math.sin(i*1.2566-0.8)}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0; }
      App.zoom=1.9; App.cam.x=520; App.cam.y=440; App.camT.x=520; App.camT.y=440; App.time=2.0; useSkill();
      for(let i=0;i<30;i++){ updateRun(0.02); enemies.forEach(e=>{e.spd=0;e.atkCd=999;e.atkAnim=0;}); }
      App.paused=true; App.time=2.4; render();
      return { cd:+player.skillCd.toFixed(2), fxKeys:Array.from(new Set(fx.map(f=>f.type))), falls:fx.filter(f=>f.type==='arrowFall').length, rune:fx.some(f=>f.type==='rune'), nearHp:enemies[0]?Math.round(enemies[0].hp):null }; }""")
    pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(OUT, '_v265_live_longbow_Q.png'))
    # 차지 사격 + 풀차지 게이지
    ch = pg.evaluate(r"""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='longbow_archer'; startRun(); showHud(); closeModals(); player.god=true;
      run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0; texts.length=0;
      const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
      player.x=440; player.y=470; player.aim=0; player.atkCd=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.bowCharge=null;
      const e=spawnEnemy('brute',{x:440+150,y:446}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0;
      App.paused=false; App.touchFire=false; App.modal=null;
      /* 마우스 조준을 정면(오른쪽)으로 고정 — updateRun 의 마우스 조준이 aim 0 을 유지 */
      { const ps=worldToScreen(440, 470-28); App.mouse.x=ps.x+220; App.mouse.y=ps.y; }
      App.mouse.down=true;
      for(let i=0;i<42;i++){ updateRun(0.02); enemies.forEach(x=>{x.spd=0;x.atkCd=999;x.atkAnim=0;}); player.x=440; player.y=470; }
      const holdT=player.bowCharge?+player.bowCharge.t.toFixed(2):null; App.paused=true; App.zoom=1.9; App.cam.x=500; App.cam.y=440; App.camT.x=500; App.camT.y=440; App.time=2.0; render();
      return { holdT }; }""")
    pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(OUT, '_v265_live_longbow_charge.png'))
    full = pg.evaluate(r"""()=>{ App.paused=false; App.mouse.down=false; updateRun(0.02);
      const pr=projectiles[projectiles.length-1]||null;
      return { k:pr?pr.chargeK:null, pierce:pr?pr.pierce:null, dmg:pr?Math.round(pr.dmg):null, spd:pr?Math.round(Math.hypot(pr.vx,pr.vy)):null, range:pr?Math.round(pr.range):null, atkCd:+player.atkCd.toFixed(3) }; }""")
    print(json.dumps({'lobby': out, 'q': q, 'chargeHold': ch, 'fullShot': full, 'errs': errs[:5]}, ensure_ascii=False, indent=1))
    b.close()
