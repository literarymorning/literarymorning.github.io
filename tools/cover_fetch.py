# 표지 그림 받기: 표지가 없는 글마다 그 글이 고른 그림("cover")을, 없거나 쓸 수 없으면 여분(covers-stock.json)에서 아직 안 쓴 것을 받아 covers/에 둔다.
# GitHub Actions(.github/workflows/covers.yml)에서 실행한다. 한 번 쓴 그림은 다시 쓰지 않는다.
# - 위키미디어 커먼즈의 파일 가운데 저작권이 끝났거나 CC0인 것만(사용 조건을 확인하고, 아니면 rejected에 적는다).
# - 글 하나에 둘: covers/<글 이름표>.jpg(긴 쪽 1920px까지), <글 이름표>-s.jpg(폰, 1000px까지). 이름표는 issue|essay|author|night|drive-날짜
# - trim "왼 위 오른 아래"(퍼센트)가 있으면 그만큼 가장자리를 잘라 낸다(종이 여백, 액자).
# - light(제호의 색)·dark(바탕으로 스미는 색)·tone(그림의 빛깔)을 그림에서 뽑아 적는다. 동영상은 at(초)의 한 장면.
import json, os, re, subprocess, sys, tempfile, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from covers import KINDS, clean, load, norm
UA = {'User-Agent': 'TheLiteraryMorning/1.0 (https://literarymorning.github.io; cover images)'}
API = 'https://commons.wikimedia.org/w/api.php?'


def get(url, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r: return r.read()
        except OSError as e: err = e; time.sleep(6 * (i + 1))
    raise err


def info(name):
    q = {'action': 'query', 'format': 'json', 'formatversion': '2', 'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': '1920', 'titles': 'File:' + name}
    for i in range(6):
        r = json.loads(get(API + urllib.parse.urlencode(q)))
        if 'query' in r: break
        time.sleep(8 * (i + 1))
    p = r['query']['pages'][0]
    return None if p.get('missing') or 'imageinfo' not in p else p['imageinfo'][0]


def size(f):
    w, h = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', f], capture_output=True, text=True, check=True).stdout.strip().split('x')[:2]
    return int(w), int(h)


def tones(f):
    import colorsys
    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', f, '-vf', 'scale=32:24', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    px = sorted((tuple(raw[i:i + 3]) for i in range(0, len(raw), 3)), key=lambda c: .3 * c[0] + .59 * c[1] + .11 * c[2])
    mean = lambda part: [sum(c[k] for c in part) / len(part) / 255 for k in range(3)]
    hexa = lambda h, l, s: '#' + ''.join(f'{round(v * 255):02x}' for v in colorsys.hls_to_rgb(h, l, s))
    h, l, s = colorsys.rgb_to_hls(*mean(px[-(len(px) // 8):])); light = hexa(h, .91, min(s * 1.6 + .04, .8))
    h, l, s = colorsys.rgb_to_hls(*mean(px[:len(px) // 8])); dark = hexa(h, min(l, .1), min(s, .5))
    # 빛깔: 색상환을 열둘로 나눠 그림에서 가장 힘센 색 하나를 고른다. 흑백 그림이면 회색으로 둔다
    bins = [[] for _ in range(12)]
    for c in px:
        h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in c)); bins[int(h * 12 + .5) % 12].append(((max(c) - min(c)) * (1 - abs(2 * l - 1) ** 2), c))
    top = sorted(max(bins, key=lambda b: sum(w * w for w, _ in b)), reverse=True)
    h, l, s = colorsys.rgb_to_hls(*mean([c for _, c in top[:max(1, len(top) // 3)]]))
    tone = hexa(h, min(max(l, .42), .58), 0 if s < .04 else min(max(s * 1.15, .16), .55))
    return light, dark, tone


def fetch(key, c):
    """그림 하나를 받아 표지로 만든다. 쓸 수 없는 그림이면 ValueError"""
    i = info(c['file'])
    if not i: raise ValueError('커먼즈에 없는 파일')
    lic = i.get('extmetadata', {}).get('LicenseShortName', {}).get('value', '')
    if not re.search(r'public domain|^pd|cc0|no restrictions', lic, re.I): raise ValueError(f'쓸 수 없는 사용 조건: {lic}')
    if c.get('at') is None and max(i.get('width', 0), i.get('height', 0)) < 1100: raise ValueError('너무 작은 그림')
    out = f'covers/{key}.jpg'
    with tempfile.TemporaryDirectory() as t:
        src = f'{t}/src'
        if i['mime'].startswith('video/') or c.get('at') is not None:
            subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-user_agent', UA['User-Agent'], '-ss', str(c.get('at', 0)), '-i', i['url'].split('?')[0], '-frames:v', '1', src + '.png'], check=True, timeout=600)
            src += '.png'
        else: open(src, 'wb').write(get(i.get('thumburl') or i['url']))
        l, u, r, d = (float(x) / 100 for x in (c.get('trim') or '0 0 0 0').split())      # 액자·여백 잘라 내기
        cut = f'crop=iw*{1 - l - r:.4f}:ih*{1 - u - d:.4f}:iw*{l:.4f}:ih*{u:.4f},'
        for name, px, q in ((out, 1920, '6'), (out[:-4] + '-s.jpg', 1000, '6')):
            subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-i', src, '-frames:v', '1', '-vf', cut + f"scale='if(gte(iw,ih),min(iw,{px}),-2)':'if(gte(iw,ih),-2,min(ih,{px}))':flags=lanczos", '-pix_fmt', 'yuvj420p', '-q:v', q, name], check=True, timeout=300)
    w, h = size(out); light, dark, tone = tones(out)
    return {'id': key, **clean(c), 'w': w, 'h': h, 'light': light, 'dark': dark, 'tone': tone, 'license': lic, 'page': i.get('descriptionurl', '').split('?')[0]}


def pages():
    """(이름표, 글이 고른 그림) 최신부터"""
    out, months = [], {}
    for kind, f, k in KINDS:
        for e in load('.', f).get(k, []):
            d = e['date']
            if kind == 'issue':
                m = months.setdefault(d[:7], load('.', f'issues/{d[:7]}.json').get('issues', {})); want = (m.get(d) or {}).get('cover')
            else: want = load('.', f"{dict(essay='essays', author='authors', night='nights', drive='drives')[kind]}/{d}.json").get('cover')
            out.append((f'{kind}-{d}', want))
    return sorted(out, key=lambda x: x[0][-10:], reverse=True)


def main():
    C = load('.', 'covers.json') or {}; L = C.setdefault('covers', []); bad = C.setdefault('rejected', []); failed = []
    C['about'] = '표지 그림. 글마다 하나, 한 번 쓴 그림은 다시 쓰지 않는다. tools/cover_fetch.py가 쓴다(직접 고치지 않는다). 고르는 법은 tools/cover-guide.md'
    os.makedirs('covers', exist_ok=True)
    stock = load('.', 'covers-stock.json').get('stock', [])
    left = int(os.environ.get('MAX', '80'))
    for key, want in pages():
        have = next((c for c in L if c['id'] == key), None)
        sig = lambda c: (norm(c['file']), c.get('at'))
        taken = {sig(c) for c in L if c['id'] != key}; no = {norm(b['file']) for b in bad}
        if have and have.get('tone') and os.path.exists(f'covers/{key}.jpg') and (not want or sig(want) == sig(have) or sig(want) in taken or norm(want.get('file')) in no): continue
        if left <= 0: continue
        for c in ([want] if want and want.get('file') else []) + ([have] if have else []) + [s for s in stock if s.get('for') == key] + [s for s in stock if not s.get('for')]:
            if sig(c) in taken or norm(c['file']) in {norm(b['file']) for b in bad}: continue
            try:
                new = fetch(key, c); left -= 1
                L[:] = [x for x in L if x['id'] != key] + [new]
                print('받음', key, new['title'], new['w'], new['h'], os.path.getsize(f'covers/{key}.jpg') // 1024, 'KB', flush=True); break
            except ValueError as e: bad.append({'file': c['file'], 'for': key, 'reason': str(e)}); print('버림', key, c['file'], e, flush=True)
            except Exception as e: failed.append(f'{key}: {str(e)[:200]}'); print('실패', failed[-1], file=sys.stderr, flush=True); break
        else: failed.append(f'{key}: 걸 그림이 없음(여분을 채울 것)')
        time.sleep(1)
        L.sort(key=lambda c: (c['id'][-10:], c['id']), reverse=True)
        open('covers.json', 'w', encoding='utf-8').write(json.dumps(C, ensure_ascii=False, indent=1) + '\n')
    keep = {f"{c['id']}{s}.jpg" for c in L for s in ('', '-s')}
    for f in os.listdir('covers'):
        if f not in keep: os.remove(f'covers/{f}')
    if failed: open('/tmp/cover_failed', 'w').write('\n'.join(failed) + '\n')


if __name__ == '__main__': main()
