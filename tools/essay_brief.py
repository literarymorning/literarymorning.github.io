# 공간으로 읽는 소설: 오늘 글을 쓸지, 무엇을 피해 고를지 판단하는 데 필요한 것만 보여 준다.
import json, os, subprocess
R = os.environ.get('R', '/home/claude/site')
today = subprocess.run(['date', '+%F'], env={**os.environ, 'TZ': 'Asia/Seoul'}, capture_output=True, text=True).stdout.strip()
print('오늘', today)
idx = json.load(open(f'{R}/index.json'))
if any(i.get('date') == today for i in idx.get('issues', [])):
    print('>>> 오늘은 브리핑 호가 실린 날이다. 공간 분석은 쓰지 않는다'); raise SystemExit
p = f'{R}/essays.json'
ess = json.load(open(p)) if os.path.exists(p) else {'essays': [], 'requests': []}
E = sorted(ess.get('essays', []), key=lambda e: e.get('date', ''), reverse=True)
if any(e.get('date') == today for e in E) and os.path.exists(f'{R}/essays/{today}.json'):
    print('>>> 오늘 글이 이미 있음'); raise SystemExit
print('다음 회 번호', max([e.get('no', 0) for e in E] or [0]) + 1)
print('== 최근 10회 (최신 먼저)')
for e in E[:10]:
    print(f" {e.get('date')} 제{e.get('no')}회 | {e.get('side')} · {e.get('language')} · {e.get('form')} | {e.get('work')} — {e.get('author')} | {e.get('title')}")
if E:
    print('직전 회:', E[0].get('side'), E[0].get('language'), '→ 이번에는', '해외' if E[0].get('side') == '국내' else '국내', '작품, 다른 언어권을 우선')
print('== 최근 10회 작가(다시 고르지 않음):', ', '.join(sorted({str(e.get('author')) for e in E[:10]})) or '없음')
print('== 지금까지 다룬 작품', len(E), '편:', ' / '.join(f"{e.get('work')}({e.get('author')})" for e in E) or '없음')
rq = [r for r in ess.get('requests', []) if r.get('status') == 'pending' and r.get('notBefore', '') <= today]
print('== 오늘 다룰 수 있는 독자 요청', len(rq), '건')
for r in sorted(rq, key=lambda r: r.get('requestedAt', ''))[:1]:
    print(' ', json.dumps(r, ensure_ascii=False))
