import json, subprocess, sys, os
P = json.load(open('work/no-return/tools/prompts.json'))
group = sys.argv[1]; names = sys.argv[2:]
for n in names:
    prompt = (P['STYLE'] + P['sprites'][n] + P['TAIL']) if group == 'sprites' else P['enemies'][n]
    raw = f'work/no-return/art_src/{n}_raw.png'; out = f'work/no-return/art_src/{n}.webp'
    if not os.path.exists(raw):
        r = subprocess.run(['images', prompt, '--out', raw], capture_output=True, text=True)
        if not os.path.exists(raw):
            print(n, 'GEN FAILED', r.stdout[-200:], r.stderr[-200:], flush=True); continue
    mh = '560' if group == 'sprites' else ('640' if n.startswith('boss') else '340')
    r = subprocess.run(['python3', 'work/no-return/tools/key.py', raw, out, mh, '86'], capture_output=True, text=True)
    print(n, r.stdout.strip() or r.stderr.strip()[-300:], flush=True)
