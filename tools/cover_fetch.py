# 표지 그림: covers.json에 적힌 위키미디어 커먼즈 파일을 받아 covers/에 둔다. GitHub Actions(.github/workflows/covers.yml)에서 실행한다.
# - 저작권이 끝났거나 CC0인 것만 받는다(커먼즈의 표시를 확인하고, 아니면 status "rejected").
# - 그림 하나에 둘: covers/<id>.jpg(넓은 화면, 긴 쪽 2000px까지), covers/<id>-s.jpg(폰, 1100px까지).
# - light(제호의 색)와 dark(그림 아래로 스미는 색)를 그림에서 뽑아 적는다.
# - 동영상(webm)은 at(초)의 한 장면을 뽑는다.
import json, os, re, subprocess, sys, tempfile, urllib.parse, urllib.request
UA = {'User-Agent': 'TheLiteraryMorning/1.0 (https://literarymorning.github.io; cover images)'}
API = 'https://commons.wikimedia.org/w/api.php?'


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r: return r.read()


def info(name):
    q = {'action': 'query', 'format': 'json', 'formatversion': '2', 'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': '1920', 'titles': 'File:' + re.sub(r'^File:', '', name)}
    p = json.loads(get(API + urllib.parse.urlencode(q)))['query']['pages'][0]
    return None if p.get('missing') else p['imageinfo'][0]


def size(f):
    w, h = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', f], capture_output=True, text=True, check=True).stdout.strip().split('x')[:2]
    return int(w), int(h)


def tones(f):
    """제호의 색: 그림에서 가장 밝은 쪽의 빛깔을 종이처럼 밝게, 바탕으로 스밀 색: 가장 어두운 쪽"""
    import colorsys
    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', f, '-vf', 'scale=32:24', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    px = sorted((tuple(raw[i:i + 3]) for i in range(0, len(raw), 3)), key=lambda c: .3 * c[0] + .59 * c[1] + .11 * c[2])
    mean = lambda part: [sum(c[k] for c in part) / len(part) / 255 for k in range(3)]
    lo, hi = mean(px[:len(px) // 8]), mean(px[-len(px) // 8:])
    hexa = lambda h, l, s: '#' + ''.join(f'{round(v * 255):02x}' for v in colorsys.hls_to_rgb(h, l, s))
    h, l, s = colorsys.rgb_to_hls(*hi); light = hexa(h, .91, min(s * 1.6 + .04, .8))
    h, l, s = colorsys.rgb_to_hls(*lo); dark = hexa(h, min(l, .1), min(s, .5))
    return light, dark


def main():
    C = json.load(open('covers.json', encoding='utf-8')); bad = []
    os.makedirs('covers', exist_ok=True)
    for c in C['covers']:
        out = f"covers/{c['id']}.jpg"
        if c.get('status') == 'rejected' or (c.get('w') and os.path.exists(out)): continue
        try:
            i = info(c['file'])
            if not i: raise ValueError('커먼즈에 없는 파일')
            m = i.get('extmetadata', {}); lic = m.get('LicenseShortName', {}).get('value', '')
            if not re.search(r'public domain|^pd|cc0|no restrictions', lic, re.I): raise ValueError(f'쓸 수 없는 사용 조건: {lic}')
            with tempfile.TemporaryDirectory() as t:
                src = f'{t}/src'
                if i['mime'].startswith('video/') or c.get('at') is not None:
                    subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-user_agent', UA['User-Agent'], '-ss', str(c.get('at', 0)), '-i', i['url'].split('?')[0], '-frames:v', '1', src + '.png'], check=True, timeout=600)
                    src += '.png'
                else:
                    open(src, 'wb').write(get(i.get('thumburl') or i['url']))
                for name, px, q in ((out, 2000, '4'), (out[:-4] + '-s.jpg', 1100, '5')):
                    subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-i', src, '-frames:v', '1', '-vf', f"scale='min(iw,if(gte(iw,ih),{px},-2))':'if(gte(iw,ih),-2,min(ih,{px}))':flags=lanczos", '-pix_fmt', 'yuvj420p', '-q:v', q, name], check=True, timeout=300)
            c['w'], c['h'] = size(out); c['light'], c['dark'] = tones(out); c['license'] = lic; c['page'] = i.get('descriptionurl', '').split('?')[0]; c.pop('status', None); c.pop('reason', None)
            print('받음', c['id'], c['w'], c['h'], os.path.getsize(out))
        except Exception as e:
            bad.append(f"{c['id']}: {str(e)[:200]}"); print('실패', bad[-1], file=sys.stderr)
            if isinstance(e, ValueError): c.update(status='rejected', reason=str(e))
    open('covers.json', 'w', encoding='utf-8').write(json.dumps(C, ensure_ascii=False, indent=1) + '\n')
    if bad: open('/tmp/cover_failed', 'w').write('\n'.join(bad) + '\n')


if __name__ == '__main__': main()
