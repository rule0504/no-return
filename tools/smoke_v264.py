#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6.4 신규 41·42 직업 로직 스모크 — 빌드된 index.html 을 로드해 기본 동작·에러를 확인."""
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
          const bb=CLASS_MAP.burnt_blacksmith, ck=CLASS_MAP.clock_keeper;
          App.curClass='burnt_blacksmith'; renderLobby(); const d1=document.querySelector('#heroSkillDesc').textContent;
          App.curClass='clock_keeper'; renderLobby(); const d2=document.querySelector('#heroSkillDesc').textContent;
          return {ver:GAME.ver, nCls:CLASSES.length, nW:Object.keys(WTYPES).length, bb:bb?{base:bb.base,w:bb.weapon,cd:bb.skill.cd,skill:bb.skill.name}:null, ck:ck?{base:ck.base,w:ck.weapon,cd:ck.skill.cd,skill:ck.skill.name}:null, d1:d1, d2:d2, tiles:document.querySelectorAll('.classTile').length, badge:(document.querySelector('#panelClasses h2 small')||{}).textContent||''}; }""")
        out['bb'] = pg.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='burnt_blacksmith'; startRun(); showHud(); closeModals(); player.god=true;
          run.room.cleared=true; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0; zones.length=0;
          const w=player.weapons[0], W=wStats(w);
          player.x=480; player.y=430; player.aim=0; player.moving=false; player.skillCd=0; App.paused=false;
          const e=spawnEnemy('brute',{x:480+80,y:430-20}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0;
          const hp0=e.hp; doAttack(); const dealtAtk=hp0-e.hp; const burnT=e.burnT, burnDps=e.burn, kb=Math.round((e.kbx||0)+(e.kby||0));
          const slash=Array.isArray(fx)&&fx.some(f=>f.type==='slash'&&f.style==='forge'&&f.wtype==='cross_peen_hammer');
          // Q
          enemies.splice(0); fx.length=0; player.skillCd=0; const x0=player.x, y0=player.y; player.aim=0;
          const a=spawnEnemy('brute',{x:x0+100,y:y0-20}); a.hp=a.maxHp=999999; a.spd=0; a.atkCd=999; a.atkAnim=0;
          const b=spawnEnemy('brute',{x:x0+200,y:y0-20}); b.hp=b.maxHp=999999; b.spd=0; b.atkCd=999; b.atkAnim=0;
          const c=spawnEnemy('brute',{x:x0-150,y:y0-20}); c.hp=c.maxHp=999999; c.spd=0; c.atkCd=999; c.atkAnim=0;
          useSkill();
          const dash=Math.round(player.x-x0);
          const fxT=Array.from(new Set(fx.map(f=>f.type))); const hasRune=fxT.includes('rune');
          const ws={dmg:W.dmg,cd:W.cd,range:W.range,arc:W.arc,kb:W.kb,burn:W.burn};
          return {cls:player.cls, hp:player.hp, maxHp:player.maxHp, stats:player.stats, ws:ws, dealtAtk:Math.round(dealtAtk), burnT:+burnT.toFixed(2), burnDps:burnDps, kb:kb, slash:slash,
            dash:dash, cd:+player.skillCd.toFixed(2), hitA:a.hp<999999, hitB:b.hp<999999, hitC:c.hp<999999, stunA:+(a.stun||0).toFixed(2), stunB:+(b.stun||0).toFixed(2), burnA:+(a.burn||0).toFixed(1), burnTA:+(a.burnT||0).toFixed(2), kbA:Math.round((a.kbx||0)+(a.kby||0)), fxT:fxT, hasRune:hasRune, dmgA:Math.round(999999-a.hp)}; }""")
        out['ck'] = pg.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='clock_keeper'; startRun(); showHud(); closeModals(); player.god=true;
          run.room.cleared=true; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0; zones.length=0;
          const w=player.weapons[0], W=wStats(w);
          player.x=480; player.y=430; player.aim=0; player.moving=false; player.skillCd=0; App.paused=false;
          const e=spawnEnemy('brute',{x:480+80,y:430-20}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0;
          const hp0=e.hp; doAttack(); const dealtAtk=hp0-e.hp; const aSlash=fx.some(f=>f.type==='slash'&&f.style==='clock'&&f.wtype==='cathedral_clock_hand');
          // Q
          enemies.splice(0); fx.length=0; player.skillCd=0;
          const a=spawnEnemy('brute',{x:480+90,y:430-20}); a.hp=a.maxHp=9999999; a.spd=0; a.atkCd=999; a.atkAnim=0;
          const b=spawnEnemy('brute',{x:480-90,y:430-20}); b.hp=b.maxHp=9999999; b.spd=0; b.atkCd=999; b.atkAnim=0;
          const far=spawnEnemy('brute',{x:480+260,y:430-20}); far.hp=far.maxHp=9999999; far.spd=0; far.atkCd=999; far.atkAnim=0;
          useSkill();
          const q0={cd:+player.skillCd.toFixed(2), pending:!!player.clockQ, fxT:Array.from(new Set(fx.map(f=>f.type))), hasRune:fx.some(f=>f.type==='rune')};
          const dmgAfterCast=9999999-a.hp;
          for(let i=0;i<80;i++){ updateRun(0.02); enemies.forEach(e=>{e.spd=0;e.atkCd=999;e.atkAnim=0;}); }
          const scratch=fx.filter(f=>f.type==='scratch').length; const slashes=fx.filter(f=>f.type==='slash'&&f.style==='clock').length;
          const ws={dmg:W.dmg,cd:W.cd,range:W.range,arc:W.arc,kb:W.kb};
          return {cls:player.cls, stats:player.stats, ws:ws, dealtAtk:Math.round(dealtAtk), aSlash:aSlash, q0:q0, dmgAfterCast:Math.round(dmgAfterCast),
            dmgA:Math.round(9999999-a.hp), dmgB:Math.round(9999999-b.hp), dmgFar:Math.round(9999999-far.hp), bleedA:+(a.bleed||0).toFixed(1), bleedTA:+(a.bleedT||0).toFixed(2), pendingAfter:!!player.clockQ,
            scratch:scratch, slashes:slashes}; }""")
        out['party'] = pg.evaluate("""()=>{ const T=__NR.test; fx.length=0;
          const out={};
          try { partyRemoteAttackFx({rx:480,ry:430,aim:0}, mkWeapon('cross_peen_hammer',2,null), 0, 1, false); out.atkBB=fx.filter(f=>f.remote).map(f=>f.type+':'+(f.style||'')); } catch(e){ out.err1=String(e); }
          fx.length=0;
          try { partyRemoteAttackFx({rx:480,ry:430,aim:0}, mkWeapon('cathedral_clock_hand',1,null), 0, 1, true); out.atkCK=fx.filter(f=>f.remote).map(f=>f.type+':'+(f.style||'')); } catch(e){ out.err2=String(e); }
          fx.length=0;
          try { partyRemoteSkillFx('burnt_blacksmith', 480, 430, 0); out.sklBB=Array.from(new Set(fx.filter(f=>f.remote).map(f=>f.type))); out.sklBBhot=fx.some(f=>f.type==='slash'&&f.style==='forge'); } catch(e){ out.err3=String(e); }
          fx.length=0;
          try { partyRemoteSkillFx('clock_keeper', 480, 430, 0); out.sklCK=Array.from(new Set(fx.filter(f=>f.remote).map(f=>f.type))); out.sklCKslashes=fx.filter(f=>f.type==='slash'&&f.style==='clock').length; out.sklCKscratch=fx.filter(f=>f.type==='scratch').length; out.sklCKrune=fx.some(f=>f.type==='rune'); } catch(e){ out.err4=String(e); }
          return out; }""")
        # screenshots
        pg.evaluate("""()=>{ const T=__NR.test; fx.length=0; T.clearSave(); T.unlockAll(); App.curClass='burnt_blacksmith'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.doors=null; enemies.splice(0);
          player.x=480; player.y=430; player.aim=0; player.moving=false; player.skillCd=0;
          for (let i=0;i<4;i++){ const e=spawnEnemy('brute',{x:480+60+i*30,y:430-60+i*30}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0; }
          useSkill(); }""")
        pg.wait_for_timeout(120)
        pg.screenshot(path='shots/_qa_v264_blacksmith_Q.png')
        pg.evaluate("""()=>{ const T=__NR.test; fx.length=0; T.clearSave(); T.unlockAll(); App.curClass='clock_keeper'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.doors=null; enemies.splice(0);
          player.x=480; player.y=430; player.aim=0; player.moving=false; player.skillCd=0;
          for (let i=0;i<4;i++){ const e=spawnEnemy('brute',{x:480+70*Math.cos(i*1.57),y:430+70*Math.sin(i*1.57)}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0; }
          useSkill(); for(let i=0;i<10;i++){ updateRun(0.02); enemies.forEach(e=>{e.spd=0;e.atkCd=999;e.atkAnim=0;}); } }""")
        pg.wait_for_timeout(100)
        pg.screenshot(path='shots/_qa_v264_clock_keeper_Q.png')
        pg.evaluate("""()=>{ const T=__NR.test; __NR.returnToLobby && __NR.returnToLobby(); }""")
        pg.wait_for_timeout(200)
        out['errs'] = errs[:8]
        print(json.dumps(out, ensure_ascii=False, indent=1))
        browser.close()
    qa.srv.shutdown()
