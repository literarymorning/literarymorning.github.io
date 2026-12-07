# 공간으로 읽는 소설: 소장 전자책(EPUB, DRM 없음)에서 본문을 뽑는다. 지침 3-1장.
# 사용: python3 -I tools/epub_text.py <책.epub> <출력 폴더>
# - 서지(제목·저자·출판사·옮긴이·날짜·ISBN)와 판권면으로 보이는 줄, 목차, 글자 수를 출력한다. 본문은 출력하지 않는다.
# - 본문은 <출력 폴더>/text.txt 에 읽는 차례(spine)대로, 항목마다 "=== [번호] 제목 ===" 줄을 앞세워 쓴다.
# - 압축은 디스크에 풀지 않고 메모리에서 읽는다. 이 파일과 text.txt는 저장소에 넣지 않는다.
import html, os, posixpath, re, sys, zipfile

if len(sys.argv) != 3:
    sys.exit('사용: python3 -I tools/epub_text.py <책.epub> <출력 폴더>')
src, out = sys.argv[1], sys.argv[2]
LIMIT = 80 * 1024 * 1024  # 압축을 푼 본문 합계 상한(압축 폭탄 방지)

try:
    z = zipfile.ZipFile(src)
except zipfile.BadZipFile:
    sys.exit('EPUB(zip)이 아님')
names = set(z.namelist())
if 'META-INF/encryption.xml' in names:
    enc = z.read('META-INF/encryption.xml').decode('utf-8', 'replace')
    if re.search(r'EncryptedData', enc) and not re.search(r'obfuscation', enc, re.I):
        sys.exit('DRM으로 잠긴 EPUB — 읽을 수 없음')

def rd(n):
    if z.getinfo(n).file_size > LIMIT: sys.exit(f'항목이 너무 큼: {n}')
    return z.read(n).decode('utf-8', 'replace')

opf = None
if 'META-INF/container.xml' in names:
    m = re.search(r'full-path="([^"]+)"', rd('META-INF/container.xml'))
    opf = m and m.group(1)
if not opf or opf not in names:
    opf = next((n for n in names if n.endswith('.opf')), None)
if not opf: sys.exit('OPF를 찾지 못함')
o = rd(opf)
base = posixpath.dirname(opf)

def dc(tag):
    return [html.unescape(re.sub(r'<[^>]+>', '', v)).strip() for v in re.findall(rf'<dc:{tag}\b[^>]*?(?<!/)>(.*?)</dc:{tag}>', o, re.S)]

print('== 서지(OPF)')
for tag, label in [('title', '제목'), ('creator', '저자'), ('contributor', '기여자(옮긴이 등)'), ('publisher', '출판사'), ('date', '날짜'), ('identifier', '식별자'), ('language', '언어')]:
    v = [x for x in dc(tag) if x]
    print(f' {label}:', ' / '.join(v) if v else '(없음)')
pub = [x for x in dc('publisher') if x and not re.search(r'calibre|unknown|알 수 없음', x, re.I)]
if pub: print(f'>>> 판본 판정: 쓸 수 있음(OPF 출판사: {pub[0]}). 옮긴이가 위에 없으면 출판사·서점 도서 페이지를 검색해 확인한다')
else: print('>>> 판본 판정: 쓰지 않음(OPF에 출판사가 없다. 정식 출간본인지 확인할 수 없는 파일)')

items = {}
for m in re.finditer(r'<item\b[^>]*>', o):
    t = m.group(0)
    i, h = re.search(r'\bid="([^"]+)"', t), re.search(r'\bhref="([^"]+)"', t)
    if i and h: items[i.group(1)] = posixpath.normpath(posixpath.join(base, html.unescape(h.group(1)).split('#')[0]))
spine = [items[i] for i in re.findall(r'<itemref\b[^>]*\bidref="([^"]+)"', o) if i in items]

def text_of(x):
    x = re.sub(r'(?is)<(script|style|head)\b.*?</\1>', '', x)
    x = re.sub(r'(?i)<br\s*/?>', '\n', x)
    x = re.sub(r'(?i)</(p|div|h[1-6]|li|blockquote|tr|section)>', '\n', x)
    x = html.unescape(re.sub(r'<[^>]+>', '', x))
    lines = [re.sub(r'[ \t　]+', ' ', l).strip() for l in x.split('\n')]
    return '\n'.join(l for l in lines if l)

def heading(x):
    m = re.search(r'(?is)<h[1-3]\b[^>]*>(.*?)</h[1-3]>', x) or re.search(r'(?is)<title>(.*?)</title>', x)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', m.group(1)))).strip()[:40] if m else ''

os.makedirs(out, exist_ok=True)
total, parts, colophon, seen = 0, [], [], set()
with open(os.path.join(out, 'text.txt'), 'w', encoding='utf-8') as f:
    for n, p in enumerate(spine, 1):
        if p not in names or p in seen: continue
        seen.add(p)
        raw = rd(p)
        t = text_of(raw)
        total += len(t)
        if total > LIMIT: sys.exit('본문이 너무 큼')
        h = heading(raw)
        parts.append((n, h, len(t)))
        f.write(f'=== [{n}] {h} ===\n{t}\n\n')
        for l in t.split('\n'):
            if len(l) <= 80 and re.search(r'옮긴이|옮김|번역|역자|펴낸곳|펴낸이|발행처|출판사|ISBN|초판|copyright|©', l, re.I):
                colophon.append(l)

print('== 판권면으로 보이는 줄(옮긴이·출판사 확인용)')
for l in colophon[:12]: print(' ', l)
if not colophon: print('  (찾지 못함)')
print(f'== 목차(읽는 차례 {len(parts)}항목, 본문 {total:,}자)')
for n, h, c in parts:
    if c >= 200: print(f' [{n}] {h or "(제목 없음)"} — {c:,}자')
print('본문 파일:', os.path.join(out, 'text.txt'), '— 저장소에 넣지 않는다')
