import sys
sys.path.insert(0,'/workspace/work/no-return')
import qa
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True,args=['--no-sandbox'])
    pg=b.new_page(viewport={'width':1280,'height':720})
    pg.on('console', lambda m: print('CONSOLE', m.type, m.text[:400]) if m.type=='error' else None)
    pg.on('pageerror', lambda e: print('PAGEERROR', str(e)[:800]))
    pg.goto(qa.URL, wait_until='load')
    pg.wait_for_timeout(1500)
    print('hasNR', pg.evaluate("typeof window.__NR"))
    b.close()
