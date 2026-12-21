import sys
sys.path.insert(0,'/workspace/work/no-return')
import qa
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True,args=['--no-sandbox'])
    ctx,pg,errs=qa.new_page(b, vp=(1280,720)); pg.wait_for_timeout(600)
    print(pg.evaluate("({j:__NR.geom.slashInkExtent('jester',5.0), k:__NR.geom.slashInkExtent('katana',2.2), J:__NR.geom.slashInkExtent('jester',4.18879)})"))
    b.close()
