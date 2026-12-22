# -*- coding: utf-8 -*-
"""v2.5.6 스모크 — 빌드 로드/카탈로그/신규 2무기/신규 6직업 Q 동작 빠른 확인."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qa
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
    errs = []
    ctx = browser.new_context(viewport={'width': 1280, 'height': 720})
    pg = ctx.new_page()
    pg.on('console', lambda m: errs.append('console::' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror::' + str(e)))
    pg.goto(qa.URL); pg.wait_for_timeout(1400)
    print('LOAD ERRORS:', errs[:5])
    res = pg.evaluate(r"""()=>{
      const T=__NR.test, out={};
      out.ver=GAME.ver; out.nCls=CLASSES.length; out.nW=WT_IDS.length;
      out.tiles=document.querySelectorAll('.classTile').length;
      out.newCls=CLASSES.slice(-6).map(c=>[c.id,c.ko,c.weapon,c.skill.name,c.skill.cd,c.base]);
      out.w=(()=>{ const o={}; for(const t of ['spiral_lance','double_halberd','parry_katana']){ const W=WTYPES[t]; o[t]=[W.ko,W.cat,W.dmg,W.cd,W.range,W.arc,WEAPON_FAMILY[t],WEAPON_SPRITE[t].len,HAND_WEAPON_SPRITE[t].len]; } return o; })();
      out.assets=Object.keys(ASSET_URI).filter(k=>/blood_knight|horn_halberdier|blind_iaido|monster_butcher|blood_brawler|mask_duelist|spiral_lance|double_halberd/.test(k));
      return out; }""")
    print(json.dumps(res, ensure_ascii=False)[:1800])

    # weapons behavior
    wres = pg.evaluate(r"""()=>{
      const T=__NR.test, out={};
      T.clearSave(); T.unlockAll(); App.curClass='blood_knight'; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
      __NR.closeModals(); player.aim=0; player.atkCd=0; player.atkAnim=null; player.swingDir=1;
      const pc={x:player.x+4, y:player.y-28};
      const mk=(ang,dist)=>{ enemies.splice(0); const e=spawnEnemy('brute',{x:pc.x+Math.cos(ang)*dist, y:pc.y+Math.sin(ang)*dist}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; e.kbImmune=true; return e; };
      const orig=Math.random; Math.random=()=>0.99;
      // spiral_lance
      T.equip('spiral_lance',0,null); let e=mk(0.0, 120); fx.length=0; player.atkCd=0; player.attackCount=0; doAttack();
      out.lance={dmg:Math.round(1e9-e.hp), fxs:fx.map(f=>[f.type,f.style||f.wtype||'',f.range,f.arc])};
      // double_halberd combo
      T.equip('double_halberd',0,null); e=mk(0.0, 100); const dm=[]; const fr=[]; const fa=[]; const fs=[];
      for(let k=0;k<3;k++){ const h0=e.hp; fx.length=0; player.atkCd=0; doAttack(); dm.push(Math.round(h0-e.hp)); const s0=fx.find(f=>f.type==='slash'); fr.push(s0.range); fa.push(+s0.arc.toFixed(2)); fs.push(s0.style); }
      out.halberd={dm, fr, fa, fs, step:player.comboStep, bleedT:+(e.bleedT||0).toFixed(1)};
      out.halberd3rangeHit=(()=>{ T.equip('double_halberd',0,null); player.comboStep=2; let e2=mk(0.0,158); const h0=e2.hp; player.atkCd=0; doAttack(); return Math.round(h0-e2.hp); })();
      Math.random=orig;
      return out; }""")
    print('WEAPONS:', json.dumps(wres, ensure_ascii=False)[:1500])

    # Q skills per class
    qres = pg.evaluate(r"""()=>{
      const T=__NR.test, out={};
      const orig=Math.random;
      for (const cid of ['blood_knight','horn_halberdier','blind_iaido','monster_butcher','blood_brawler','mask_duelist']) {
        T.clearSave(); T.unlockAll(); save.classes[cid].unlocked=true; App.curClass=cid; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
        __NR.closeModals(); player.aim=0; player.atkCd=0; player.atkAnim=null; player.swingDir=1;
        const mk=(ang,dist)=>{ const e=spawnEnemy('brute',{x:480+Math.cos(ang)*dist, y:402+Math.sin(ang)*dist}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; return e; };
        enemies.splice(0); const e1=mk(0.0, 80), e2=mk(0.5, 90), e3=mk(-0.4, 100);
        fx.length=0; Math.random=()=>0.99;
        const r={hp:[e1.hp,e2.hp,e3.hp]};
        if (cid === 'blind_iaido') {
          player.skillCd=0; useSkill();
          r.stance=!!player.iaidoStance; r.cdAfterPress=+player.skillCd.toFixed(2);
          // simulate one attack during stance (marks)
          player.atkCd=0; doAttack();
          r.marked = e1.iaidoMarked || false;
          r.marksN = player.iaidoStance ? player.iaidoStance.list.length : -1;
          // sheath by second Q press
          useSkill();
          r.sheathed = !player.iaidoStance; r.cdAfterSheath=+player.skillCd.toFixed(2);
        } else {
          player.skillCd=0; useSkill();
          r.cdAfter=+player.skillCd.toFixed(2);
          for(let i=0;i<70;i++){ enemies.forEach(e=>{e.spd=0;e.atkCd=999;}); updateRun(0.02); }
        }
        Math.random=orig;
        r.dmg=[Math.round(1e9-e1.hp),Math.round(1e9-e2.hp),Math.round(1e9-e3.hp)];
        r.root=+(e1.root||0).toFixed(2); r.stun=+(e1.stun||0).toFixed(2); r.bleed=+(e1.bleedT||0).toFixed(2); r.slow=+(e1.slow||0).toFixed(2);
        r.fx=[...new Set(fx.map(f=>f.type))];
        r.fxN=fx.length;
        out[cid]=r;
      }
      return out; }""")
    print('Q:', json.dumps(qres, ensure_ascii=False)[:2600])
    print('ERRORS AFTER:', errs[:8])
    browser.close()
