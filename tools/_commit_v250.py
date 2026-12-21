import subprocess, os
def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)
out = run("git status --porcelain").stdout.splitlines()
nonshots=[]; shots=[]
for ln in out:
    st=ln[:2]; p=ln[3:].strip()
    if p.startswith('"') and p.endswith('"'): p=p[1:-1]
    if p.startswith('shots/'): shots.append((p, os.path.getsize(p) if os.path.exists(p) else 0))
    else: nonshots.append(p)
print('nonshots', len(nonshots), 'shots', len(shots))
who = ['-c','user.name=rule','-c','user.email=rule@pickle.local']
run('git add ' + ' '.join('"%s"' % p for p in nonshots))
m1 = "👥 v2.5.0 2~4인 실시간 파티·전 층 대형 방(1.8x/2.4x)·인원별 몹 HP(1.8/2.5/3.2x)·랭킹 4탭 분리 — src/party.js(Supabase Realtime 순수 WebSocket) · 파티 대기실/초대코드 · 호스트 권위 동기화(pos 12Hz 스로틀·es 8Hz·이벤트) · 빈사/부활/전멸 · ROOM 배율 getter/카메라 추적/배경 재굽기 · HP 배율 · 랭킹 party_size 4탭+42703 폴백 · QA AD 47 · 전체 1263 PASS · 가이드 ⑩ · README"
r = subprocess.run(['git'] + who + ['commit', '-q', '-m', m1], capture_output=True, text=True)
print('commit1', r.returncode, r.stderr[-200:])
batches=[]; cur=[]; sz=0
for p,s in sorted(shots):
    if cur and sz + s > 24*1024*1024:
        batches.append(cur); cur=[]; sz=0
    cur.append(p); sz += s
if cur: batches.append(cur)
print('batches', [len(b) for b in batches], [round(sum(os.path.getsize(p) for p in b if os.path.exists(p))/1e6,1) for b in batches])
for i,b in enumerate(batches):
    run('git add ' + ' '.join('"%s"' % p for p in b))
    m = "📸 v2.5.0 QA 스크린샷 갱신 (%d/%d) — 파티 모달/대기실·2인 1.8x·4인 2.4x·빈사/부활/전멸·랭킹 4탭(_qa_v250_*) + 기존 QA 샷 갱신" % (i+1, len(batches))
    r = subprocess.run(['git'] + who + ['commit', '-q', '-m', m], capture_output=True, text=True)
    print('batch', i, r.returncode, r.stderr[-150:])
