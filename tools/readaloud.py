# 낭독용 원고 검사(지침 essay-guide.md 9장). 작가론 발행 도구(author_publish.py)가 쓴다.
# 혼자 돌려 볼 수도 있다: python3 tools/readaloud.py 원고.txt "이 작가가 궁금하다."
import re, sys
HY = re.compile(r'(?:해요|에요|예요|어요|아요|여요|워요|져요|죠|거든요|잖아요|네요|군요|래요|대요|게요|걸요|세요|까요|고요)[.!]+$')


def _sents(t): return [x.strip() for x in re.split(r'(?<=[.?!])\s+', t) if x.strip()]


def check(text, opening):
    """(다듬은 원고, 고칠 것, 참고)"""
    errs, warns = [], []
    ra = re.sub(r'\n{3,}', '\n\n', re.sub(r'[ \t]+\n', '\n', text.replace('\r\n', '\n'))).strip()
    if not ra: return ra, ['read-aloud.txt가 없거나 비어 있음 — author-guide.md 4-1장'], warns
    bad = sorted({c for c in ra if not re.match(r'[가-힣ㄱ-ㅎㅏ-ㅣ0-9 \n.,?!]', c)})
    if bad: errs.append('낭독용 원고에 음성 합성에 쓰지 않는 글자가 있음: ' + ' '.join(repr(c) for c in bad[:20]))
    if not ra.startswith(opening): errs.append(f'낭독용 원고 첫 문장은 "{opening}"로 시작')
    n = len(ra)
    if not 4000 <= n <= 8500: errs.append(f'낭독용 원고 {n}자 — 공백 포함 5,000~6,500자로 맞출 것')
    elif not 4600 <= n <= 6500: warns.append(f'낭독용 원고 {n}자 (권장 5,000~6,500자)')
    paras = [_sents(p) for p in ra.split('\n\n') if p.strip()]
    S = [x for p in paras for x in p]
    longs = [x for x in S if len(x) > 90]
    if longs: (errs if any(len(x) > 150 for x in longs) else warns).append(f'낭독용 원고에 90자가 넘는 문장 {len(longs)}개: {longs[0][:30]}…')
    ch = [len(re.findall(r'[가-힣0-9]', c)) for c in re.split(r'[,.?!\n]', ra) if c.strip()]
    if sum(c > 22 for c in ch) > len(ch) * 0.2: warns.append('낭독용 원고의 호흡이 김 — 쉼표로 10~15음절씩 나눌 것')
    hy = [bool(HY.search(x)) for x in S]
    if sum(hy) > len(S) * 0.2: warns.append(f'낭독 어체: 해요체 {sum(hy)}/{len(S)} — 다섯에 하나 이하로')
    runs = [S[i] for i in range(len(S) - 1) if hy[i] and hy[i + 1]]
    if runs: warns.append(f'낭독 어체: 해요체가 연달아 나오는 곳 {len(runs)}곳: {runs[0][:30]}…')
    edge = [x for p in paras for x in {p[0], p[-1]} if HY.search(x)]
    if edge: warns.append(f'낭독 어체: 단락의 첫·끝 문장이 해요체인 곳 {len(edge)}곳: ' + ' / '.join(x[:30] for x in edge[:4]))
    return ra, errs, warns


if __name__ == '__main__':
    ra, e, w = check(open(sys.argv[1], encoding='utf-8').read(), sys.argv[2])
    print(len(ra), '자'); [print('고칠 것:', x) for x in e]; [print('참고:', x) for x in w]
    sys.exit(1 if e else 0)
