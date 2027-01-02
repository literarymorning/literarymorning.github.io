# 도입부의 길잡이 검사(지침 tools/opening-guide.md). essay_publish.py, author_publish.py, reading_publish.py가 쓴다.
# 혼자 돌려 보기: python3 tools/opening.py 원고.txt   (앞 900자만 본다)
import re, sys

KEYS = {'what': '어떤 이야기인가', 'from': '출발', 'to': '도착', 'conflict': '가장 큰 갈등', 'overcome': '넘어야 할 것', 'task': '풀어야 할 과제'}
CONFLICT = re.compile(r'갈등|쟁점|다투는 점|맞서|맞선|맞부딪|부딪히|부딪힙|부딪칩')
TASK = re.compile(r'넘어야|풀어야|과제|이겨 내야')
SEE = '— tools/opening-guide.md를 처음부터 끝까지 읽고 도입부를 길잡이로 고칠 것'


def check(guide, text, span=900):
    """meta의 guide와 도입부 글을 본다. (고칠 것, 참고)"""
    errs, warns = [], []
    if not isinstance(guide, dict): errs.append(f'meta.guide(길잡이 여섯 칸)가 없음 {SEE}')
    else:
        for k, name in KEYS.items():
            v = str(guide.get(k) or '').strip()
            if len(v) < 4: errs.append(f'meta.guide.{k}({name})가 비어 있음 {SEE}')
            elif len(v) > 140: warns.append(f'meta.guide.{k}({name}) {len(v)}자 — 한 문장으로 줄일 것')
        vals = [re.sub(r'\W', '', str(guide.get(k) or '')) for k in KEYS]
        if len({v for v in vals if v}) < len([v for v in vals if v]): errs.append('meta.guide에 같은 말이 되풀이됨 — 갈등, 넘어야 할 것, 과제를 저마다 다르게')
    head = text[:span]
    if not text.strip(): return errs, warns
    if not CONFLICT.search(head): errs.append(f'도입부 {span}자 안에 가장 큰 갈등을 말하는 문장이 없음("가장 큰 갈등은 …", 사건사고는 쟁점) {SEE}')
    if not TASK.search(head): errs.append(f'도입부 {span}자 안에 넘어야 할 것·풀어야 할 과제를 말하는 문장이 없음 {SEE}')
    m = re.search(r'결말까지 (?:이야기|말)|결말을 다룹|결말도 나오|결말에 가까운', head)
    if m: errs.append(f'도입부에 결말을 말하겠다는 예고가 있음("{m.group(0)}") — 소설의 결말은 말하지 않고 맨 끝에 상상하게 하는 귀띔을 둔다(tools/opening-guide.md 2-1장)')
    # 길잡이가 끝나는 자리까지: 갈등과 과제가 처음 나온 곳 가운데 뒤쪽
    ends = [m.end() for m in (CONFLICT.search(head), TASK.search(head)) if m]
    upto = head[:max(ends)] if len(ends) == 2 else head[:600]
    years = re.findall(r'1\d{3}년|20\d{2}년', upto)
    if len(years) > 1: warns.append(f'길잡이가 끝나기 전에 연도가 {len(years)}번 나옴({", ".join(years[:5])}) — 하나까지')
    bio = re.findall(r'태어나|태어났|출판사|번역본|옮긴 |옮긴이|판본|단편집에 실|잡지에 실|상을 받', upto)
    if bio: warns.append(f'길잡이보다 앞에 작가 이력·판본 이야기가 있음({", ".join(dict.fromkeys(bio))}) — 길잡이 뒤로 옮길 것')
    if len(ends) == 2 and max(ends) > 750: warns.append(f'갈등과 과제가 {max(ends)}자에서야 다 나옴 — 더 앞으로')
    return errs, warns



def body(secs):
    """사이트에 글로 실리는 본문(공간, 작가론). 지침 tools/opening-guide.md 4-1장. (고칠 것, 참고)"""
    errs, warns = [], []
    see = '— tools/opening-guide.md 4-1장'
    ps = [[b['p'] for b in s['blocks'] if b.get('p')] for s in secs]
    if not ps or not ps[0]: return errs, warns
    first, head = ps[0][0], ' '.join(ps[0])[:1000]
    years = re.findall(r'1\d{3}년|20\d{2}년', first)
    if years: errs.append(f'본문 첫 문단에 연도가 있음({", ".join(years[:5])}) — 작가 이력과 발표 사항은 길잡이 뒤 한 문단으로 {see}')
    if not CONFLICT.search(head): errs.append(f'본문 앞 1,000자 안에 가장 큰 갈등을 말하는 문장이 없음 {see}')
    if not (TASK.search(head) or '?' in head or re.search(r'는가\.|까\.|물음', head)): errs.append(f'본문 앞 1,000자 안에 풀어야 할 과제(물음)가 없음 {see}')
    every = [p for s in ps for p in s]
    long = sorted((len(p), p[:18]) for p in every if len(p) > 450)[::-1]
    if long: warns.append(f'450자가 넘는 문단 {len(long)}개 — 나눌 것: ' + ' / '.join(f'{t}…({n}자)' for n, t in long[:4]))
    n = sum(p.count('원문은') for p in every)
    if n > 6: warns.append(f'"원문은"이 {n}번 — 다섯 번 안팎으로. 장면은 그대로 서술할 것')
    return errs, warns


if __name__ == '__main__':
    e, w = check({k: f'{k}____' for k in KEYS}, open(sys.argv[1], encoding='utf-8').read().strip())
    [print('고칠 것:', x) for x in e]; [print('참고:', x) for x in w]
    print('도입부 통과' if not e else '도입부를 고칠 것'); sys.exit(1 if e else 0)
