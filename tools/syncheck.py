import sys, glob
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True,args=['--no-sandbox'])
    pg=b.new_page()
    pg.goto('about:blank')
    for f in sorted(glob.glob('/workspace/work/no-return/src/*.js')):
        code=open(f,encoding='utf-8').read()
        r=pg.evaluate("""(code)=>{ try { new Function(code); return 'ok'; } catch(e){ return e.message + ' @ ' + (e.stack||'').split('\\n')[0]; } }""", code)
        print(f.split('/')[-1], r)
    b.close()
