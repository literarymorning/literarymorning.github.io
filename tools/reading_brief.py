# Night(소설)·Drive(영화·미술·음악 등) 글: 오늘 쓸 것, 차례, 피할 것을 보여 준다. 지침은 tools/reading-guide.md
# 둘 다 월~금, 그날 날짜로 쓴다(운영자 결정 2027-01-01. 그 전에는 Drive를 하루 앞서 썼다).
import datetime, glob, json, os, random, subprocess
R = os.environ.get('R', '/home/claude/site')
today = os.environ.get('TODAY') or subprocess.run(['date', '+%F'], env={**os.environ, 'TZ': 'Asia/Seoul'}, capture_output=True, text=True).stdout.strip()
D = datetime.date.fromisoformat(today)
WD = '월화수목금토일'
START = datetime.date(2027, 1, 4)          # 새 편성의 첫 월요일
SOURCES = ['내 서재', '문장웹진', '해외 단편', '구텐베르크', '신춘문예']
FIELDS = ['영화', '사건사고', '미술', '스포츠', '애니메이션', '건축', '음악', '만화']


def load(name, key, default=None):
    try:
        return json.load(open(f'{R}/{name}', encoding='utf-8')).get(key) or []
    except (OSError, ValueError):
        return default or []


def lst(ch):
    return sorted(load(f'{ch}s.json', 'readings'), key=lambda e: e['date'], reverse=True)


N, V = lst('night'), lst('drive')
print('오늘', today, WD[D.weekday()] + '요일')
targets = []
if D.weekday() < 5 and D >= START: targets = [('night', D), ('drive', D)]
if not targets:
    print('>>> 오늘은 쓸 글이 없다'); raise SystemExit
todo = []
for ch, d in targets:
    name = {'night': 'Night', 'drive': 'Drive'}[ch]
    done = any(e['date'] == str(d) for e in (N if ch == 'night' else V))
    pre = f'prepared/{ch}-{d}'
    print(f">>> {name}: {d} {WD[d.weekday()]}요일 회" + (' — 이미 있음, 건너뛴다' if done else f' — 미리 써 둔 원고가 있다: {pre}/ (작업 폴더로 복사해 그대로 발행한다. 새로 쓰지 않는다)' if os.path.isdir(f'{R}/{pre}') else ' — 쓴다'))
    if not done: todo.append(ch)

T = sorted([x for x in load('topics.json', 'topics') if x.get('status') == 'pending' and x.get('notBefore', '') <= today], key=lambda x: x.get('askedAt', ''))


def given(items, label):                   # 작가가 준 소재: 차례보다 먼저, 받은 순서대로
    for i, x in enumerate(items):
        print(('>>> 작가가 준 소재가 먼저다' + label + ': ' if not i else '    그다음: ') + f"[{x['id']}] {x.get('field') or x.get('form', '')} {x['title']} — {x.get('by', '')}")
        if not i: print('    ' + json.dumps({k: x[k] for k in ('titleOriginal', 'said', 'notes', 'leads', 'care', 'urls', 'reason') if x.get(k)}, ensure_ascii=False)); print('    쓰는 법은 tools/topics-guide.md. meta에 "topic": "' + x['id'] + '"')


if 'night' in todo:
    print('\n== Night')
    mon = D - datetime.timedelta(D.weekday())
    week = (mon - START).days // 7
    novel_week = week % 4 == 3
    cur = next((e for e in N if e.get('series') and e.get('part', 0) < e.get('of', 5)), None)
    if cur and cur['date'] >= str(mon):
        print(f">>> 장편 이어 쓰기: {cur.get('seriesTitle')} {cur['part'] + 1}/{cur.get('of', 5)} — {cur.get('work')}({cur.get('author')}), 꼭지 넷. 설계도 nights/plans/{cur['series']}.json 과 지난 회를 먼저 읽는다")
    elif novel_week and D.weekday() == 0:
        print('>>> 장편 주간 시작: 지침 4장. 장편 한 편을 골라 전체를 읽고 설계도를 만든 뒤 1/5을 쓴다(꼭지 넷)')
    else:
        if novel_week: print('(장편 주간인데 월요일에 시작하지 못했다. 이번 주는 단편으로 간다)')
        last = {s: next((e['date'] for e in N if e.get('source') == s and not e.get('series')), '') for s in SOURCES}
        order = sorted(SOURCES, key=lambda s: (last[s], SOURCES.index(s)))
        print('>>> 단편. 샘의 차례:', ' → '.join(f"{s}({last[s] or '아직'})" for s in order))
        print('    신춘문예는 말할 거리가 뚜렷한 작품이 있을 때만. 다음 장편 주간:', START + datetime.timedelta(7 * (week + (3 - week % 4) % 4 or 4)) if not novel_week else '4주 뒤')
    nt = [x for x in T if x['channel'] == 'night']
    long_ = lambda x: '장편' in str(x.get('form'))
    if novel_week and D.weekday() == 0: given([x for x in nt if long_(x)], '(장편 주간)')
    elif not novel_week: given([x for x in nt if not long_(x)], '')
    ok = lambda x: not x.get('featured') and x.get('status') not in ('dead', 'needs_link')
    es, pw = load('established.json', 'entries'), load('past-winners.json', 'entries')
    for side in ('국내', '해외'):
        p = [e for e in es if e['side'] == side and ok(e)]
        random.SystemRandom().shuffle(p)
        print(f"-- {'문장웹진' if side == '국내' else '해외 단편'} 남은 후보 {len(p)}편" + (' (12편 미만: 이 샘의 차례인 날 2~3편 채운다)' if len(p) < 12 else ''))
        for e in p[:6]: print('   ', e['id'], '|', e.get('title'), '|', e.get('author') or '작가 확인 필요', '|', e.get('source'))
    p = [e for e in pw if ok(e)]
    random.SystemRandom().shuffle(p)
    p.sort(key=lambda e: e['year'] != D.year)
    print(f'-- 신춘문예 남은 후보 {len(p)}편 · 비어 있는 해', load('past-winners.json', 'pendingYears'))
    for e in p[:6]: print('   ', e['id'], '|', e.get('title'), '|', e.get('author'))
    print('-- 최근 회:')
    for e in N[:10]: print(f"    {e['date']} [{e.get('source')}] {e.get('work')} — {e.get('author')} | {e.get('question')}")
    done = {f"{e.get('work')}({e.get('author')})" for e in N} | {f"{e.get('work')}({e.get('author')}) [공간]" for e in load('essays.json', 'essays')}
    print('-- 다룬 작품(다시 고르지 않음):', ' / '.join(sorted(done)) or '없음')
    print('-- 작가론에서 다룬 작가:', ', '.join(sorted({str(e.get('author')) for e in load('authors.json', 'essays')})) or '없음')
    print('-- 피할 작가(최근 20회):', ', '.join(dict.fromkeys(str(e.get('author')) for e in N[:20])) or '없음')

if 'drive' in todo:
    print('\n== Drive')
    given([x for x in T if x['channel'] == 'drive'], '')
    last = {f: next((e['date'] for e in V if e.get('field') == f), '') for f in FIELDS}
    order = sorted(FIELDS, key=lambda f: (last[f], FIELDS.index(f)))
    print('>>> 갈래의 차례:', ' → '.join(f"{f}({last[f] or '아직'})" for f in order))
    print('    앞 갈래에서 마땅한 대상을 못 찾으면 다음 갈래로')
    if order[0] == '사건사고': print('    사건사고의 날: 오랫동안 후속 보도가 이어진 사건을 고르고, 사회적 배경과 심리학으로 깊이 들어간다. 피해자를 구경거리로 만들지 않는다. 시대는 기록이 남은 가장 오래된 때부터, 결론이 나지 않은 일은 여러 관점을 나란히(지침 5장)')
    if order[0] == '사건사고' and not last['사건사고']: print('    첫 사건사고 회: 점토판·파피루스·항해 일지 같은 아주 오래된 기록에서 고른다(작가가 기대하고 있다)')
    print('-- 지금까지 다룬 대상:')
    for e in V[:40]: print(f"    {e['date']} [{e.get('field')}] {e.get('subject')} — {e.get('by')} | {e.get('question')}")
print('\n두 글의 물음과 소재가 서로 겹치지 않게 한다.')
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import covers
u = covers.used(R); st = [s for s in covers.load(R, 'covers-stock.json').get('stock', []) if not s.get('for') and (covers.norm(s['file']), s.get('at')) not in u]
if len(st) < 25: print(f'>>> 표지 여분 {len(st)}장 — cover-guide.md 「여분 채우기」대로 열 장을 더한다(covers-stock.json도 커밋)')
