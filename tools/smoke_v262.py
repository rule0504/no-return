#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6.2 무명의 노기사 로직 스모크 — 빌드된 index.html 을 로드해 기본 동작·에러를 확인."""
import os, sys, json, traceback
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
          const c=CLASSES.length, w=Object.keys(WTYPES).length, nk=CLASS_MAP.nameless_knight;
          App.curClass='nameless_knight'; renderLobby();
          const dd=document.querySelector('#heroSkillDesc').textContent;
          return {ver:GAME.ver, c:c, w:w, nk:!!nk, base:nk?nk.base:null, weapon:nk?nk.weapon:null, cd:nk?nk.skill.cd:null, passive:nk?nk.passive:null, dd:dd, tiles:document.querySelectorAll('.classTile').length}; }""")
        out['run'] = pg.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals();
          return {cls:player.cls, hp:player.hp, maxHp:player.maxHp, w:player.weapons[0].type, tier:run.swordTier, xp:run.swordXp, stats:player.stats, cd:skillCdMax('nameless_knight',1), ws:{dmg:wStats(player.weapons[0]).dmg, cd:wStats(player.weapons[0]).cd, range:wStats(player.weapons[0]).range}}; }""")
        out['q'] = pg.evaluate("""()=>{ const T=__NR.test; player.god=true; run.room.cleared=true; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0;
          player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; player.skillCd=0; App.paused=true;
          const e=spawnEnemy('brute',{x:480,y:470-28-110}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0;
          for(let i=0;i<3;i++) projectiles.push({uid:++uid,x:480+i*10,y:400-i*20,ox:0,oy:0,vx:0,vy:0,ang:0,r:10,dmg:5,team:'e',type:'ebolt',life:3,maxLife:3,pierce:1,crit:false,kb:0,col:'#f00',hitIds:[],from:-1,seed:1,parryable:true,durability:1});
          const before=projectiles.length; useSkill(); const cut=before-projectiles.length;
          const d1=999999-e.hp; for(let i=0;i<60;i++) updateRun(0.02);
          const buf=player.buffs.oathGuard; const dmgT=999999-e.hp;
          return {cut:cut, dmg:dmgT, guard:+buf.toFixed(2), slashes:fx.filter(f=>f.type==='slash'&&f.wtype==='oath_steel_sword').length, xp:run.swordXp}; }""")
        out['xp'] = pg.evaluate("""()=>{ const T=__NR.test; const out={};
          T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.doors=null; enemies.splice(0);
          const w0=wStats(player.weapons[0]);
          const p=T.spawnWeapon('greatsword', 2, null); openWeaponModal(p); out.hasAbsorb=!!document.querySelector('[data-testid="oathAbsorb"]'); out.modalTxt=(document.querySelector('[data-testid="oathAbsorbInfo"]')||{}).textContent||''; document.querySelector('[data-testid="oathAbsorb"]').click();
          out.after1={xp:run.swordXp, tier:run.swordTier, coins:run.coins};
          T.setCoins ? null : null;
          for(let k=0;k<5;k++){ const p2=T.spawnWeapon('greatsword', 3, null); oathDismantleWeapon(p2); }
          out.after2={xp:run.swordXp, tier:run.swordTier, coins:run.coins, ws:{dmg:wStats(player.weapons[0]).dmg, cd:wStats(player.weapons[0]).cd, range:wStats(player.weapons[0]).range, crit:wStats(player.weapons[0]).critBonus}};
          out.slot=document.querySelector('#slot1 .slotName').textContent; out.rar=document.querySelector('#slot1 .slotRar').textContent;
          out.chip=(document.querySelector('[data-testid="chipOathPassive"]')||{}).textContent||''; out.sw=(document.querySelector('[data-testid="chipOathSword"]')||{}).textContent||'';
          out.passiveLo=oathPassiveActive(); player.hp=Math.floor(player.maxHp*0.5); updateHud(); out.passiveHi=oathPassiveActive();
          out.chip2=(document.querySelector('[data-testid="chipOathPassive"]')||{}).textContent||'';
          openBuildModal(); out.build=((document.querySelector('[data-testid="buildPassive"]')||{}).textContent||''); out.buildSw=((document.querySelector('[data-testid="buildOathSword"]')||{}).textContent||''); closeModals();
          out.w0=w0;
          return out; }""")
        out['errs'] = errs[:8]
        print(json.dumps(out, ensure_ascii=False, indent=1))
        browser.close()
    qa.srv.shutdown()
