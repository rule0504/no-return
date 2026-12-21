#!/usr/bin/env python3
"""Build work/no-return/index.html from src/ parts."""
import os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, 'src')
def rd(n): return open(os.path.join(SRC, n), encoding='utf-8').read()
shell = rd('shell.html')
css = rd('style.css') + '\n' + rd('ui.css')
js = '\n'.join('/* ===== %s ===== */\n%s' % (n, rd(n)) for n in ['assets.js', 'data.js', 'ornaments.js', 'art.js', 'game.js', 'cloud.js', 'party.js', 'ui.js'])
out = shell.replace('/*__CSS__*/', css).replace('/*__JS__*/', js)
dst = os.path.join(BASE, 'index.html')
open(dst, 'w', encoding='utf-8').write(out)
print('built', dst, len(out), 'chars')
