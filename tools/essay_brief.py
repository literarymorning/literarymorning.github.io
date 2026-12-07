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
    print(f" {e.get('date')} 제{e.get('no')}회 | {e.get('side')} · {e.get('region')} · {e.get('language')} · {e.get('form')} | {e.get('work')} — {e.get('author')} | {e.get('title')}")
ORDER = ['중국어권', '중남미', '일본', '유럽', '중동·아프리카', '동남아', '영미']
side = '해외' if E and E[0].get('side') == '국내' else ('국내' if E else '국내')
if side == '국내':
    print('>>> 이번 차례: 한국 작품')
else:
    last = next((e.get('region') for e in E if e.get('side') == '해외' and e.get('region') in ORDER), None)
    nxt = ORDER[(ORDER.index(last) + 1) % len(ORDER)] if last else ORDER[0]
    print('>>> 이번 차례: 해외 ·', nxt, '(원문을 확인할 작품이 없으면 그다음 권역:', ' → '.join(ORDER[(ORDER.index(nxt) + 1) % len(ORDER):] + ORDER[:(ORDER.index(nxt) + 1) % len(ORDER)][:-1]) + ')')
print('== 최근 10회 작가(다시 고르지 않음):', ', '.join(sorted({str(e.get('author')) for e in E[:10]})) or '없음')
print('== 지금까지 다룬 작품', len(E), '편:', ' / '.join(f"{e.get('work')}({e.get('author')})" for e in E) or '없음')
def _load(name, key):
    try: return json.load(open(f'{R}/{name}', encoding='utf-8')).get(key, [])
    except Exception: return []
est = [e for e in _load('established.json', 'entries') if e.get('side') == '국내']
pw = _load('past-winners.json', 'entries')
used = [f"{e.get('title')}({e.get('author')})" for e in est + pw if e.get('featured')]
print('== 브리핑 \'오늘의 단편\'에서 이미 소개한 국내 작품', len(used), '편 — 고르지 않는다:', ' / '.join(used) or '없음')
print('   (브리핑 후보 목록에 있으나 아직 소개되지 않은 작품은 골라도 된다. 발행 도구가 그 작품을 브리핑 쪽에도 소개한 것으로 표시한다)')
rq = [r for r in ess.get('requests', []) if r.get('status') == 'pending' and r.get('notBefore', '') <= today]
print('== 오늘 다룰 수 있는 독자 요청', len(rq), '건')
for r in sorted(rq, key=lambda r: r.get('requestedAt', ''))[:1]:
    print(' ', json.dumps(r, ensure_ascii=False))
