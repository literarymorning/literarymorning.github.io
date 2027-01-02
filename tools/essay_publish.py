# 공간으로 읽는 소설: /home/claude/essay 의 meta.json, body/1.txt~6.txt, read-aloud.txt 를 합쳐
# essays/YYYY-MM-DD.json 을 만들고 essays.json 목록 맨 앞에 넣는다. 형식이 어긋나면 고칠 곳을 알려 주고 아무것도 쓰지 않는다.
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import covers, opening
R = os.environ.get('R', '/home/claude/site'); T = os.environ.get('T', '/home/claude/essay')
errs, warns = [], []
def need(ok, msg):
    if not ok: errs.append(msg)
def isdate(s): return isinstance(s, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', s) is not None
def https(u): return isinstance(u, str) and u.startswith('https://')

meta = json.load(open(f'{T}/meta.json', encoding='utf-8'))
for k in ('date', 'generatedAt', 'title', 'dek', 'work', 'edition', 'points', 'references'):
    need(meta.get(k), f'meta.json에 {k}가 없음')
need(isdate(meta.get('date')), 'date는 YYYY-MM-DD')
w = meta.get('work') or {}
for k in ('title', 'author', 'side', 'language', 'form'):
    need(w.get(k), f'work.{k}가 없음')
need(w.get('side') in ('국내', '해외'), 'work.side는 "국내" 또는 "해외"')
REGIONS = ['한국', '중국어권', '중남미', '일본', '유럽', '중동·아프리카', '동남아', '영미']
need(w.get('region') in REGIONS, 'work.region은 ' + ', '.join(REGIONS) + ' 가운데 하나')
need((w.get('region') == '한국') == (w.get('side') == '국내'), 'work.region이 한국이면 side는 국내, 아니면 해외')
ed = meta.get('edition') or {}
nar = meta.get('narrator')
need(nar in ('남성', '여성'), "meta.json에 narrator('남성' 또는 '여성')가 있어야 함 — 소설 화자의 성별로 낭독 목소리를 고른다(지침 9장)")
need(ed.get('name') and https(ed.get('url')), 'edition에 name과 https 주소(url)가 있어야 함')
pts = meta.get('points') or []
need(isinstance(pts, list) and 3 <= len(pts) <= 7 and all(isinstance(x, str) and x.strip() for x in pts), 'points는 문장 3~7개 목록')
refs = meta.get('references') or []
need(isinstance(refs, list) and all(isinstance(r, dict) and r.get('text') for r in refs), 'references 항목마다 text가 있어야 함')
need(any(r.get('kind') == '판본' and https(r.get('url')) for r in refs if isinstance(r, dict)), 'references에 kind "판본"이고 https 주소가 있는 항목이 하나 이상 있어야 함')
for r in refs:
    if isinstance(r, dict) and r.get('url') and not https(r['url']): errs.append(f'참고문헌 주소가 https가 아님: {r["url"]}')
sr = meta.get('series')
if sr:
    need(isinstance(sr, dict) and re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}', str(sr.get('id', ''))), 'series.id는 영문 소문자·숫자·하이픈(예: great-gatsby)')
    need(sr.get('of') == 2 and sr.get('part') in (1, 2), 'series.part는 1~2, series.of는 2')
    need(sr.get('title') and sr.get('range'), 'series에 title(예: 『위대한 개츠비』 읽기)과 range(이번 부가 다루는 범위, 예: 1~3장)가 있어야 함')
    need(w.get('form') == '장편소설', '연재(series)는 장편소설만')
else:
    need(w.get('form') != '장편소설', '장편소설은 series(2부 연재)로만 싣는다')
q = meta.get('quote')
if q:
    need(isinstance(q, dict) and q.get('text') and len(q['text']) <= 150 and https(q.get('url')), 'quote는 {text(150자 이내), author, work, url(https)}')

e2, w2 = covers.check(meta.get('cover'), R, f"essay-{meta.get('date')}")
errs += e2; warns += w2

# 본문 여섯 부분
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
if body and not 9000 <= nbody <= 26000: errs.append(f'본문 {nbody}자 — 공백 포함 12,000~18,000자 안팎으로 맞출 것')
elif body and not 12000 <= nbody <= 18000: warns.append(f'본문 {nbody}자 (권장 12,000~18,000자)')
nq = sum(len(b.get('q', '')) for s in body for b in s['blocks'])
lat = [m for s in body for b in s['blocks'] for m in re.findall(r"[A-Za-z][A-Za-z'’\-]*(?:[ ,.;:]+[A-Za-z][A-Za-z'’\-]*)+", b.get('p', '') + ' ' + b.get('h', ''))]
if lat: warns.append('본문 문단에 원어 구절 ' + str(len(lat)) + '곳 — 원제·원어 표기는 작품 정보 상자로 빼고 꼭 필요한 낱말만 남길 것: ' + ' / '.join(lat[:4]))
if body and nq > nbody * 0.12: warns.append(f'인용 {nq}자가 본문의 {round(nq * 100 / nbody)}% — 열에 하나를 넘지 않게')

e2, w2 = opening.body(body)          # 본문도 길잡이로 시작(tools/opening-guide.md 4-1장)
errs += e2; warns += w2

# 낭독용 원고: 한글, 숫자, 공백, 마침표·쉼표·물음표·느낌표만
ra = open(f'{T}/read-aloud.txt', encoding='utf-8').read().replace('\r\n', '\n').strip() if os.path.exists(f'{T}/read-aloud.txt') else ''
need(ra, 'read-aloud.txt가 없거나 비어 있음')
ra = re.sub(r'[ \t]+\n', '\n', ra); ra = re.sub(r'\n{3,}', '\n\n', ra)
bad = sorted({c for c in ra if not re.match(r'[가-힣ㄱ-ㅎㅏ-ㅣ0-9 \n.,?!]', c)})
if bad: errs.append('낭독용 원고에 음성 합성에 쓰지 않는 글자가 있음: ' + ' '.join(repr(c) for c in bad[:20]))
nra = len(ra)
if ra and not 4500 <= nra <= 10000: errs.append(f'낭독용 원고 {nra}자 — 공백 포함 5,500~8,000자로 맞출 것')
elif ra and not 5500 <= nra <= 8000: warns.append(f'낭독용 원고 {nra}자 (권장 5,500~8,000자)')
sents = [x.strip() for x in re.split(r'(?<=[.?!])\s+', ra) if x.strip()]
longs = [x for x in sents if len(x) > 90]
if [x for x in longs if len(x) > 150]: errs.append('낭독용 원고에 150자가 넘는 문장: ' + [x for x in longs if len(x) > 150][0][:40] + '…')
elif longs: warns.append(f'낭독용 원고에 90자가 넘는 문장 {len(longs)}개: ' + longs[0][:30] + '…')
need(ra.startswith('공간으로 읽는 소설.'), '낭독용 원고 첫 문장은 "공간으로 읽는 소설."로 시작')
e2, w2 = opening.check(meta.get('guide'), ra)          # 도입부의 길잡이(tools/opening-guide.md)
errs += e2; warns += w2
chunks = [len(re.findall(r'[가-힣0-9]', c)) for c in re.split(r'[,.?!\n]', ra) if c.strip()]
if chunks and sum(1 for c in chunks if c > 22) > len(chunks) * 0.2:
    warns.append(f'낭독용 원고의 호흡이 김 — 쉼표와 쉼표 사이가 22음절을 넘는 곳이 {sum(1 for c in chunks if c > 22)}곳. 쉼표로 10~15음절씩 호흡을 나눌 것(지침 9장)')
# 낭독 어체(지침 9장, 2026-12-08 개정): '~습니다'를 뼈대로 '~죠'·'~요'를 조금 섞는다
HY = re.compile(r'(?:해요|에요|예요|어요|아요|여요|워요|져요|죠|거든요|잖아요|네요|군요|래요|대요|게요|걸요|세요)[.!?]*$')
def _sents(t): return [x.strip() for x in re.split(r'(?<=[.?!])\s+', t) if x.strip()]
paras = [_sents(p) for p in ra.split('\n\n') if p.strip()]
allS = [x for p in paras for x in p]
isHY = [bool(HY.search(x)) for x in allS]
nHY = sum(isHY)
if allS and nHY > len(allS) * 0.2:
    warns.append(f'낭독 어체: 해요체 문장 {nHY}/{len(allS)} — 다섯에 하나 이하로, 나머지는 \'~습니다\'로(지침 9장)')
runs = [allS[i] for i in range(len(allS) - 1) if isHY[i] and isHY[i + 1]]
if runs: warns.append(f'낭독 어체: 해요체 문장이 연달아 나오는 곳 {len(runs)}곳 — 사이에 \'~습니다\' 문장을 둘 것: ' + runs[0][:30] + '…')
edge = [p[0] for p in paras if p and HY.search(p[0])] + [p[-1] for p in paras if len(p) > 1 and HY.search(p[-1])]
if edge: warns.append(f'낭독 어체: 단락의 첫 문장이나 끝 문장이 해요체인 곳 {len(edge)}곳 — \'~습니다\'로 맺을 것: ' + edge[0][:30] + '…')
heavy = [p for p in paras if sum(1 for x in p if HY.search(x)) > 2 or sum(1 for x in p if re.search(r'죠[.!?]*$', x)) > 1]
if heavy: warns.append(f'낭독 어체: 해요체가 세 번 넘거나 \'~죠\'가 두 번 넘게 나온 단락 {len(heavy)}곳 — 한 단락에 해요체 두 번, \'~죠\' 한 번까지: ' + heavy[0][0][:30] + '…')
gj = re.findall(r'[가-힣]*(?:거든요|잖아요)(?=[.!?])', ra)
if len(gj) > 1: warns.append(f'낭독 어체: \'~거든요\'·\'~잖아요\' {len(gj)}곳 — 원고 전체에서 한 번까지: ' + ' / '.join(gj[:3]))
minutes = max(1, round(len(re.findall(r'[가-힣0-9]', ra)) / 235))

if errs:
    print('고칠 것:'); [print(' -', e) for e in errs]
    if warns: print('참고:'); [print(' -', x) for x in warns]
    sys.exit(1)

d = meta['date']
ip = f'{R}/essays.json'
idx = json.load(open(ip, encoding='utf-8')) if os.path.exists(ip) else {'essays': [], 'requests': []}
E = [e for e in idx.get('essays', []) if e.get('date') != d]
old = [e for e in idx.get('essays', []) if e.get('date') == d]
no = old[0]['no'] if old else max([e.get('no', 0) for e in E] or [0]) + 1
if sr and sr.get('part', 1) > 1:
    have = {e.get('part') for e in E if e.get('series') == sr['id']}
    miss = [k for k in range(1, sr['part']) if k not in have]
    if miss: print('고칠 것:\n - 연재', sr['id'], '의 앞선 부', miss, '가 essays.json에 없음'); sys.exit(1)
refs = sorted(refs, key=lambda r: 0 if r.get('kind') == '판본' else 1)
doc = {'date': d, 'no': no, 'generatedAt': meta['generatedAt'], 'title': meta['title'], 'dek': meta['dek'],
       'work': w, 'edition': ed, 'narrator': nar}
if sr: doc['series'] = {k: sr[k] for k in ('id', 'title', 'part', 'of', 'range')}
if q: doc['quote'] = q
if meta.get('cover'): doc['cover'] = covers.clean(meta['cover'])
doc.update({'body': body, 'points': pts, 'readAloud': ra, 'references': refs, 'tags': (meta.get('tags') or [])[:5],
            'stats': {'bodyChars': nbody, 'readChars': nra, 'readMinutes': minutes}})
# 낭독용 원고가 그대로면 이미 만든 음성(mp3) 정보를 이어받는다. 바뀌었으면 비워 두어 GitHub Actions가 다시 만들게 한다
op = f'{R}/essays/{d}.json'
if os.path.exists(op):
    try:
        prev = json.load(open(op, encoding='utf-8'))
        if prev.get('audio') and prev.get('readAloud') == ra and prev.get('narrator') == nar: doc['audio'] = prev['audio']
    except Exception: pass
raw = json.dumps(doc, ensure_ascii=False)
if len(raw.encode()) > 400_000: print('글 파일이 400KB를 넘음'); sys.exit(1)
os.makedirs(f'{R}/essays', exist_ok=True)
open(f'{R}/essays/{d}.json', 'w', encoding='utf-8').write(raw)
ent = {'date': d, 'no': no, 'title': meta['title'], 'dek': meta['dek'], 'work': w['title'], 'author': w['author'],
       'side': w['side'], 'region': w['region'], 'language': w['language'], 'form': w['form'], 'tags': doc['tags']}
if sr: ent.update({'series': sr['id'], 'seriesTitle': sr['title'], 'part': sr['part'], 'of': sr['of'], 'range': sr['range']})
idx['essays'] = sorted([ent] + E, key=lambda e: e.get('date', ''), reverse=True)
idx['updatedAt'] = meta['generatedAt']
rq = meta.get('request')
if rq:
    hit = False
    for r in idx.get('requests', []):
        if r.get('work') == rq and r.get('status') == 'pending':
            r['status'] = 'done'; r['publishedIn'] = d; hit = True
    if not hit: warns.append(f'요청 "{rq}"를 requests에서 찾지 못함')
open(ip, 'w', encoding='utf-8').write(json.dumps(idx, ensure_ascii=False, indent=1) + '\n')
# 브리핑 '오늘의 단편' 후보 목록(established.json, 국내면 past-winners.json도)에서 같은 작품을 찾아 소개한 것으로 표시한다(서로 겹치지 않게)
marked = []
if True:
    import re as _re
    def _key(u):
        m = _re.search(r'list_no=(\d+)', str(u or ''))
        return ('munjang', m.group(1)) if m else str(u or '').rstrip('/')
    def _same(e):
        urls = [e.get('url')] + [l.get('url') for l in e.get('links', []) if isinstance(l, dict)]
        if any(u and _key(u) == _key(ed.get('url')) for u in urls): return True
        return str(e.get('title', '')).strip() == str(w['title']).strip() and str(e.get('author', '')).strip() == str(w['author']).strip()
    for name in (('established.json', 'past-winners.json') if w['side'] == '국내' else ('established.json',)):
        fp = f'{R}/{name}'
        if not os.path.exists(fp): continue
        data = json.load(open(fp, encoding='utf-8'))
        hit = False
        for e in data.get('entries', []):
            if name == 'established.json' and e.get('side') != w['side']: continue
            if _same(e):
                if not e.get('featured'): e['featured'] = d
                e['essay'] = d; hit = True; marked.append(f"{name}:{e.get('id')}")
        if hit:
            open(fp, 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, indent=1) + '\n')
            json.load(open(fp, encoding='utf-8'))
json.load(open(ip, encoding='utf-8')); json.load(open(f'{R}/essays/{d}.json', encoding='utf-8'))
print(f'ok 공간으로 읽는 소설 제{no}회 {d} | 본문 {nbody}자 · 인용 {nq}자 · 낭독용 {nra}자(약 {minutes}분) · 파일 {len(raw.encode())}B')
if marked: print('브리핑 목록에 소개함 표시:', ', '.join(marked), '— established.json·past-winners.json도 커밋할 것')
if warns: print('참고:'); [print(' -', x) for x in warns]
