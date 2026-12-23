#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6.5 신규 43 직업(탈영한 성벽 궁수) 로직 스모크 — 빌드된 index.html 로드해 기본 동작·에러 확인."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qa
from playwright.sync_api import sync_playwright

if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
        ctx = browser.new_context(viewport={'width': 1280, 'height': 720})
        pg = ctx.new_page(); errs = []
        pg.on('console', lambda m: errs.append('console::' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror::' + str(e)))
        pg.goto(qa.URL); pg.wait_for_timeout(1800)
        out = {}
        out['basic'] = pg.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll();
          const la=CLASS_MAP.longbow_archer;
          App.curClass='longbow_archer'; renderLobby(); const d1=document.querySelector('#heroSkillDesc').textContent;
          return {ver:GAME.ver, nCls:CLASSES.length, nW:Object.keys(WTYPES).length, la:la?{base:la.base,w:la.weapon,cd:la.skill.cd,skill:la.skill.name}:null, d1:d1, tiles:document.querySelectorAll('.classTile').length, badge:(document.querySelector('#panelClasses h2 small')||{}).textContent||''}; }""")
        out['bow'] = pg.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='longbow_archer'; startRun(); showHud(); closeModals(); player.god=true;
          run.room.cleared=true; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0; zones.length=0;
          App.paused=true; const w=player.weapons[0], W=wStats(w);
          player.x=480; player.y=430; player.aim=0; player.moving=false; player.atkCd=0; player.bowCharge=null; App.mouse.down=false; App.touchFire=false; App.keys={};
          const e=spawnEnemy('brute',{x:480+90,y:430-30}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0;
          const res={};
          // 1) quick tap (doAttack 직접 = 속사 k=0)
          doAttack(); let pr=projectiles[projectiles.length-1];
          res.tap={chargeK:pr.chargeK, pierce:pr.pierce, spd:Math.round(Math.hypot(pr.vx,pr.vy)), range:Math.round(pr.range), dmg:Math.round(pr.dmg), type:pr.type, atkCd:+player.atkCd.toFixed(3), fmt:WEAPON_FX.wall_longbow};
          // 2) hold charge: mouse down 0.7s with atkCd reset
          projectiles.length=0; player.atkCd=0; App.mouse.down=true; App.paused=false; App.mode='run';
          let steps=0; while(steps<40 && !player.bowCharge){ updateRun(0.02); steps++; }
          res.chargeStart={t:player.bowCharge?player.bowCharge.t:null, atkCd:+player.atkCd.toFixed(2)};
          const seen=[];
          for(let i=0;i<34;i++){ updateRun(0.02); enemies.forEach(e=>{e.spd=0;e.atkCd=999;e.atkAnim=0;}); if(player.bowCharge) seen.push(+player.bowCharge.t.toFixed(2)); }
          res.chargeHold={maxT:Math.max(...seen), n:seen.length};
          App.mouse.down=false; updateRun(0.02);
          pr=projectiles[projectiles.length-1];
          res.full={chargeK:pr?pr.chargeK:null, pierce:pr?pr.pierce:null, spd:pr?Math.round(Math.hypot(pr.vx,pr.vy)):null, range:pr?Math.round(pr.range):null, dmg:pr?Math.round(pr.dmg):null, atkCd:+player.atkCd.toFixed(3), charge:!!player.bowCharge};
          // 3) quick tap via hold+release after 0.06s (below tapK) → k=0
          projectiles.length=0; player.bowCharge=null; player.atkCd=0; App.mouse.down=true; updateRun(0.02); updateRun(0.02); updateRun(0.02);
          const tBefore=player.bowCharge?player.bowCharge.t:null; App.mouse.down=false; updateRun(0.02); pr=projectiles[projectiles.length-1];
          res.quick={tBefore, chargeK:pr?pr.chargeK:null, pierce:pr?pr.pierce:null};
          // 4) mid charge 0.37s
          projectiles.length=0; player.bowCharge=null; player.atkCd=0; App.mouse.down=true; for(let i=0;i<19;i++){ updateRun(0.02); enemies.forEach(e=>{e.spd=0;e.atkCd=999;e.atkAnim=0;}); }
          App.mouse.down=false; updateRun(0.02); pr=projectiles[projectiles.length-1];
          res.mid={chargeK:pr?+pr.chargeK.toFixed(2):null, pierce:pr?pr.pierce:null, dmg:pr?Math.round(pr.dmg):null};
          App.mouse.down=false;
          return res; }""")
        out['q'] = pg.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='longbow_archer'; startRun(); showHud(); closeModals(); player.god=true;
          run.room.cleared=true; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0; zones.length=0; App.paused=true;
          player.x=480; player.y=470; player.aim=0; player.moving=false; player.skillCd=0; player.bowCharge=null; App.mouse.down=false;
          const a=spawnEnemy('brute',{x:480+190,y:470-20}); a.hp=a.maxHp=9999999; a.spd=0; a.atkCd=999; a.atkAnim=0;
          const far=spawnEnemy('brute',{x:480+420,y:470-20}); far.hp=far.maxHp=9999999; far.spd=0; far.atkCd=999; far.atkAnim=0;
          useSkill();
          const r={cd:+player.skillCd.toFixed(2), pending:!!player.arrowRain, fxT:Array.from(new Set(fx.map(f=>f.type))), arrowFall:fx.filter(f=>f.type==='arrowFall').length, rune:fx.some(f=>f.type==='rune'), dmg0:Math.round(9999999-a.hp), bleed:+(a.bleed||0).toFixed(1), bleedT:+(a.bleedT||0).toFixed(1), slow:+(a.slow||0).toFixed(2)};
          let guard=200; while(player.arrowRain && guard-->0) updateRun(0.02);
          guard=100; while(guard-->0) updateFx(0.02);
          r.dmgA=Math.round(9999999-a.hp); r.dmgFar=Math.round(9999999-far.hp); r.after=!!player.arrowRain; r.fallTotal=r.arrowFall;
          return r; }""")
        print(json.dumps({'basic': out['basic'], 'bow': out['bow'], 'q': out['q'], 'errs': errs[:8]}, ensure_ascii=False, indent=1))
        browser.close()
