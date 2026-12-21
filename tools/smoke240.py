import sys, os
sys.path.insert(0, '/workspace/work/no-return')
import qa
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True,args=['--no-sandbox'])
    ctx,pg,errs=qa.new_page(b, vp=(1280,720))
    pg.wait_for_timeout(1200)
    out=pg.evaluate("""()=>{
      const T=__NR.test; T.clearSave(); T.unlockAll();
      const counts={cls:CLASSES.length, wt:WT_IDS.length, relics:RELICS.length, syn:SYNERGIES.length, bless:BLESSINGS.length};
      App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
      run.room.cleared=true; run.depth=2; run.room.type='battle'; const d3=rollDoors(); const n3=d3.length;
      T.addRelic('torn_map'); const d4=rollDoors(); const n4=d4.length; const x4=d4.map(d=>d.x);
      T.addRelic('pack'); const sc=slotCount();
      const ws={}; for(const t of ['chainsaw','horn_cannon','kaleidoscope','leech_hive','jester_scythe','gauntlet','brazier_flail','parry_katana','gatling']){ ws[t]=!!WTYPES[t]; }
      const items={}; items.chainsaw=(()=>{T.equip('chainsaw',0,null); enemies.splice(0); const e=spawnEnemy('brute',{x:player.x+50,y:player.y}); e.hp=e.maxHp=99999; player.aim=0; doAttack(); return {hp:99999-e.hp, bleed:e.bleed, bleedT:e.bleedT};})();
      return {counts, n3, n4, x4, sc, ws, items, modal:App.modal&&App.modal.type, hasS3: !!document.getElementById('slot3'), cls:CLASSES.map(c=>c.id)};
    }""")
    print(out)
    print('ERRS', errs[:10])
    b.close()
