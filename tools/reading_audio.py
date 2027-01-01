# Night·Drive 글의 mp3: 라디오(radio-dio/radio-dio.github.io의 audio 가지)가 만든 꼭지별 목소리를 받아 시그널 음악과 함께 하나로 잇는다.
# GitHub Actions(.github/workflows/reading-audio.yml)에서 실행한다. 제미나이를 부르지 않으므로 음성 한도를 쓰지 않는다.
# - 소리는 이 저장소의 readings-audio 가지에 둔다: night/날짜.mp3, drive/날짜.mp3, index.json(사이트가 읽는 목록).
#   가지는 늘 커밋 하나로 바꿔 놓아 저장소가 불어나지 않는다. 파일을 통째로 내려받지 않도록 GitHub의 Git API로 새 파일만 더한다.
# - KEEP일이 지난 소리는 릴리스(readings-audio-archive)로 옮기고 목록의 주소만 바꾼다.
# - 라디오의 목소리가 아직 다 없으면 WAIT분까지 1분마다 다시 본다. 그래도 없으면 다음 실행(예약 두 번)에서 잇는다.
import base64, datetime, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request
REPO = os.environ.get('GITHUB_REPOSITORY', 'literarymorning/literarymorning.github.io')
VOICES = os.environ.get('VOICES', 'https://raw.githubusercontent.com/radio-dio/radio-dio.github.io/audio')
SIGNAL = os.environ.get('SIGNAL', 'https://raw.githubusercontent.com/radio-dio/radio-dio.github.io/main/signal')
BRANCH, TAG = 'readings-audio', 'readings-audio-archive'
WAIT = int(os.environ.get('WAIT', '100'))      # 분
FRESH = 10                                     # 며칠 안의 글만 만든다(라디오는 목소리를 21일 남긴다)
KEEP = 40
BITRATE = '48k'
LEAD = {'night': (3.6, 3.0), 'drive': (3.0, 2.4)}   # 시그널과 말이 겹치는 초(라디오의 SIG_LEAD와 같다)
GAP_HI, GAP = 1.6, 2.4                         # 인사말 뒤, 꼭지 사이의 쉼
DRY = os.environ.get('DRY')                    # 시험: 이 폴더에만 쓴다
KST = datetime.timezone(datetime.timedelta(hours=9))


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'readings'}), timeout=120) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
        except OSError: pass
        time.sleep(5 * (i + 1))
    raise RuntimeError(f'받지 못함: {url}')


def api(method, path, body=None):
    a = ['gh', 'api', '-X', method, f'repos/{REPO}/{path}'] + (['--input', '-'] if body is not None else [])
    r = subprocess.run(a, input=json.dumps(body) if body is not None else None, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(f'{method} {path}: {(r.stderr or r.stdout)[:300]}')
    return json.loads(r.stdout) if r.stdout.strip() else {}


def ff(*a): subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', *a], check=True, timeout=900)


def secs(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', f], capture_output=True, text=True, check=True).stdout.strip())


def ready(ch, date, chars):
    """라디오의 목소리 목록이 이 글과 맞으면 [(key, file, model)]"""
    raw = get(f'{VOICES}/{ch}/{date}.json?t={int(time.time())}')
    if not raw: return None
    t = json.loads(raw).get('talks', {})
    keys = list(chars)
    # 인사말을 나누지 못한 회: 첫 꼭지의 소리에 인사말이 붙어 있다(글자 수가 둘을 더하고 빈 줄 둘)
    if 'hi' not in t and len(keys) > 1 and (t.get(keys[1]) or {}).get('chars') == chars['hi'] + 2 + chars[keys[1]]:
        keys = keys[1:]
        if any((t.get(k) or {}).get('chars') != chars[k] for k in keys[1:]): return None
    elif any((t.get(k) or {}).get('chars') != chars[k] for k in keys): return None
    return [(k, t[k]['file'], t[k].get('model', '')) for k in keys]


def build(ch, date, title, parts, out):
    with tempfile.TemporaryDirectory() as tmp:
        fmt = 'aresample=24000,aformat=sample_fmts=fltp:channel_layouts=mono'
        seq = []
        for i, (k, f, _) in enumerate(parts):
            p = f'{tmp}/{i}.mp3'
            data = get(f'{VOICES}/{ch}/{f}')
            if not data: raise RuntimeError(f'목소리 파일이 없음: {f}')
            open(p, 'wb').write(data); seq.append((k, p))
        for n in ('open', 'close'): open(f'{tmp}/{n}.mp3', 'wb').write(get(f'{SIGNAL}/{ch}-{n}.mp3'))
        pad = ''.join(f'[{i}:a]{fmt}' + (f',apad=pad_dur={GAP_HI if k == "hi" else GAP}' if i < len(seq) - 1 else '') + f'[a{i}];' for i, (k, _) in enumerate(seq))
        ff(*sum((['-i', p] for _, p in seq), []), '-filter_complex', pad + ''.join(f'[a{i}]' for i in range(len(seq))) + f'concat=n={len(seq)}:v=0:a=1[v]', '-map', '[v]', '-c:a', 'pcm_s16le', f'{tmp}/v.wav')
        lead, under = LEAD[ch]
        a = max(0, secs(f'{tmp}/open.mp3') - lead); b = a + secs(f'{tmp}/v.wav') - under
        ff('-i', f'{tmp}/v.wav', '-i', f'{tmp}/open.mp3', '-i', f'{tmp}/close.mp3', '-filter_complex',
           f'[0:a]{fmt},adelay={round(a * 1000)}[v];[1:a]{fmt}[o];[2:a]{fmt},adelay={round(b * 1000)}[c];[v][o][c]amix=inputs=3:duration=longest:normalize=0,alimiter=limit=0.95:level=0[m]',
           '-map', '[m]', '-ac', '1', '-ar', '24000', '-c:a', 'libmp3lame', '-b:a', BITRATE, '-metadata', f'title={title}', '-metadata', 'artist=The Literary Morning', '-metadata', f'album={ch.capitalize()}', '-metadata', f'date={date[:4]}', out)


def push(add, drop, index):
    """readings-audio 가지를 새 커밋 하나로 바꾼다. add {경로: 파일}, drop [경로]"""
    try: base = api('GET', f'git/ref/heads/{BRANCH}')['object']['sha']
    except RuntimeError as e:
        if '404' not in str(e) and 'Not Found' not in str(e): raise
        base = None
    blob = lambda b: api('POST', 'git/blobs', {'content': base64.b64encode(b).decode(), 'encoding': 'base64'})['sha']
    tree = [{'path': p, 'mode': '100644', 'type': 'blob', 'sha': blob(open(f, 'rb').read())} for p, f in add.items()]
    tree += [{'path': p, 'mode': '100644', 'type': 'blob', 'sha': None} for p in drop if base]
    tree.append({'path': 'index.json', 'mode': '100644', 'type': 'blob', 'sha': blob((json.dumps(index, ensure_ascii=False, indent=1) + '\n').encode())})
    body = {'tree': tree}
    if base: body['base_tree'] = api('GET', f'git/commits/{base}')['tree']['sha']
    c = api('POST', 'git/commits', {'message': 'Night·Drive 낭독 mp3', 'tree': api('POST', 'git/trees', body)['sha'], 'parents': []})['sha']
    if base: api('PATCH', f'git/refs/heads/{BRANCH}', {'sha': c, 'force': True})
    else: api('POST', 'git/refs', {'ref': f'refs/heads/{BRANCH}', 'sha': c})


def main():
    now = datetime.datetime.now(KST).date()
    raw = None if DRY else get(f'https://raw.githubusercontent.com/{REPO}/{BRANCH}/index.json?t={int(time.time())}')
    index, failed, todo = json.loads(raw) if raw else {}, [], []
    for ch in ('night', 'drive'):
        try: L = json.load(open(f'{ch}s.json', encoding='utf-8'))['readings']
        except OSError: continue
        for e in L:
            if (now - datetime.date.fromisoformat(e['date'])).days <= FRESH: todo.append((ch, e['date']))
    end = time.time() + WAIT * 60
    while todo:
        left = []
        for ch, date in sorted(todo, key=lambda x: x[1]):
            k = f'{ch}-{date}'
            art = json.load(open(f'{ch}s/{date}.json', encoding='utf-8'))
            try:
                parts = ready(ch, date, art['radio']['chars'])
                if not parts:
                    if index.get(k, {}).get('chars') != art['radio']['chars']: left.append((ch, date))
                    continue
                files = [f for _, f, _ in parts]
                if index.get(k, {}).get('files') == files: continue
                out = f'{DRY}/{k}.mp3' if DRY else f'/tmp/{k}.mp3'
                build(ch, date, art['title'], parts, out)
                index[k] = {'url': f'https://raw.githubusercontent.com/{REPO}/{BRANCH}/{ch}/{date}.mp3', 'seconds': round(secs(out)), 'bytes': os.path.getsize(out),
                            'engine': 'gemini', 'lite': sum('lite' in m for _, _, m in parts), 'files': files, 'chars': art['radio']['chars']}
                if not DRY: push({f'{ch}/{date}.mp3': out}, [], index); os.remove(out)
                print('완료', k, index[k]['seconds'], '초', index[k]['bytes'], 'B', flush=True)
            except Exception as e:
                failed.append(f'{k}: {str(e)[:300]}'); print('실패', failed[-1], file=sys.stderr, flush=True)
        todo = left
        if not todo or DRY or time.time() > end: break
        print('목소리를 기다림:', ', '.join(f'{c}-{d}' for c, d in todo), flush=True)
        time.sleep(60)
    if todo: print('아직 목소리가 없음(다음 실행에서):', todo, flush=True)
    # 오래된 소리는 릴리스로
    old = [k for k, v in index.items() if f'/{BRANCH}/' in v['url'] and (now - datetime.date.fromisoformat(k.split('-', 1)[1])).days > KEEP]
    if old and not DRY:
        if subprocess.run(['gh', 'release', 'view', TAG], capture_output=True).returncode:
            subprocess.run(['gh', 'release', 'create', TAG, '--title', 'Night·Drive 낭독 보관', '--notes', '오래된 Night·Drive 낭독 mp3.'], check=True)
        for k in old:
            f = f'/tmp/{k}.mp3'; open(f, 'wb').write(get(index[k]['url']))
            subprocess.run(['gh', 'release', 'upload', TAG, f, '--clobber'], check=True)
            index[k]['url'] = f'https://github.com/{REPO}/releases/download/{TAG}/{k}.mp3'
        push({}, [k.replace('-', '/', 1) + '.mp3' for k in old], index)
        print('보관으로 옮김', old, flush=True)
    if DRY: json.dump(index, open(f'{DRY}/index.json', 'w'), ensure_ascii=False, indent=1)
    if failed: sys.exit(1)


if __name__ == '__main__':
    main()
