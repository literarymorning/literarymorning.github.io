# 공간으로 읽는 소설(토요일 발행): 오늘 쓸지, 무엇을 쓸 차례인지(단편/장편 연재 몇 부, 어느 권역), 무엇을 피할지 보여 준다.
import datetime, json, os, subprocess
R = os.environ.get('R', '/home/claude/site')
today = os.environ.get('TODAY') or subprocess.run(['date', '+%F'], env={**os.environ, 'TZ': 'Asia/Seoul'}, capture_output=True, text=True).stdout.strip()
d = datetime.date.fromisoformat(today)
WD = '월화수목금토일'[d.weekday()]
print('오늘', today, WD + '요일')
idx = json.load(open(f'{R}/index.json'))
if any(i.get('date') == today for i in idx.get('issues', [])):
    print('>>> 오늘은 브리핑 호가 실린 날이다. 공간 분석은 쓰지 않는다'); raise SystemExit
if d.weekday() != 5:
    print('>>> 오늘은 공간 분석 발행일(토요일)이 아니다. 쓰지 않는다'); raise SystemExit
p = f'{R}/essays.json'
ess = json.load(open(p)) if os.path.exists(p) else {'essays': [], 'requests': []}
E = sorted(ess.get('essays', []), key=lambda e: e.get('date', ''), reverse=True)
if any(e.get('date') == today for e in E) and os.path.exists(f'{R}/essays/{today}.json'):
    print('>>> 오늘 글이 이미 있음'); raise SystemExit
print('다음 회 번호', max([e.get('no', 0) for e in E] or [0]) + 1)

# 권역 순환: 한 편(장편 연재는 두 부가 한 편)마다 다음 권역으로
ORDER = ['한국', '중국어권', '중남미', '일본', '유럽', '중동·아프리카', '동남아', '영미']
def nxt(region):
    return ORDER[(ORDER.index(region) + 1) % len(ORDER)] if region in ORDER else ORDER[0]
def rest(region):
    i = ORDER.index(region)
    return ' → '.join(ORDER[i + 1:] + ORDER[:i])

# 장편 연재(2026-12-22 개정): 장편은 두 부로 나누어 두 주에 걸쳐 싣고, 단편 두 편과 번갈아 간다(단편 → 단편 → 장편 1부 → 장편 2부).
# 날짜가 아니라 실린 글로 차례를 센다. 시작한 연재가 덜 끝났으면 다음 발행일에 이어 싣는다.
open_series = E[0] if E and E[0].get('series') and E[0].get('part', 0) < E[0].get('of', 3) else None
shorts = 0   # 마지막 장편 연재 뒤에 실린 단편·중편 수
for e in E:
    if e.get('series'): break
    shorts += 1
if open_series:
    print(f">>> 오늘은 장편 연재 이어 싣기: {open_series.get('seriesTitle')} 제{open_series['part'] + 1}부(전 {open_series.get('of', 3)}부)")
    print(f"    series {open_series['series']} · 작품 {open_series.get('work')} — {open_series.get('author')} · 권역 {open_series.get('region')} · 지난 부의 범위: {open_series.get('range')}")
    print('    지난 부의 글(essays/날짜.json)을 읽고, 그다음 범위부터 원문을 확인한다. 작품·판본·권역은 바꾸지 않는다.')
elif shorts >= 2:
    reg = nxt(E[0].get('region')) if E else ORDER[0]
    print(f'>>> 오늘은 장편 연재 시작(제1부, 전 2부) · 권역 {reg}')
    print('    그 권역에서 원문을 확인할 장편이 없으면 다음 권역:', rest(reg))
else:
    reg = nxt(E[0].get('region')) if E else ORDER[0]
    print(f'>>> 오늘은 단편 · 권역 {reg}' + f' (장편 뒤 단편 {shorts + 1}/2)')
    print('    그 권역에서 원문을 확인할 작품이 없으면 다음 권역:', rest(reg))
print('    한국: 웹 판본은 저작권이 끝난 근대·고전 작품만, 문장웹진·신춘문예 같은 웹 공개 현대 단편은 고르지 않는다. 소장 전자책 서재의 한국 작품은 현대 작품도 된다. 해외는 고전과 현대 작품(전문을 무료로 공개한 것이나 소장 전자책 서재에 있는 것) 모두 된다.')
if not open_series: print('    소장 전자책 서재(구글 드라이브 공유 폴더 — 일본문학·외국문학·한국문학 등 — 와 내 드라이브의 \'공간으로 읽는 소설 서재\', 지침 3-1장)에 차례 권역의 작품이 있으면 거기서 먼저 고른다')

print('== 최근 10회 (최신 먼저)')
for e in E[:10]:
    sr = f" · 연재 {e.get('part')}/{e.get('of')}" if e.get('series') else ''
    print(f" {e.get('date')} 제{e.get('no')}회 | {e.get('side')} · {e.get('region')} · {e.get('language')} · {e.get('form')}{sr} | {e.get('work')} — {e.get('author')} | {e.get('title')}")
print('== 최근 10회 작가(다시 고르지 않음, 이어 싣는 연재는 예외):', ', '.join(sorted({str(e.get('author')) for e in E[:10]})) or '없음')
print('== 지금까지 다룬 작품:', ' / '.join(sorted({f"{e.get('work')}({e.get('author')})" for e in E})) or '없음')

def _load(name, key):
    try: return json.load(open(f'{R}/{name}', encoding='utf-8')).get(key, [])
    except Exception: return []
used = [f"{e.get('title')}({e.get('author')})" for e in _load('established.json', 'entries') if e.get('side') == '해외' and e.get('featured')]
print("== 브리핑 '오늘의 단편'에서 이미 소개한 해외 단편", len(used), '편 — 고르지 않는다:', ' / '.join(used) or '없음')
print('   (브리핑 후보 목록에만 있고 아직 소개되지 않은 작품은 골라도 된다. 발행 도구가 브리핑 쪽에도 소개한 것으로 표시한다)')
nt = [f"{e.get('work')}({e.get('author')})" for e in _load('nights.json', 'readings')]
print('== 평일 밤 Night가 다룬 작품', len(nt), '편 — 고르지 않는다:', ' / '.join(nt) or '없음')
rq = [r for r in ess.get('requests', []) if r.get('status') == 'pending' and r.get('notBefore', '') <= today]
print('== 오늘 다룰 수 있는 독자 요청', len(rq), '건' + (' (연재를 이어 싣는 날에는 다루지 않는다)' if open_series else ''))
for r in sorted(rq, key=lambda r: r.get('requestedAt', ''))[:1]:
    print(' ', json.dumps(r, ensure_ascii=False))
