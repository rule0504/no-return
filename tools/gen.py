import json, subprocess, sys, os
P = json.load(open('tools/prompts.json'))
group = sys.argv[1]; names = sys.argv[2:]
if group == 'sprites':
    for n in names:
        prompt = P['STYLE'] + P['sprites'][n] + P['TAIL']
        raw = f'art_src/{n}_raw.png'; out = f'art_src/{n}.webp'
        if not os.path.exists(raw):
            subprocess.run(['images', prompt, '--out', raw], check=True, stdout=subprocess.DEVNULL)
        r = subprocess.run(['python3', 'tools/key.py', raw, out, '560', '86'], capture_output=True, text=True)
        print(n, r.stdout.strip() or r.stderr.strip(), flush=True)
elif group == 'enemies':
    for n in names:
        prompt = P['enemies'][n]
        raw = f'art_src/{n}_raw.png'; out = f'art_src/{n}.webp'
        if not os.path.exists(raw):
            subprocess.run(['images', prompt, '--out', raw], check=True, stdout=subprocess.DEVNULL)
        mh = '640' if n.startswith('boss') else '340'
        r = subprocess.run(['python3', 'tools/key.py', raw, out, mh, '86'], capture_output=True, text=True)
        print(n, r.stdout.strip() or r.stderr.strip(), flush=True)
