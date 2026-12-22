# -*- coding: utf-8 -*-
"""v2.5.7 스모크 — 빌드 로드/카탈로그/신규 5직업 Q 동작 + 로비 34직업 스크롤 레이아웃 빠른 확인."""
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
    pg.goto(qa.URL); pg.wait_for_timeout(1500)
    print('LOAD ERRORS:', errs[:5])
    res = pg.evaluate(r"""()=>{
      const T=__NR.test, out={};
      out.ver=GAME.ver; out.nCls=CLASSES.length; out.nW=WT_IDS.length;
      out.tiles=document.querySelectorAll('.classTile').length;
      out.newCls=CLASSES.slice(-5).map(c=>[c.id,c.ko,c.weapon,c.skill.name,c.skill.cd,c.base]);
      out.assets=Object.keys(ASSET_URI).filter(k=>/sulfur_pyro|forbidden_scribe|citadel_arbalist|freischutz|heavy_gunner/.test(k));
      return out; }""")
    print(json.dumps(res, ensure_ascii=False)[:1500])

    qres = pg.evaluate(r"""()=>{
      const T=__NR.test, out={};
      const orig=Math.random;
      const setup=(cid)=>{ T.clearSave(); T.unlockAll(); save.classes[cid].unlocked=true; App.curClass=cid; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
        __NR.closeModals(); player.aim=0; player.atkCd=0; player.atkAnim=null; player.swingDir=1; enemies.splice(0); fx.length=0; projectiles.length=0; zones.length=0; player.skillCd=0; };
      const mk=(dx,dy,hp)=>{ const e=spawnEnemy('brute',{x:dx,y:dy}); e.hp=hp||1e9; e.maxHp=hp||1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; return e; };
      const step=(n,dt)=>{ for(let i=0;i<n;i++){ enemies.forEach(e=>{e.spd=0;e.atkCd=999;}); updateRun(dt||0.02); } };
      Math.random=()=>0.99;
      // pyro
      setup('sulfur_pyro');
      const p1=mk(480+120, 430-28), p2=mk(480-60, 430-28+100), pFar=mk(480+300, 430-28);
      useSkill();
      out.pyro={cd:+player.skillCd.toFixed(2), d1:Math.round(1e9-p1.hp), dFar:Math.round(1e9-pFar.hp), burn:p1.burn, burnT:+(p1.burnT||0).toFixed(2), zones:zones.map(z=>[z.type,z.r,z.dur,z.iv]), fx:[...new Set(fx.map(f=>f.type))], slow0:+(p1.slow||0)};
      step(60,0.05);
      out.pyro.zoneLeft=zones.length; out.pyro.slow=+(p1.slow||0).toFixed(2); out.pyro.d1After=Math.round(1e9-p1.hp);
      // scribe
      setup('forbidden_scribe');
      const s1=mk(480+92, 430-28), s2=mk(480+92+100, 430-28), sFar=mk(480+92+260, 430-28);
      useSkill();
      out.scribe={cd:+player.skillCd.toFixed(2), d1:Math.round(1e9-s1.hp), d2:Math.round(1e9-s2.hp), dFar:Math.round(1e9-sFar.hp), root:+(s1.root||0).toFixed(2), bleed:+(s1.bleedT||0).toFixed(2), fx:[...new Set(fx.map(f=>f.type))]};
      // arbalist
      setup('citadel_arbalist');
      const a1=mk(480+120, 430-28), a2=mk(480+260, 430-28), aOff=mk(480+120, 430-28+90), aEnd=mk(clamp(480+ARBALIST_CFG.maxDist, ROOM.F.x1+10, ROOM.F.x2-10)-40, 430-28);
      useSkill();
      const aImm=[Math.round(1e9-a1.hp), Math.round(1e9-a2.hp), Math.round(1e9-aOff.hp)];
      out.arb={cd:+player.skillCd.toFixed(2), imm:aImm, pending:!!player.arbalistQ, fx0:[...new Set(fx.map(f=>f.type))]};
      step(14,0.02);
      out.arb.pendingAfter=!!player.arbalistQ; out.arb.dEnd=Math.round(1e9-aEnd.hp); out.arb.d1After=Math.round(1e9-a1.hp); out.arb.fxAfter=[...new Set(fx.map(f=>f.type))];
      // freischutz (2 enemies)
      setup('freischutz');
      const f1=mk(480+150, 430-28), f2=mk(480+220, 430-28+60);
      useSkill();
      step(50,0.02);
      out.fr={cd:+player.skillCd.toFixed(2), pending:!!player.freischutzQ, d1:Math.round(1e9-f1.hp), d2:Math.round(1e9-f2.hp), chains:fx.filter(f=>f.type==='q_chain').length, devil:fx.filter(f=>f.type==='q_devilburst').length, fx:[...new Set(fx.map(f=>f.type))]};
      // freischutz single enemy
      setup('freischutz'); const fs1=mk(480+150, 430-28); useSkill(); step(50,0.02);
      out.fr1={d:Math.round(1e9-fs1.hp), chains:fx.filter(f=>f.type==='q_chain').length, devil:fx.filter(f=>f.type==='q_devilburst').length};
      // heavy gunner
      setup('heavy_gunner'); const g1=mk(480+150, 430-28); g1.r=26;
      useSkill();
      out.gun={cd:+player.skillCd.toFixed(2), active:!!player.gunnerQ, guard:+(player.buffs.gunnerGuard||0).toFixed(2)};
      player.invuln=0; player.rollT=0; const hp0=player.hp; hurtPlayer(100,'test'); out.gun.hurtWithGuard=hp0-player.hp;
      step(30,0.02);
      out.gun.proj=projectiles.length; out.gun.d1=Math.round(1e9-g1.hp); out.gun.burnT=+(g1.burnT||0).toFixed(2); out.gun.shot=player.gunnerQ?player.gunnerQ.shot:-1;
      step(150,0.02);
      out.gun.activeAfter=!!player.gunnerQ; out.gun.guardAfter=+(player.buffs.gunnerGuard||0).toFixed(2); out.gun.fx=[...new Set(fx.map(f=>f.type))];
      Math.random=orig;
      return out; }""")
    print('Q:', json.dumps(qres, ensure_ascii=False)[:3000])
    print('ERRORS AFTER:', errs[:8])
    ctx.close()

    # lobby measurements
    for (dw, dh, mob) in [(1200, 800, False), (1024, 600, False), (844, 390, True)]:
        c2 = browser.new_context(viewport={'width': dw, 'height': dh}, is_mobile=mob, has_touch=mob)
        p2 = c2.new_page(); p2.goto(qa.URL); p2.wait_for_timeout(1000)
        m = p2.evaluate(r"""()=>{
          const g=document.querySelector('#classGrid'), pc=document.querySelector('#panelClasses'), pr=pc.getBoundingClientRect(), gr=g.getBoundingClientRect();
          const tiles=[...document.querySelectorAll('.classTile')]; const t0=tiles[0].getBoundingClientRect();
          const cs=getComputedStyle(g);
          const btn=document.querySelector('#btnParty').getBoundingClientRect(), ent=document.querySelector('#btnEnter').getBoundingClientRect();
          const lp=document.querySelector('.classTile .lockPrice').getBoundingClientRect(), nm=document.querySelector('.classTile .cName').getBoundingClientRect();
          return {n:tiles.length, cols:cs.gridTemplateColumns.split(' ').length, overflowY:cs.overflowY, scrollH:g.scrollHeight, clientH:g.clientHeight, scrollW:g.scrollWidth, clientW:g.clientWidth,
            tileH:+t0.height.toFixed(1), tileW:+t0.width.toFixed(1), compact:document.body.classList.contains('compact'),
            gridInPanel: gr.x>=pr.x-0.5 && gr.right<=pr.right+0.5 && gr.bottom<=pr.bottom+0.5, gridH:+gr.height.toFixed(1), panelH:+pr.height.toFixed(1),
            btnIn: btn.x>=0&&btn.right<=innerWidth&&btn.y>=0&&btn.bottom<=innerHeight, entIn: ent.x>=0&&ent.right<=innerWidth&&ent.y>=0&&ent.bottom<=innerHeight,
            priceTopRight: lp.right<=t0.right && lp.top>=t0.top-0.5 && lp.bottom < nm.top+0.5, ovPrice: !(lp.bottom <= nm.top+0.5 || lp.top >= nm.bottom-0.5), badge:document.querySelector('#panelClasses h2 small').textContent};
        }""")
        print('LOBBY %dx%d:' % (dw, dh), json.dumps(m, ensure_ascii=False))
        p2.screenshot(path='/workspace/work/murim-shots/v257/lobby_%dx%d.png' % (dw, dh))
        c2.close()
    browser.close()
