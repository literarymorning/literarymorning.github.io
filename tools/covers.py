# 표지 그림: 글마다 한 장, 한 번 쓴 그림은 다시 쓰지 않는다(운영자 2027-01-01). 지침은 tools/cover-guide.md
# 글을 발행하는 도구들이 불러 쓴다: check(cover, R) → (고칠 것, 참고). 고른 그림은 그 글의 파일에 "cover"로 남기고,
# GitHub Actions(tools/cover_fetch.py)가 그것을 읽어 받아 온다. covers.json과 covers/는 Actions만 고친다.
# 보기: python3 tools/covers.py        → 이미 쓴 그림(최신부터)과 여분의 수
import json, os, re, sys
KINDS = [('issue', 'index.json', 'issues'), ('essay', 'essays.json', 'essays'), ('author', 'authors.json', 'essays'), ('night', 'nights.json', 'readings'), ('drive', 'drives.json', 'readings')]


def norm(name): return re.sub(r'[\s_]+', ' ', re.sub(r'^File:', '', str(name or ''))).strip().lower()


def load(R, f, d=None):
    try: return json.load(open(f'{R}/{f}', encoding='utf-8'))
    except OSError: return {} if d is None else d


def used(R, but=None):
    """쓴 그림 {(파일, 초)}. but은 지금 쓰는 글의 이름표(그 글의 것은 뺀다)"""
    return {(norm(c['file']), c.get('at')) for c in load(R, 'covers.json').get('covers', []) if c.get('id') != but}


def check(cover, R, key):
    if not cover: return [], ['cover(표지 그림)가 없음 — 여분의 그림이 걸린다. 글과 이어지는 그림을 고르는 편이 훨씬 낫다(tools/cover-guide.md)']
    if not isinstance(cover, dict): return ['cover는 {"file", "title", "by", "year", "focus"}'], []
    e, w = [], []
    f = cover['file'] = re.sub(r'^File:', '', str(cover.get('file') or '')).strip()
    for k in ('file', 'title', 'year'):
        if not str(cover.get(k) or '').strip(): e.append(f'cover.{k}이 없음')
    if not re.search(r'\.(jpe?g|png|tiff?|webp|gif|webm|ogv)$', f, re.I): e.append('cover.file은 커먼즈의 파일 이름(확장자까지)')
    if re.search(r'\.(webm|ogv)$', f, re.I) and cover.get('at') is None: e.append('cover.at(동영상에서 뽑을 초)이 없음')
    if cover.get('focus') and not re.match(r'^\d+% \d+%$', cover['focus']): e.append('cover.focus는 "50% 30%" 꼴')
    if cover.get('trim') and not re.match(r'^(\d+(\.\d+)? ){3}\d+(\.\d+)?$', cover['trim']): e.append('cover.trim은 잘라 낼 가장자리 "왼 위 오른 아래"(퍼센트) 꼴. 예: "3 2 3 8"')
    if (norm(f), cover.get('at')) in used(R, key): e.append(f'이미 다른 글의 표지로 쓴 그림: {f} — 다른 그림을 고른다')
    if any(norm(x.get('file')) == norm(f) for x in load(R, 'covers.json').get('rejected', [])): e.append(f'쓸 수 없어 버린 그림: {f}')
    if not cover.get('by'): w.append('cover.by(만든 이)가 없음')
    return e, w


def clean(cover): return {k: cover[k] for k in ('file', 'at', 'trim', 'title', 'by', 'year', 'focus') if cover.get(k) not in (None, '')}


if __name__ == '__main__':
    R = os.environ.get('R', '/home/claude/site')
    C = load(R, 'covers.json').get('covers', [])
    u = used(R); st = [s for s in load(R, 'covers-stock.json').get('stock', []) if not s.get('for') and (norm(s['file']), s.get('at')) not in u]
    print(f'쓴 그림 {len(C)}장, 여분 {len(st)}장' + (' — 여분이 적다. cover-guide.md 「여분 채우기」대로 열 장을 더한다' if len(st) < 25 else ''))
    for c in sorted(C, key=lambda c: c['id'][-10:], reverse=True)[:int(sys.argv[1]) if len(sys.argv) > 1 else 400]:
        print(f"  {c['id']} | {c.get('title')} | {c.get('by', '')} | {c.get('year', '')}")
