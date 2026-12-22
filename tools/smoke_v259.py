#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.9 로직 스모크 — 아트 없이 SANITY Q 특화 · 5대 화신 Q · 신규 무기 로직만 빠르게 검증 (Playwright)."""
import os, sys, json, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qa
from playwright.sync_api import sync_playwright

JS = r"""
()=>{
  const T=__NR.test, out={};
  // ---- SANITY Q 특화 ----
  T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
  run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
  player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; player.skillCd=0; App.paused=true;
  const mk=()=>{ enemies.splice(0); const e=spawnEnemy('brute',{x:480,y:346}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; return e; };
  const setSan=(lob, upg)=>{ player.stats.SANITY=lob; run.upg={STR:0,SPD:0,VIT:0,GREED:0,SANITY:upg}; };
  setSan(0,0); let e=mk(); player.skillCd=0; useSkill(); const d0=999999-e.hp;
  setSan(10,0); e=mk(); player.skillCd=0; useSkill(); const d10=999999-e.hp;
  setSan(0,10); e=mk(); player.skillCd=0; useSkill(); const du10=999999-e.hp;
  setSan(10,10); e=mk(); player.skillCd=0; useSkill(); const d1010=999999-e.hp;
  out.dmg={d0:+d0.toFixed(1), d10:+d10.toFixed(1), du10:+du10.toFixed(1), d1010:+d1010.toFixed(1), rLob:+(d10/d0).toFixed(3), rUpg:+(du10/d0).toFixed(3), rBoth:+(d1010/d0).toFixed(3)};
  setSan(0,0); out.cd0=skillCdMax('exec',1);
  setSan(10,0); out.cd10=skillCdMax('exec',1);
  setSan(0,10); out.cdu10=skillCdMax('exec',1);
  setSan(10,10); out.cd1010=skillCdMax('exec',1);
  setSan(100,100); out.cdFloor=+sanitySkillCdMul().toFixed(3);
  setSan(10,0); out.mulLob=+sanitySkillDmgMul().toFixed(3); setSan(0,10); out.mulUpg=+sanitySkillDmgMul().toFixed(3);
  setSan(10,0); player.skillCd=0; mk(); useSkill(); out.cdSet10=+player.skillCd.toFixed(2);
  setSan(0,0); player.skillCd=0; mk(); useSkill(); out.cdSet0=+player.skillCd.toFixed(2);

  // ---- 5대 화신 Q ----
  const fresh=(id)=>{ T.clearSave(); T.unlockAll(); App.curClass=id; startRun(); showHud(); closeModals(); player.god=true;
    run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
    player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; player.skillCd=0; App.paused=true; return player; };
  const mk2=(dx,dy,hp)=>{ const e=spawnEnemy('brute',{x:480+dx,y:470-28+dy}); e.hp=e.maxHp=hp||999999; e.spd=0; e.atkCd=999; return e; };
  fresh('ruin_avatar'); let e1=mk2(0,-96), e2=mk2(260,0); const hp1=e1.hp; useSkill();
  out.ruin={types:Array.from(new Set(fx.map(f=>f.type))), dmg:+(hp1-e1.hp).toFixed(1), farUntouched:e2.hp===999999, kb:+Math.hypot(e1.kbx||0,e1.kby||0).toFixed(0), bleed:+(e1.bleedT||0).toFixed(1), cd:+player.skillCd.toFixed(2), q:fx.filter(f=>f.type==='q_ruin_slam').map(f=>({r:f.r,riftR:f.riftR}))};
  fresh('gale_avatar'); let g1=mk2(0,-60); const gh=g1.hp, gx0=player.x, gy0=player.y; useSkill();
  out.gale={types0:Array.from(new Set(fx.map(f=>f.type))), galeQ:!!player.galeQ, dash0:!!player.galeDash};
  for (let i=0;i<40;i++) updateRun(0.02);
  out.gale.dmg=+(gh-g1.hp).toFixed(1); out.gale.bleed=+(g1.bleedT||0).toFixed(1); out.gale.slashes=fx.filter(f=>f.type==='slash').length; out.gale.ghosts=fx.filter(f=>f.type==='q_gale').length; out.gale.back=+Math.hypot(player.x-gx0, player.y-gy0).toFixed(2); out.gale.ended=!player.galeQ && !player.galeDash; out.gale.cd=+player.skillCd.toFixed(2);
  fresh('immortal_avatar'); let i1=mk2(0,-70); player.hp=player.maxHp-100; const ihp=i1.hp; useSkill();
  out.imm={shield:player.rune?player.rune.hp:0, shieldMax:player.rune?player.rune.max:0, maxHp:player.maxHp, dmgLost100:+(ihp-i1.hp).toFixed(1), kb:+Math.hypot(i1.kbx||0,i1.kby||0).toFixed(0), types:Array.from(new Set(fx.map(f=>f.type))), bleed:+(i1.bleedT||0).toFixed(1), cd:+player.skillCd.toFixed(2)};
  fresh('immortal_avatar'); let i2=mk2(0,-70); player.hp=player.maxHp-5; const ihp2=i2.hp; useSkill(); out.imm.dmgLost5=+(ihp2-i2.hp).toFixed(1);
  fresh('desire_avatar'); let d1=mk2(0,-84); const dh=d1.hp; useSkill();
  out.desire={types1:Array.from(new Set(fx.map(f=>f.type))), dmg1:+(dh-d1.hp).toFixed(1), slotQ:!!player.slotQ, reels:player.slotQ?player.slotQ.reels.slice():null, kb:+Math.hypot(d1.kbx||0,d1.kby||0).toFixed(0), cd:+player.skillCd.toFixed(2)};
  out.desire.res={crown3:desireSlotResult(['crown','crown','crown']), chalice3:desireSlotResult(['chalice','chalice','chalice']), skull3:desireSlotResult(['skull','skull','skull']), skull2:desireSlotResult(['skull','skull','crown']), mis:desireSlotResult(['crown','chalice','skull'])};
  player.slotQ.reels=['crown','crown','crown']; const hpBefore2=d1.hp; for(let i=0;i<40;i++) updateRun(0.02);
  out.desire.dmg2=+(hpBefore2-d1.hp).toFixed(1); out.desire.coinsDropped=pickups.filter(p=>p.kind==='coin').length; out.desire.slotEnd=!player.slotQ; out.desire.burst=fx.some(f=>f.type==='shockwave'&&f.col==='#ffe08a');
  fresh('desire_avatar'); let d2=mk2(0,-84); player.hp=100; player.fear=40; useSkill(); player.slotQ.reels=['chalice','chalice','chalice']; for(let i=0;i<40;i++) updateRun(0.02);
  out.desire.heal={hp:+player.hp.toFixed(1), fear:+player.fear.toFixed(1)};
  fresh('desire_avatar'); let d3=mk2(0,-84); player.madness=10; useSkill(); player.slotQ.reels=['crown','chalice','skull']; for(let i=0;i<40;i++) updateRun(0.02);
  out.desire.mis={mad:+player.madness.toFixed(1)};
  fresh('desire_avatar'); let d4=mk2(0,-84); useSkill(); player.slotQ.reels=['skull','skull','crown']; for(let i=0;i<40;i++) updateRun(0.02);
  out.desire.skull2={bleed:+(d4.bleedT||0).toFixed(1), bleedDps:+(d4.bleed||0).toFixed(1)};
  fresh('mind_avatar'); let m1=mk2(0,-70); player.fear=40; player.madness=30; player.torch=50; const mh=m1.hp; useSkill();
  out.mind={dmg:+(mh-m1.hp).toFixed(1), stun:+(m1.stun||0).toFixed(2), fear:+player.fear.toFixed(1), mad:+player.madness.toFixed(1), torch:+player.torch.toFixed(1), types:Array.from(new Set(fx.map(f=>f.type))), runeHoly:fx.some(f=>f.type==='rune'&&f.holy), cd:+player.skillCd.toFixed(2)};
  // ---- 무기 ----
  fresh('desire_avatar'); enemies.splice(0); pickups.length=0;
  const ea=spawnEnemy('brute',{x:480,y:400}); ea.hp=ea.maxHp=999999; ea.spd=0; ea.atkCd=999;
  damageEnemy(ea, 10, {crit:true, wtype:'avarice_scales', kb:0}); const coinN=pickups.filter(p=>p.kind==='coin').length; const val=pickups.filter(p=>p.kind==='coin').reduce((a,p)=>a+(p.val||0),0);
  const p1=pickups.length; damageEnemy(ea, 10, {crit:false, wtype:'avarice_scales', kb:0}); out.avarice={coinN:coinN, val:val, coinNoCrit:pickups.length-p1, critCoin:WTYPES.avarice_scales.critCoin};
  fresh('mind_avatar'); projectiles.length=0; fx.length=0; player.atkCd=0; const W=wStats(player.weapons[0]); doAttack();
  const pj=projectiles[projectiles.length-1];
  out.halo={n:projectiles.length, type:pj&&pj.type, dmg:pj&&+pj.dmg.toFixed(1), r:pj&&pj.r, pierce:pj&&pj.pierce, life:pj&&+pj.maxLife.toFixed(2), range:pj&&pj.range, shape:PROJ_SHAPE.halo_wheel, muzzle:fx.filter(f=>f.type==='muzzle').map(f=>f.kind), wdmg:W.dmg};
  fresh('gale_avatar'); fx.length=0; player.atkCd=0; const wc=spawnEnemy('brute',{x:480,y:420}); wc.hp=wc.maxHp=999999; wc.spd=0; wc.atkCd=999; doAttack();
  out.wind={slashes:fx.filter(f=>f.type==='slash').map(f=>({style:f.style, range:f.range, arc:f.arc, wtype:f.wtype})), dmg:+(999999-wc.hp).toFixed(1), cd:+atkInterval(wStats(player.weapons[0])).toFixed(3)};
  // ---- 파티 원격 ----
  out.remote={}; fx.length=0;
  for (const c of ['ruin_avatar','gale_avatar','immortal_avatar','desire_avatar','mind_avatar']){ const n0=fx.length; try{ partyRemoteSkillFx(c, 480, 430, 0.2); const part=fx.slice(n0); out.remote[c]={n:part.length, remote:part.every(f=>f.remote===true), types:Array.from(new Set(part.map(f=>f.type)))}; }catch(err){ out.remote[c]={err:String(err)}; } }
  enemies.splice(0); projectiles.length=0; fx.length=0;
  try { const w=mkWeapon('halo_wheel',0,null); const m={rx:480, ry:470, aim:0}; partyRemoteAttackFx(m, w, 0, 1, false); out.haloVis={types:Array.from(new Set(fx.map(f=>f.type))), n:projectiles.length, pt:projectiles[projectiles.length-1]&&projectiles[projectiles.length-1].type, dmg:projectiles[projectiles.length-1]&&projectiles[projectiles.length-1].dmg}; } catch(err){ out.haloVis={err:String(err)}; }
  try { const w=mkWeapon('ruin_maul',0,null); const m={rx:480, ry:470, aim:0}; fx.length=0; partyRemoteAttackFx(m, w, 0, 1, false); out.maulVis={types:Array.from(new Set(fx.map(f=>f.type))), style:fx.filter(f=>f.type==='slash').map(f=>f.style)}; } catch(err){ out.maulVis={err:String(err)}; }
  // ---- 사망/기절/정화 등 로직 후 상태 ----
  out.ver=GAME.ver;
  return out; }
"""


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ctx = browser.new_context(viewport={'width': 1280, 'height': 720})
        pg = ctx.new_page(); errs = []
        pg.on('console', lambda m: errs.append('console::' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror::' + str(e)))
        pg.goto(qa.URL); pg.wait_for_timeout(1500)
        try:
            out = pg.evaluate(JS)
        except Exception as e:
            print('EVAL ERROR', e); traceback.print_exc(); browser.close(); qa.srv.shutdown(); return 1
        print(json.dumps(out, ensure_ascii=False, indent=1))
        print('ERRS', errs[:8])
        browser.close()
    qa.srv.shutdown()
    return 0

if __name__ == '__main__':
    sys.exit(main())
