# -*- coding: utf-8 -*-
"""qa.py 를 구간별로 나눠 실행하는 러너 (단일 셸 명령 300초 제한 대응).
usage: ./run_qa.sh tools/qa_split.py p1 [p2 ...]
  p1 = A~N (로비~PWA) / p2 = O~R (로그인~v2.0) / p3 = S (v2.1~v2.2 신규) / pai = v2.5.6 시너지 압축 배지
"""
import os, sys, textwrap, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qa
from playwright.sync_api import sync_playwright

src = open(qa.__file__, encoding='utf-8').read()
PARTS = {
    'p1': ('        ctx, pg, errs = new_page(browser)', '        # ================= O. v1.1.0'),
    'p2': ('        # ================= O. v1.1.0', '        # ================= S. v2.1'),
    'p3': ('        # ================= S. v2.1', '        # ================= V. v2.2'),
    'p3r': ('        # ================= R. v2.0', '        # ================= V. v2.2'),
    'p23': ('        # ================= O. v1.1.0', '\n        browser.close()\n    srv.shutdown()'),
    'pv': ('        # ================= V. v2.2', '        # ================= W. v2.2.1'),
    'pw': ('        # ================= W. v2.2.1', '        # ================= X. v2.2.2'),
    'px': ('        # ================= X. v2.2.2', '        # ================= Y. v2.3.0'),
    'py': ('        # ================= Y. v2.3.0', '        # ================= Z. v2.3.2'),
    'pz': ('        # ================= Z. v2.3.2', '        # ================= AA. v2.3.3'),
    'paa': ('        # ================= AA. v2.3.3', '        # ================= AB. v2.3.4'),
    'pab': ('        # ================= AB. v2.3.4', '        # ================= AC. v2.4.0'),
    'pac': ('        # ================= AC. v2.4.0', '        # ================= AD. v2.5.0'),
    'pad': ('        # ================= AD. v2.5.0', '        # ================= AE. v2.5.1'),
    'pae': ('        # ================= AE. v2.5.1', '        # ================= AF. v2.5.2'),
    'paf': ('        # ================= AF. v2.5.2', '        # ================= AG. v2.5.3'),
    'pag': ('        # ================= AG. v2.5.3', '        # ================= AH. v2.5.4'),
    'pah': ('        # ================= AH. v2.5.4', '        # ================= AI. v2.5.6'),
    'pai': ('        # ================= AI. v2.5.6', '        # ================= AJ. v2.5.6'),
    'paj': ('        # ================= AJ. v2.5.6', '        # ================= AK. v2.5.7'),
    'pak': ('        # ================= AK. v2.5.7', '        # ================= AL. v2.6.0'),
    'pal': ('        # ================= AL. v2.6.0', '        # ================= AM. v2.6.0'),
    'pam': ('        # ================= AM. v2.6.0', '        # ================= AN. v2.6.0'),
    'pan': ('        # ================= AN. v2.6.0', '        # ================= AO. v2.6.1'),
    'pao': ('        # ================= AO. v2.6.1', '        # ================= AP. v2.6.2'),
    'pap': ('        # ================= AP. v2.6.2', '        # ================= AQ. v2.6.4'),
    'paq': ('        # ================= AQ. v2.6.4', '        # ================= AR. v2.6.4'),
    'par': ('        # ================= AR. v2.6.4', '        # ================= AS. v2.6.5'),
    'pas': ('        # ================= AS. v2.6.5', '\n        browser.close()\n    srv.shutdown()'),
}


def main():
    names = sys.argv[1:] or ['p1', 'p2', 'p3']
    for name in names:
        a, b = PARTS[name]
        ia = src.index(a); ib = src.index(b, ia)
        _raw = src[ia:ib]
        # v2.5.0 — 블록 안에 열 0에서 시작하는 원시 문자열(목 WebSocket JS)이 있어도 안전하게 8칸 들여쓰기만 제거
        block = '\n'.join((ln[8:] if ln.startswith('        ') else ln) for ln in _raw.split('\n')) if _raw.startswith('        ') else textwrap.dedent(_raw)
        qa.results.clear()
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
            ns = {k: v for k, v in vars(qa).items() if not k.startswith('__')}
            ns['browser'] = browser
            print('\n########## %s ##########' % name, flush=True)
            try:
                exec(compile(block, 'qa_' + name, 'exec'), ns)
            except Exception:
                traceback.print_exc()
            finally:
                try: browser.close()
                except Exception: pass
        fails = [r for r in qa.results if not r[0]]
        print('\n==== %s SUMMARY: %d checks, %d PASS, %d FAIL ====' % (name, len(qa.results), len(qa.results) - len(fails), len(fails)), flush=True)
        for f in fails:
            print('  FAILED:', f[1], '::', str(f[2])[:400], flush=True)
    qa.srv.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
