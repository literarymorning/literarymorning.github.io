# Night·Drive 원고 하나로 사이트 글(nights/·drives/)과 라디오 회(라디오 저장소 episodes/)를 함께 만든다. 지침은 tools/reading-guide.md
# 쓰기: python3 tools/reading_publish.py night|drive     (환경 변수 R 사이트 저장소, RADIO 라디오 저장소, W 작업 폴더)
import datetime, json, os, re, shutil, subprocess, sys
CH = sys.argv[1]
assert CH in ('night', 'drive')
R = os.environ.get('R', '/home/claude/site'); RADIO = os.environ.get('RADIO', '/home/claude/radio')
W = os.environ.get('W', f'/home/claude/reading/{CH}')
MOODS = 'calm warm tender lonely wistful dreamy bright playful driving grand intense'.split()
CORNER = {'내 서재': 'My Bookshelf', '문장웹진': 'Web Magazine', '해외 단편': 'Stories Abroad', '구텐베르크': 'Gutenberg', '신춘문예': 'New Voices'}
FIELD = {'애니메이션': 'Animation', '영화': 'Film', '미술': 'Art', '만화': 'Comics', '음악': 'Music', '스포츠': 'Sports', '사건사고': 'Case File', '건축': 'Architecture'}
errs, warns = [], []
err, warn = errs.append, warns.append


def read(name):
    try:
        return open(f'{W}/{name}', encoding='utf-8').read().replace('\r\n', '\n').strip()
    except OSError:
        err(f'{name}이 없음'); return ''


def paras(t): return [re.sub(r'\s*\n\s*', ' ', p).strip() for p in re.split(r'\n\s*\n', t) if p.strip()]


def say(ps): return re.sub('[「」『』]', '', '\n\n'.join(ps))      # 라디오의 목소리가 읽는 글(tools/voice.py의 text_of와 같다)


meta = json.load(open(f'{W}/meta.json', encoding='utf-8'))
date = meta.get('date', '')
try:
    day = datetime.date.fromisoformat(date)
except ValueError:
    sys.exit('고칠 것: meta.date가 YYYY-MM-DD가 아님')
wd = '월화수목금토일'[day.weekday()]
if day.weekday() > 4: err(f'{date}은 {wd}요일 — 평일 날짜여야 함')
need = ['title', 'radioTitle', 'dek', 'question', 'moods', 'seeds', 'references', 'tags'] + (['source', 'work', 'edition'] if CH == 'night' else ['field', 'subject'])
for k in need:
    if not meta.get(k): err(f'meta.{k}이 없음')
series = meta.get('series') if CH == 'night' else None
n = 4 if series else 5
talks = []
for i in range(1, n + 1):
    t = read(f'{i}.txt')
    head, _, body = t.partition('\n')
    m = re.match(r'#\s*(.+?)\s*\|\s*([\x20-\x7e\u2019\u00c0-\u024f]+)$', head)
    if not m: err(f'{i}.txt 첫 줄은 "# 우리말 소제목 | English stop"'); m = re.match(r'(.*)()', head)
    talks.append({'heading': m.group(1), 'stop': m.group(2), 'paras': paras(body)})
if os.path.exists(f'{W}/{n + 1}.txt'): err(f'{n + 1}.txt가 있음 — 이 회는 꼭지 {n}개')
hi, bye = paras(read('hi.txt')), paras(read('bye.txt'))

# 길이: 목소리는 한 덩이에 한 번(인사말은 첫 꼭지와, 닫는 말은 끝 꼭지와 함께)
radio = [t['paras'] + (bye if i == n - 1 else []) for i, t in enumerate(talks)]
for i, ps in enumerate(radio):
    c = len(say((hi if i == 0 else []) + ps)); tag = f'{i + 1}번 덩이' + ('(hi와 함께)' if i == 0 else '(bye와 함께)' if i == n - 1 else '')
    if not 1750 <= c <= 2500: err(f'{tag} {c}자 — 1,900~2,300자로')
    elif not 1850 <= c <= 2350: warn(f'{tag} {c}자 (권장 1,900~2,300자)')
    if not 5 <= len(talks[i]['paras']) <= 11: warn(f"{i + 1}.txt 문단 {len(talks[i]['paras'])}개 (권장 6~9개)")
c = len(say(hi)); (150 <= c <= 400) or err(f'hi.txt {c}자 — 200~350자로')
c = len(say(bye)); (60 <= c <= 320) or err(f'bye.txt {c}자 — 100~250자로')
md = f'{day.month}월 {day.day}일'
if hi and f'{md} {wd}요일' not in hi[0]: err(f'hi.txt 첫 문단에 "{md} {wd}요일"이 없음(방송하는 날)')
if hi and not hi[0].startswith('라디오디오'): err('hi.txt는 "라디오디오…"로 시작')
if CH == 'night' and bye and not bye[0].startswith('라디오디오, 오늘 이야기는 여기까지입니다.'): err('bye.txt는 "라디오디오, 오늘 이야기는 여기까지입니다."로 시작')

for name, ps in [('hi.txt', hi), ('bye.txt', bye)] + [(f'{i + 1}.txt', t['paras']) for i, t in enumerate(talks)]:
    x = '\n'.join(ps)
    for pat, why in [(r'["\']', '곧은 따옴표'), (r'https?:|www\.', '주소'), (r'[*_#`\[\]|<>]', '마크다운 기호'), (r'[\u4e00-\u9fff\u3040-\u30ff]', '한자·가나')]:
        m = re.search(pat, x)
        if m: err(f'{name}에 {why}: …{x[max(0, m.start() - 15):m.end() + 10]}…')
    m = re.search(r'[A-Za-z]{2,}', x)
    if m: warn(f'{name}에 로마자: …{x[max(0, m.start() - 15):m.end() + 10]}… (우리말로 읽히게)')
    long = [s for s in re.split(r'(?<=[.?!])\s+', x) if len(s) > 110]
    if long: warn(f'{name}에 110자가 넘는 문장 {len(long)}개: {long[0][:40]}…')
    if re.search(r'이번 꼭지|이 글에서는|다음 곡|노래 한 곡', x): warn(f'{name}에 진행용 말이 있음')
for k in ('title', 'dek', 'question', 'radioTitle'):
    if re.search(r'["\']', str(meta.get(k, '')).replace("'", '' if k == 'radioTitle' else "'")): err(f'meta.{k}에 곧은 따옴표')
if not re.match(r"^[\x20-\x7e\u2019\u00c0-\u024f]+$", meta.get('radioTitle') or ''): err('meta.radioTitle은 영어로')
bad = [m for m in meta.get('moods') or [] if m not in MOODS]
if bad or not 1 <= len(meta.get('moods') or []) <= 3: err(f'meta.moods는 {", ".join(MOODS)} 가운데 1~3개')
if CH == 'night' and 'intense' in (meta.get('moods') or []): err('Night의 moods에 intense는 쓰지 않음')
if len(meta.get('seeds') or []) != 3: err('meta.seeds는 셋')
refs = meta.get('references') or []
if len(refs) < 3: err('meta.references는 셋 이상')
for r in refs:
    if not r.get('text') or not r.get('kind'): err(f'references 항목에 kind·text가 없음: {r}')
    if r.get('url') and not r['url'].startswith('https://') and not r['url'].startswith('http://'): err(f"references 주소가 이상함: {r['url']}")
if CH == 'night':
    if meta.get('source') not in CORNER: err(f'meta.source는 {", ".join(CORNER)} 가운데 하나')
    w = meta.get('work') or {}
    for k in ('title', 'author', 'form', 'language', 'side'):
        if not w.get(k): err(f'meta.work.{k}이 없음')
    if not (meta.get('edition') or {}).get('name'): err('meta.edition.name(읽은 판본)이 없음')
    if series and not (series.get('id') and series.get('title') and 1 <= series.get('part', 0) <= 5): err('meta.series는 id·title·part(1~5)·of(5)')
else:
    if meta.get('field') not in FIELD: err(f'meta.field는 {", ".join(FIELD)} 가운데 하나')
    for k in ('title', 'by'):
        if not (meta.get('subject') or {}).get(k): err(f'meta.subject.{k}이 없음')

# 표지 그림: covers.json에 적어 두면 GitHub Actions(covers.yml)가 커먼즈에서 받아 온다
cid, cp, cover = f'{CH}-{date}', f'{R}/covers.json', meta.get('cover')
C = json.load(open(cp, encoding='utf-8'))
old = next((c for c in C['covers'] if c['id'] == cid), None)
if cover:
    for k in ('file', 'title', 'year'):
        if not str(cover.get(k) or '').strip(): err(f'meta.cover.{k}이 없음')
    if str(cover.get('file', '')).startswith('File:'): cover['file'] = cover['file'][5:]
    if not re.search(r'\.(jpe?g|png|tiff?|webp|gif|webm|ogv)$', str(cover.get('file', '')), re.I): err('meta.cover.file은 커먼즈의 그림·동영상 파일 이름(확장자까지)')
    if re.search(r'\.(webm|ogv)$', str(cover.get('file', '')), re.I) and cover.get('at') is None: err('meta.cover.at(동영상에서 뽑을 초)이 없음')
    if cover.get('focus') and not re.match(r'^\d+% \d+%$', cover['focus']): err('meta.cover.focus는 "50% 30%" 꼴')
elif CH == 'drive' and not old: warn('meta.cover가 없음 — 대상과 이어지는 저작권이 끝난 그림을 찾지 못했을 때만. 돌려 쓰는 그림이 걸린다')

q = meta.get('quote')
if q:
    if CH != 'night' or not isinstance(q, dict) or not str(q.get('text') or '').strip(): err('meta.quote는 Night에만, {"text", "where"}')
    elif len(q['text'].split()) >= 15: err(f"meta.quote {len(q['text'].split())}어절 — 15어절 미만으로")
    elif re.search(r'["\']', q['text']): err('meta.quote에 곧은 따옴표')
elif CH == 'night': warn('meta.quote(오늘의 문장)가 없음')

lp = f'{R}/{CH}s.json'
L = json.load(open(lp, encoding='utf-8')) if os.path.exists(lp) else {'readings': []}
prev = [e for e in L['readings'] if e['date'] != date]
if CH == 'night' and not errs:
    same = [e['date'] for e in prev if e.get('work') == w['title'] and e.get('author') == w['author'] and not (series and e.get('series') == series['id'])]
    if same: err(f"이미 다룬 작품: {w['title']} ({same[0]})")
    if series:
        parts = [e['part'] for e in prev if e.get('series') == series['id']]
        if series['part'] != (max(parts) + 1 if parts else 1): err(f"연재 차례가 맞지 않음: 지금까지 {parts}, 이번 {series['part']}")
        if not os.path.exists(f"{R}/nights/plans/{series['id']}.json"): err(f"설계도 nights/plans/{series['id']}.json이 없음")
if not os.path.isdir(f'{RADIO}/episodes/{CH}'): err(f'라디오 저장소가 {RADIO}에 없음')
for x in warns: print('참고:', x)
if errs:
    for x in errs: print('고칠 것:', x)
    sys.exit(1)

now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='seconds')
no = next((e['no'] for e in L['readings'] if e['date'] == date), max([e.get('no', 0) for e in prev] or [0]) + 1)
# 라디오 회: Night의 마지막 꼭지는 늘 close
keys = (['open', 'a', 'b', 'close'] if series else ['open', 'a', 'b', 'c', 'close']) if CH == 'night' else ['s1', 's2', 's3', 's4', 's5']
corner = ('Novel of the Week' if series else CORNER[meta['source']]) if CH == 'night' else FIELD[meta['field']]
rt = [{'key': 'hi', 'stop': 'Good evening' if CH == 'night' else 'Good morning', 'paras': hi}] + [{'key': k, 'stop': t['stop'], 'paras': ps} for k, t, ps in zip(keys, talks, radio)]
src = [{'label': 'The Literary Morning — 글로 읽기', 'url': f'https://literarymorning.github.io/#{CH}-{date}'}] + [{'label': f"{r['kind']} — {r['text']}", 'url': r['url']} for r in refs if r.get('url')]
ep = {'date': date, 'channel': CH, 'corner': corner, 'title': meta['radioTitle'], 'moods': meta['moods'], 'talks': rt, 'sources': src}
# 사이트 글
art = {k: meta[k] for k in ('title', 'dek', 'question', 'source', 'work', 'edition', 'readUrl', 'quote', 'series', 'field', 'subject', 'seeds', 'references', 'tags') if meta.get(k)}
if art.get('quote'): art['quote'] = {'text': q['text'].strip(), 'author': w['author'], 'work': w['title'], **({'url': meta['readUrl']} if meta.get('readUrl') else {}), 'where': q.get('where', '')}
art = {'date': date, 'no': no, 'channel': CH, 'generatedAt': now, **art, 'body': [{'heading': t['heading'], 'blocks': [{'p': p} for p in t['paras']]} for t in talks],
       'radio': {'title': meta['radioTitle'], 'corner': corner, 'chars': {t['key']: len(say(t['paras']).encode('utf-16-le')) // 2 for t in rt}}}
ent = {'date': date, 'no': no, 'title': meta['title'], 'dek': meta['dek'], 'question': meta['question'], 'tags': meta['tags']}
if CH == 'night':
    ent.update(source=meta['source'], work=w['title'], author=w['author'], form=w['form'], side=w['side'], language=w['language'])
    if series: ent.update(series=series['id'], seriesTitle=series['title'], part=series['part'], of=series.get('of', 5))
else:
    ent.update(field=meta['field'], subject=meta['subject']['title'], by=meta['subject']['by'])


def put(path, obj, indent=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(json.dumps(obj, ensure_ascii=False, indent=indent) + '\n')


put(f'{R}/{CH}s/{date}.json', art)
L.setdefault('about', 'Night: 평일 밤의 소설 읽기' if CH == 'night' else 'Drive: 평일 아침의 영화·미술·음악·스포츠·사건 읽기')
L['updatedAt'] = now
L['readings'] = sorted(prev + [ent], key=lambda e: e['date'], reverse=True)
put(lp, L, 1)
put(f'{RADIO}/episodes/{CH}/{date}.json', ep, 1)
ip = f'{RADIO}/episodes/{CH}/index.json'
idx = [e for e in json.load(open(ip, encoding='utf-8')) if e['date'] != date] + [{'date': date, 'corner': corner, 'title': meta['radioTitle']}]
put(ip, sorted(idx, key=lambda e: e['date'], reverse=True), 1)
if cover and not (old and old.get('file') == cover['file'] and old.get('at') == cover.get('at')):
    new = {'id': cid, **{k: cover[k] for k in ('file', 'at', 'title', 'by', 'year', 'focus') if cover.get(k) not in (None, '')}}
    C['covers'] = [new] + [c for c in C['covers'] if c['id'] != cid]
    for f in (f'{R}/covers/{cid}.jpg', f'{R}/covers/{cid}-s.jpg'):      # 그림을 바꾸면 새로 받게
        if os.path.exists(f): os.remove(f)
    put(cp, C, 1)
pool = meta.get('pool') or {}
if pool.get('file') in ('established.json', 'past-winners.json') and pool.get('id'):
    p = f"{R}/{pool['file']}"; raw = open(p, encoding='utf-8').read(); d = json.loads(raw)
    hit = [e for e in d['entries'] if e.get('id') == pool['id']]
    if hit:
        hit[0].update(featured=date, checked=date)
        open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
    else: print('참고: 후보 목록에 없는 id', pool)
if os.path.isdir(f'{R}/prepared/{CH}-{date}'): shutil.rmtree(f'{R}/prepared/{CH}-{date}')
for f in (lp, f'{R}/{CH}s/{date}.json', f'{RADIO}/episodes/{CH}/{date}.json', ip): json.load(open(f, encoding='utf-8'))
print(f"ok {CH} 제{no}회 {date} | 라디오 {corner} 「{meta['radioTitle']}」 | 덩이 {[len(say((hi if i == 0 else []) + p)) for i, p in enumerate(radio)]}자")
