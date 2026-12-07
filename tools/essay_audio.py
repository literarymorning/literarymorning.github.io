# 공간으로 읽는 소설: essays/*.json 의 낭독용 원고(readAloud)로 mp3를 만든다. GitHub Actions(.github/workflows/essay-audio.yml)에서 실행한다.
# - 목소리: Microsoft Edge 온라인 음성 합성(edge-tts)의 한국어 여성 음성. 문단마다 따로 합성하고 문단 사이에 쉼을 넣어 하나로 잇는다.
# - 만든 파일은 audio/YYYY-MM-DD.mp3 에 두고(사이트가 audio/mpeg로 내보내 휴대폰에서 바로 재생됨), 글 파일에 audio 정보를 적는다.
# - 사이트 용량(1GB)을 넘지 않게 최근 KEEP편만 audio/에 두고, 그보다 오래된 파일은 저장소 릴리스(audio-archive)로 옮긴다.
# - 원고가 바뀌면(hash가 달라지면) 다시 만든다. 실패한 글은 건너뛰고 /tmp/audio_failed 에 적는다.
import asyncio, glob, hashlib, json, os, shutil, subprocess, sys, tempfile
import edge_tts

VOICE = 'ko-KR-SunHiNeural'
RATE = '+0%'
PAUSE = 0.7          # 문단 사이 쉼(초)
BITRATE = '32k'      # 말소리용 단일 채널. 15분에 약 3.6MB
KEEP = 45            # audio/에 남겨 둘 최근 편수(약 석 달)
TAG = 'audio-archive'
REPO = os.environ.get('GITHUB_REPOSITORY', 'literarymorning/literarymorning.github.io')
failed = []


def text_hash(t):
    return hashlib.sha1(f'{VOICE}|{RATE}|{PAUSE}|{BITRATE}\n{t}'.encode()).hexdigest()[:16]


def run(*a):
    subprocess.run(a, check=True)


async def speak(text, path):
    last = None
    for attempt in range(4):
        try:
            await edge_tts.Communicate(text, VOICE, rate=RATE).save(path)
            if os.path.exists(path) and os.path.getsize(path) > 0:
                return
        except Exception as e:  # 일시 오류는 잠시 쉬었다 다시
            last = e
        await asyncio.sleep(4 * (attempt + 1))
    raise RuntimeError(f'음성 합성 실패: {last}')


async def build(e, out):
    paras = [' '.join(p.split()) for p in e['readAloud'].split('\n\n') if p.strip()]
    tmp = tempfile.mkdtemp()
    try:
        sil = f'{tmp}/sil.mp3'
        run('ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(PAUSE),
            '-c:a', 'libmp3lame', '-b:a', '48k', sil)
        parts = []
        for i, p in enumerate(paras):
            f = f'{tmp}/p{i:03d}.mp3'
            await speak(p, f)
            parts += [f, sil]
        with open(f'{tmp}/list.txt', 'w') as fh:
            for f in parts:
                fh.write(f"file '{f}'\n")
        title = f"공간으로 읽는 소설 제{e.get('no')}회 — {e.get('title', '')}"
        run('ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/list.txt',
            '-ac', '1', '-ar', '24000', '-c:a', 'libmp3lame', '-b:a', BITRATE,
            '-metadata', f'title={title}', '-metadata', 'artist=The Literary Morning',
            '-metadata', 'album=공간으로 읽는 소설', '-metadata', f"date={e['date'][:4]}", out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def seconds(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', path],
                       capture_output=True, text=True, check=True)
    return round(float(r.stdout.strip()))


def save(p, e):
    with open(p, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(e, ensure_ascii=False))


def main():
    os.makedirs('audio', exist_ok=True)
    for p in sorted(glob.glob('essays/*.json')):
        e = json.load(open(p, encoding='utf-8'))
        ra = e.get('readAloud')
        if not ra:
            continue
        h = text_hash(ra)
        a = e.get('audio') or {}
        local = f"audio/{e['date']}.mp3"
        if a.get('hash') == h and (str(a.get('url', '')).startswith('https://') or os.path.exists(local)):
            continue
        print('음성 만들기', e['date'], flush=True)
        try:
            asyncio.run(build(e, local + '.part.mp3'))
            os.replace(local + '.part.mp3', local)
        except Exception as err:
            print('실패', e['date'], err, file=sys.stderr)
            failed.append(f"{e['date']}: {err}")
            if os.path.exists(local + '.part.mp3'):
                os.remove(local + '.part.mp3')
            continue
        e['audio'] = {'url': local, 'seconds': seconds(local), 'bytes': os.path.getsize(local), 'voice': VOICE, 'hash': h}
        save(p, e)
        print('완료', local, e['audio']['seconds'], '초', e['audio']['bytes'], 'B', flush=True)

    # 오래된 음성은 릴리스로 옮긴다
    old = sorted(glob.glob('audio/*.mp3'), reverse=True)[KEEP:]
    if old:
        if subprocess.run(['gh', 'release', 'view', TAG], capture_output=True).returncode != 0:
            run('gh', 'release', 'create', TAG, '--title', '공간으로 읽는 소설 음성 보관',
                '--notes', '석 달이 지난 공간으로 읽는 소설 낭독 mp3를 보관한다.')
        for f in old:
            name = os.path.basename(f)
            run('gh', 'release', 'upload', TAG, f, '--clobber')
            p = f'essays/{name[:-4]}.json'
            if os.path.exists(p):
                e = json.load(open(p, encoding='utf-8'))
                if e.get('audio'):
                    e['audio']['url'] = f'https://github.com/{REPO}/releases/download/{TAG}/{name}'
                    save(p, e)
            os.remove(f)
            print('보관', name, flush=True)

    if failed:
        open('/tmp/audio_failed', 'w').write('\n'.join(failed) + '\n')


main()
