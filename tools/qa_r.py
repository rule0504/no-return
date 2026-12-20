# -*- coding: utf-8 -*-
"""R 섹션(v2.0)만 단독 실행하는 빠른 QA 러너."""
import os, sys, json, textwrap, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qa
from playwright.sync_api import sync_playwright

src = open(qa.__file__, encoding='utf-8').read()
a = src.index('        # ================= R. v2.0 대확장')
b = src.index('\n        browser.close()\n    srv.shutdown()')
block = textwrap.dedent(src[a:b])

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ns = {'__name__': '__qa_r__', 'ok': qa.ok, 'st': qa.st, 'shot': qa.shot, 'new_page': qa.new_page, 'URL': qa.URL,
              'os': os, 'json': json, 'browser': browser, 'screen_pos': qa.screen_pos, 'results': qa.results}
        try:
            exec(compile(block, 'qa_R', 'exec'), ns)
        except Exception:
            traceback.print_exc()
        finally:
            browser.close()
    qa.srv.shutdown()
    fails = [r for r in qa.results if not r[0]]
    print('\n==== R SUMMARY: %d checks, %d PASS, %d FAIL ====' % (len(qa.results), len(qa.results) - len(fails), len(fails)))
    for f in fails: print('  FAILED:', f[1], '::', str(f[2])[:400])
    return 0 if not fails else 1

if __name__ == '__main__':
    sys.exit(main())
