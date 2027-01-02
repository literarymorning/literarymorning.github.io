# 이 작가가 궁금하다(일요일 작가론): /home/claude/author 의 meta.json 과 body/1.txt~6.txt 를 합쳐
# authors/YYYY-MM-DD.json 을 만들고 authors.json 목록 맨 앞에 넣는다. 형식이 어긋나면 고칠 곳을 알려 주고 아무것도 쓰지 않는다.
import json, os, re, sys
R = os.environ.get('R', '/home/claude/site'); T = os.environ.get('T', '/home/claude/author')
errs, warns = [], []
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readaloud import check as check_read
def need(ok, msg):
    if not ok: errs.append(msg)
def isdate(s): return isinstance(s, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', s) is not None
def https(u): return isinstance(u, str) and u.startswith('https://')

meta = json.load(open(f'{T}/meta.json', encoding='utf-8'))
for k in ('date', 'generatedAt', 'title', 'dek', 'writer', 'editions', 'readingList', 'points', 'references', 'requestName'):
    need(meta.get(k), f'meta.json에 {k}가 없음')
need(isdate(meta.get('date')), 'date는 YYYY-MM-DD')
w = meta.get('writer') or {}
for k in ('name', 'origin', 'language'):
    need(w.get(k), f'writer.{k}가 없음')
need(str(w.get('origin', '')).startswith(('국내', '해외 · ')), 'writer.origin은 "국내" 또는 "해외 · 나라"')
eds = meta.get('editions') or []
need(isinstance(eds, list) and eds and all(isinstance(e, dict) and e.get('name') and https(e.get('url')) for e in eds), 'editions는 [{name, url(https)}] 한 개 이상 — 전문을 읽은 판본')
rl = meta.get('readingList') or []
need(isinstance(rl, list) and 3 <= len(rl) <= 6, 'readingList는 3~6권')
for r in rl:
    if not (isinstance(r, dict) and r.get('title') and r.get('why') and r.get('step')):
        errs.append('readingList 항목마다 step, title, why가 있어야 함'); break
    if r.get('url') and not https(r['url']): errs.append(f'readingList 주소가 https가 아님: {r["url"]}')
pts = meta.get('points') or []
need(isinstance(pts, list) and 3 <= len(pts) <= 7 and all(isinstance(x, str) and x.strip() for x in pts), 'points는 문장 3~7개 목록')
refs = meta.get('references') or []
need(isinstance(refs, list) and all(isinstance(r, dict) and r.get('text') for r in refs), 'references 항목마다 text가 있어야 함')
need(any(r.get('kind') == '판본' and https(r.get('url')) for r in refs if isinstance(r, dict)), 'references에 kind "판본"이고 https 주소가 있는 항목이 하나 이상 있어야 함')
for r in refs:
    if isinstance(r, dict) and r.get('url') and not https(r['url']): errs.append(f'참고문헌 주소가 https가 아님: {r["url"]}')
q = meta.get('quote')
if q:
    need(isinstance(q, dict) and q.get('text') and len(q['text']) <= 150 and https(q.get('url')), 'quote는 {text(150자 이내), author, work, url(https)}')

def parse(path):
    lines = open(path, encoding='utf-8').read().replace('\r\n', '\n').strip().split('\n')
    name = os.path.basename(path)
    if not lines or not lines[0].startswith('# '):
        errs.append(f'body/{name} 첫 줄은 "# 소제목"이어야 함'); return None
    sec = {'heading': lines[0][2:].strip(), 'blocks': []}
    buf, qb = [], []
    def flush():
        if buf: sec['blocks'].append({'p': ' '.join(buf)}); buf.clear()
    def flushq():
        if qb:
            cite = None
            if qb[-1].startswith(('—', '--', '―')): cite = qb.pop().lstrip('—-― ').strip()
            if qb: sec['blocks'].append(dict({'q': '\n'.join(qb)}, **({'cite': cite} if cite else {})))
            qb.clear()
    for ln in lines[1:]:
        s = ln.strip()
        if s.startswith('>'):
            flush(); qb.append(s[1:].strip()); continue
        flushq()
        if not s: flush(); continue
        if s.startswith('## '): flush(); sec['blocks'].append({'h': s[3:].strip()}); continue
        if s.startswith('#'): errs.append(f'body/{name}: 소제목은 첫 줄 "# "와 중간의 "## "만 쓴다: {s[:30]}'); continue
        buf.append(s)
    flush(); flushq()
    if not any('p' in b for b in sec['blocks']): errs.append(f'body/{name}에 문단이 없음')
    return sec
body = []
for i in range(1, 7):
    p = f'{T}/body/{i}.txt'
    if not os.path.exists(p): errs.append(f'body/{i}.txt가 없음'); continue
    s = parse(p)
    if s: body.append(s)
if os.path.exists(f'{T}/body/7.txt'): errs.append('본문은 여섯 부분(body/1.txt~6.txt)만 쓴다')
def btext(sec): return sec['heading'] + ''.join(b.get('p', '') + b.get('q', '') + b.get('h', '') for b in sec['blocks'])
nbody = sum(len(btext(s)) for s in body)
if body and not 8000 <= nbody <= 22000: errs.append(f'본문 {nbody}자 — 공백 포함 10,000~16,000자 안팎으로 맞출 것')
elif body and not 10000 <= nbody <= 16000: warns.append(f'본문 {nbody}자 (권장 10,000~16,000자)')
nq = sum(len(b.get('q', '')) for s in body for b in s['blocks'])
if body and nq > nbody * 0.08: warns.append(f'인용 {nq}자가 본문의 {round(nq * 100 / nbody)}% — 저작권이 살아 있는 작품은 작품마다 한 번, 15어절 미만')

import covers
e2, w2 = covers.check(meta.get('cover'), R, f"author-{meta.get('date')}")
errs += e2; warns += w2
rp = f'{T}/read-aloud.txt'
ra, e2, w2 = check_read(open(rp, encoding='utf-8').read() if os.path.exists(rp) else '', '이 작가가 궁금하다.')
errs += e2; warns += w2
import opening
e2, w2 = opening.check(meta.get('guide'), ra)          # 도입부의 길잡이(tools/opening-guide.md)
errs += e2; warns += w2
e2, w2 = opening.body(body)          # 본문도 길잡이로 시작(tools/opening-guide.md 4-1장)
errs += e2; warns += w2
nar = meta.get('narrator')
need(nar in ('남성', '여성'), "meta.json에 narrator('남성' 또는 '여성')가 있어야 함 — 작가의 성별로 낭독 목소리를 고른다(지침 4-1장)")

ap = f'{R}/authors.json'
lst = json.load(open(ap, encoding='utf-8')) if os.path.exists(ap) else {'about': '이 작가가 궁금하다 — 일요일 아침의 작가론 목록. 글 전체는 authors/YYYY-MM-DD.json.', 'essays': []}
items = [x for x in lst.get('essays', []) if x.get('date') != meta.get('date')]
# 회차는 호 안의 특집으로 실린 초기 '이 작가가 궁금하다'(index.json special)부터 이어서 센다
try: prior = sum(1 for x in json.load(open(f'{R}/index.json', encoding='utf-8')).get('issues', []) if '이 작가가 궁금하다' in str(x.get('special', '')))
except Exception: prior = 0
no = max([x.get('no', 0) for x in items] + [prior]) + 1
if errs:
    print('고칠 곳:'); [print(' -', e) for e in errs]; sys.exit(1)
out = {'date': meta['date'], 'no': no, 'generatedAt': meta['generatedAt'], 'title': meta['title'], 'dek': meta['dek'],
       'writer': w, 'editions': eds, 'narrator': nar}
for k in ('editionNote', 'quote'):
    if meta.get(k): out[k] = meta[k]
if meta.get('cover'): out['cover'] = covers.clean(meta['cover'])
out.update({'body': body, 'readingList': rl, 'points': pts, 'readAloud': ra, 'references': refs, 'tags': meta.get('tags', []),
            'stats': {'bodyChars': nbody, 'readChars': len(ra)}})
# 낭독용 원고가 그대로면 이미 만든 음성 정보를 이어받는다(바뀌었으면 GitHub Actions가 다시 만든다)
try:
    prev = json.load(open(f'{R}/authors/{meta["date"]}.json', encoding='utf-8'))
    if prev.get('audio') and prev.get('readAloud') == ra and prev.get('narrator') == nar: out['audio'] = prev['audio']
except (OSError, ValueError): pass
os.makedirs(f'{R}/authors', exist_ok=True)
json.dump(out, open(f'{R}/authors/{meta["date"]}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
entry = {'date': meta['date'], 'no': no, 'title': meta['title'], 'dek': meta['dek'], 'author': w['name'],
         'authorOriginal': w.get('nameOriginal', ''), 'origin': w['origin'], 'request': meta['requestName'], 'tags': meta.get('tags', [])}
lst['essays'] = [entry] + items
lst['updatedAt'] = meta['generatedAt']
json.dump(lst, open(ap, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for f in (ap, f'{R}/authors/{meta["date"]}.json'): json.load(open(f, encoding='utf-8'))
size = os.path.getsize(f'{R}/authors/{meta["date"]}.json')
for x in warns: print('주의:', x)
print(f'ok 이 작가가 궁금하다 제{no}회 {meta["date"]} {w["name"]} 본문 {nbody}자, 낭독용 {len(ra)}자, 파일 {size}B')
