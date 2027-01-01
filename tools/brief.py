# 오늘 호 판단에 필요한 것만 요약해 보여 준다: 오늘 호 유무, 다음 호 번호, 오늘 쓸 꼭지, 그 꼭지들의 최근 기사·링크, 직전 호 달력, 오늘의 문장 후보, 특집 요청, 쓰는 사람 최근 출처.
import datetime
import json, os, subprocess
R = os.environ.get('R', '/home/claude/site')
today = os.environ.get('TODAY') or subprocess.run(['date', '+%F'], env={**os.environ, 'TZ': 'Asia/Seoul'}, capture_output=True, text=True).stdout.strip()
idx = json.load(open(f'{R}/index.json'))
issues = {}
for m in sorted({i['date'][:7] for i in idx['issues'][:8]} | {today[:7]}):
    p = f'{R}/issues/{m}.json'
    if os.path.exists(p):
        issues.update(json.load(open(p))['issues'])
print('오늘', today, '| 이번 달 파일', '있음' if os.path.exists(f'{R}/issues/{today[:7]}.json') else '없음(새로 만든다)')
if any(i['date'] == today for i in idx['issues']) and today in issues:
    print('>>> 오늘 호가 이미 있음'); raise SystemExit
recent = [i for i in idx['issues'] if i['date'] != today]
print('직전 호 issue', recent[0]['issue'] if recent else 0, '→ 오늘 issue', (recent[0]['issue'] if recent else 0) + 1)
def urls(it):
    return ' '.join(x['url'] for x in it.get('sources', []) + it.get('links', []) if isinstance(x, dict) and x.get('url'))
# 요일마다 꼭지를 나눠 싣는다(운영자 결정 2027-01-01). 당선·결과와 급한 공모·지원금은 어느 날이든 된다.
DAY = {1: ['feature', 'calls', 'results', 'grants', 'issues'], 4: ['feature', 'results', 'craft', 'books', 'columns', 'world']}
NAME = {'feature': '특집', 'calls': '공모·마감', 'results': '당선·결과', 'grants': '지원금·레지던시', 'issues': '이슈', 'craft': '쓰는 사람', 'books': '신간·서점가', 'columns': '칼럼·서평', 'world': '해외 문학'}
wd = datetime.date.fromisoformat(today).weekday()
mine = DAY.get(wd) or DAY[1 if wd in (0, 1, 2, 6) else 4]
print('>>> 오늘(' + '월화수목금토일'[wd] + '요일) 쓸 꼭지:', ', '.join(f'{NAME[s]}({s})' for s in mine) + (' + 급한 것만 공모·마감(calls), 지원금·레지던시(grants)' if 'books' in mine else ''))
look = mine + [s for s in ('calls', 'grants') if s not in mine]
seen = {}
print('== 오늘 꼭지들에 최근 실린 기사(꼭지마다 최근 세 번, 최대 여덟 호 전까지)')
for i in recent[:8]:
    iss = issues.get(i['date'])
    if not iss: continue
    for s in iss['sections']:
        if s['id'] not in look or s['id'] in ('craft', 'feature') or seen.get(s['id'], 0) >= 3: continue
        seen[s['id']] = seen.get(s['id'], 0) + 1
        for it in s['items']:
            bk = [b.get('title', '') for b in it.get('books', [])] + [c.get('title', '') for c in it.get('candidates', [])]
            print(f" {i['date'][5:]} [{s['id']}{' · ' + it['region'] if it.get('region') else ''}] {it.get('title')} | {urls(it)}" + (f" | 책: {'/'.join(bk)}" if bk else ''))
prev = issues.get(recent[0]['date']) if recent else None
cal = [c for c in (prev or {}).get('calendar', []) if c.get('date', '') >= today]
print('== 직전 호 calendar 중 오늘 이후', len(cal), '개')
for c in cal: print(' ', json.dumps(c, ensure_ascii=False))
# 오늘의 문장: 직전 호 뒤에 나간 Night의 소설에서(guide-stories.md)
since = recent[0]['date'] if recent else ''
print('== 오늘의 문장 후보(직전 호 뒤의 Night)')
np = f'{R}/nights.json'; none = True
for e in (json.load(open(np))['readings'] if os.path.exists(np) else []):
    if not since <= e['date'] < today: continue
    a = json.load(open(f"{R}/nights/{e['date']}.json")); q = a.get('quote')
    if q: none = False; print(' ', json.dumps({'text': q['text'], 'author': a['work']['author'], 'work': a['work']['title'], 'url': f"https://literarymorning.github.io/#night-{e['date']}"}, ensure_ascii=False))
if none: print('  없음(meta의 quote를 뺀다)')
rq = f'{R}/requests.json'
if os.path.exists(rq):
    w = json.load(open(rq)).get('writers', [])
    ok = [x for x in w if x.get('status') == 'pending' and x.get('notBefore', '') <= today]
    print('== 이 작가가 궁금하다 대기 요청(일요일 작가론에서 처리, 호에는 싣지 않음)', len(ok), '건')
    for x in sorted(ok, key=lambda x: x.get('requestedAt', ''))[:1]:
        print(' ', json.dumps(x, ensure_ascii=False))
    fz = json.load(open(rq)).get('features', [])
    fok = [x for x in fz if x.get('status') == 'pending' and x.get('notBefore', '') <= today]
    print('== 오늘 실을 특집 요청', len(fok), '건 (처리법: tools/feature-guide.md)')
    for x in sorted(fok, key=lambda x: x.get('requestedAt', ''))[:1]:
        y = {k: v for k, v in x.items() if k != 'prepared'}
        if x.get('prepared'):
            y['prepared'] = f"미리 써 둔 원고 {len(x['prepared'].get('items', []))}꼭지 있음 — jtool get requests.json features topic \"{x['topic']}\" 로 본다"
        print(' ', json.dumps(y, ensure_ascii=False))
cl = f'{R}/craft-log.json'
if os.path.exists(cl):
    c = json.load(open(cl))
    for side in ('국내', '해외'):
        f = [x for x in c.get('featured', []) if x.get('side') == side][-2:]
        print(f'== 쓰는 사람 {side}: 최근 outlet', [x['outlet'] for x in f])
