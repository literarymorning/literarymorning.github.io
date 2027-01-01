# /home/claude/today/meta.json 과 sections/*.json 을 합쳐 이달 호 파일과 index.json에 넣고, 여섯 데이터 파일 문법을 확인한다.
import json, os, glob, subprocess, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import covers
R = os.environ.get('R', '/home/claude/site'); T = os.environ.get('T', '/home/claude/today')
meta = json.load(open(f'{T}/meta.json'))
order = ['writer', 'feature', 'calls', 'results', 'past', 'established', 'craft', 'grants', 'books', 'columns', 'issues', 'world']
secs = [json.load(open(f)) for f in glob.glob(f'{T}/sections/*.json')]
secs = [s for s in secs if s.get('items')]
bad = [s['id'] for s in secs if s['id'] not in order]
assert not bad, f'모르는 꼭지 id: {bad}'
secs.sort(key=lambda s: order.index(s['id']))
wd = datetime.date.fromisoformat(meta['date']).weekday()
day = {1: {'feature', 'calls', 'results', 'grants', 'issues'}, 4: {'feature', 'results', 'craft', 'books', 'columns', 'world', 'calls', 'grants', 'issues'}}.get(wd)
if day and meta['date'] >= '2027-01-05':
    off = [s['id'] for s in secs if s['id'] not in day]
    assert not off, f'오늘({"월화수목금토일"[wd]}요일) 몫이 아닌 꼭지: {off} — guide-news.md 0절. 그 sections 파일을 지우고 다시 실행'
# books 형식 검사: 사이트는 synopsis와 reviews[].source·gist만 표시한다.
errs, warns = [], []
for s in secs:
    for n, it in enumerate(s['items'], 1):
        for b in (it.get('books') or []):
            w = f"{s['id']} {n}번째 기사 books 「{b.get('title', '?')}」"
            if not b.get('title'): errs.append(f'{w}: title 없음')
            if 'summary' in b and 'synopsis' not in b: errs.append(f'{w}: summary가 아니라 synopsis로 쓴다')
            for r in (b.get('reviews') or []):
                if not r.get('gist'): errs.append(f'{w}: reviews 항목에 gist(평 요지 1~2문장) 없음')
                if not r.get('source'): errs.append(f'{w}: reviews 항목에 source("매체 · 평자") 없음' + (' — name이 아니라 source' if 'name' in r else ''))
            if not b.get('synopsis') and not b.get('reviews'): warns.append(f'{w}: synopsis와 reviews가 모두 비어 있음')
# 표지 그림(today/cover.json). 글에 남겨 두면 GitHub Actions가 받아 온다
cover = json.load(open(f'{T}/cover.json')) if os.path.exists(f'{T}/cover.json') else None
e2, w2 = covers.check(cover, R, f"issue-{meta['date']}")
assert not e2, '표지 그림(today/cover.json):\n' + '\n'.join(e2)
warns += w2
for x in warns: print('경고:', x)
assert not errs, 'books 형식 오류:\n' + '\n'.join(errs)
ids = [s['id'] for s in secs]
assert len(ids) == len(set(ids)), f'꼭지 id 중복: {ids}'
iss = {k: meta[k] for k in ('date', 'issue', 'generatedAt', 'quote', 'headline', 'lede') if k in meta}
if cover: iss['cover'] = covers.clean(cover)
iss['sections'] = secs
iss['calendar'] = sorted(meta.get('calendar', []), key=lambda c: c['date'])[:20]
d = iss['date']; size = len(json.dumps(iss, ensure_ascii=False).encode())
assert size < 200_000, f'호 크기 {size}B가 200KB를 넘음'
mp = f'{R}/issues/{d[:7]}.json'
mf = json.load(open(mp)) if os.path.exists(mp) else {'month': d[:7], 'issues': {}}
mf['issues'][d] = iss
open(mp, 'w').write(json.dumps(mf, ensure_ascii=False))
ip = f'{R}/index.json'; idx = json.load(open(ip))
ent = {'date': d, 'issue': iss['issue'], 'headline': iss['headline']}
sp = []
if 'writer' in ids:
    sp.append(secs[0].get('label') or '특집 · 이 작가가 궁금하다 ' + secs[0]['items'][0]['name'])
if 'feature' in ids:
    sp.append([s for s in secs if s['id'] == 'feature'][0].get('label', '특집'))
if sp:
    ent['special'] = ' / '.join(sp)
idx['issues'] = [ent] + [x for x in idx['issues'] if x['date'] != d]
idx['updatedAt'] = iss['generatedAt']
open(ip, 'w').write(json.dumps(idx, ensure_ascii=False, indent=1) + '\n')
for f in ['index.json', mp[len(R)+1:], 'past-winners.json', 'established.json', 'requests.json', 'craft-log.json']:
    if os.path.exists(f'{R}/{f}'): json.load(open(f'{R}/{f}'))
print(f"ok 제{iss['issue']}호 {d} 꼭지 {ids} 크기 {size}B, 여섯 파일 문법 확인")
