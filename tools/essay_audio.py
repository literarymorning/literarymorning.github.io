# 공간으로 읽는 소설: essays/*.json 의 낭독용 원고(readAloud)로 mp3를 만든다. GitHub Actions(.github/workflows/essay-audio.yml)에서 실행한다.
# - 목소리: Microsoft Edge 온라인 음성 합성(edge-tts)의 한국어 음성. 글의 narrator(소설 화자의 성별)에 따라 VOICES에서 고른다
#   (남성: 현수, 여성: 선희. 2026-12-07 운영자가 참고 녹음과 견본을 듣고 정함).
# - 쉼(PACING): 'v1'은 문단마다 합성하고 문단 사이에 PAUSE초를 넣는다. 'v2'는 문장마다 따로 합성해 앞뒤 무음을 걷어 내고,
#   문장 길이와 문장부호에 따라 달라지는 쉼(문장 사이 0.7~2.8초, 문단 사이 2.6~3.8초)을 직접 넣는다. 사람이 읽듯 쉼이 고르지 않게 하려는 것.
# - 만든 파일은 audio/YYYY-MM-DD.mp3 에 두고(사이트가 audio/mpeg로 내보내 휴대폰에서 바로 재생됨), 글 파일에 audio 정보를 적는다.
# - 사이트 용량(1GB)을 넘지 않게 최근 KEEP편만 audio/에 두고, 그보다 오래된 파일은 저장소 릴리스(audio-archive)로 옮긴다.
# - 원고나 설정이 바뀌면(hash가 달라지면) 다시 만든다. 실패한 글은 건너뛰고 /tmp/audio_failed 에 적는다.
# - tools/voice_sample.py 가 이 파일의 build()로 목소리·쉼 견본을 만든다.
import asyncio, glob, hashlib, json, os, random, re, shutil, subprocess, sys, tempfile
import edge_tts

VOICES = {
    '남성': {'voice': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+15%', 'pitch': '-20Hz'},
    '여성': {'voice': 'ko-KR-SunHiNeural', 'rate': '+5%', 'pitch': '-10Hz'},
}
DEFAULT_NARRATOR = '여성'
VOICE = 'ko-KR-SunHiNeural'   # build()에 목소리를 넘기지 않을 때의 기본값
RATE = '+0%'
PITCH = '+0Hz'
PACING = 'v2'
PAUSE = 0.7          # v1: 문단 사이 쉼(초)
BITRATE = '32k'      # 말소리용 단일 채널. 15분에 약 3.6MB
KEEP = 45            # audio/에 남겨 둘 최근 편수(약 석 달)
TAG = 'audio-archive'
REPO = os.environ.get('GITHUB_REPOSITORY', 'literarymorning/literarymorning.github.io')
failed = []


def voice_of(e):
    return VOICES.get(e.get('narrator')) or VOICES[DEFAULT_NARRATOR]


def text_hash(e):
    v = voice_of(e)
    key = f"{v['voice']}|{v['rate']}|{v['pitch']}|{PACING}|{BITRATE}"
    return hashlib.sha1(f"{key}\n{e['readAloud']}".encode()).hexdigest()[:16]


def run(*a):
    subprocess.run(a, check=True)


async def speak(text, path, voice=None, rate=None, pitch=None):
    last = None
    for attempt in range(5):
        try:
            await edge_tts.Communicate(text, voice or VOICE, rate=rate or RATE, pitch=pitch or PITCH).save(path)
            if os.path.exists(path) and os.path.getsize(path) > 0:
                return
        except Exception as e:  # 일시 오류는 잠시 쉬었다 다시
            last = e
        await asyncio.sleep(4 * (attempt + 1))
    raise RuntimeError(f'음성 합성 실패: {last}')


def sentences(p):
    return [x.strip() for x in re.findall(r'[^.?!]+[.?!]+|[^.?!]+$', p) if x.strip()]


def pause_after(s, para_end, rnd):
    if para_end:
        return round(3.0 + rnd.uniform(-0.4, 0.8), 2)
    syl = len(re.findall(r'[가-힣0-9]', s))
    base = 0.9 + 0.03 * min(syl, 45)
    if s.endswith('?'):
        base += 0.4
    elif s.endswith('!'):
        base += 0.2
    return round(max(0.7, base + rnd.uniform(-0.25, 0.45)), 2)


def silence(tmp, d, cache):
    d = round(d, 2)
    if d not in cache:
        f = f'{tmp}/sil{len(cache):03d}.wav'
        run('ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(d), '-c:a', 'pcm_s16le', f)
        cache[d] = f
    return cache[d]


TRIM = ('silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,areverse,'
        'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.08,areverse')


async def build(e, out, voice=None, rate=None, pitch=None, pacing=None):
    pacing = pacing or PACING
    paras = [' '.join(p.split()) for p in e['readAloud'].split('\n\n') if p.strip()]
    tmp = tempfile.mkdtemp()
    try:
        parts = []
        if pacing == 'v1':
            sil = f'{tmp}/sil.mp3'
            run('ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(PAUSE),
                '-c:a', 'libmp3lame', '-b:a', '48k', sil)
            for i, p in enumerate(paras):
                f = f'{tmp}/p{i:03d}.mp3'
                await speak(p, f, voice, rate, pitch)
                parts += [f, sil]
        else:
            rnd = random.Random(e.get('date', ''))
            items = []
            for p in paras:
                ss = sentences(p)
                for j, x in enumerate(ss):
                    items.append((x, pause_after(x, j == len(ss) - 1, rnd)))
            sem = asyncio.Semaphore(4)

            async def one(i, x):
                async with sem:
                    await speak(x, f'{tmp}/s{i:04d}.mp3', voice, rate, pitch)
                run('ffmpeg', '-loglevel', 'error', '-i', f'{tmp}/s{i:04d}.mp3', '-af', TRIM, '-ac', '1', '-ar', '24000',
                    '-c:a', 'pcm_s16le', f'{tmp}/s{i:04d}.wav')

            await asyncio.gather(*(one(i, x) for i, (x, _) in enumerate(items)))
            cache = {}
            parts.append(silence(tmp, 0.6, cache))
            for i, (_, d) in enumerate(items):
                parts += [f'{tmp}/s{i:04d}.wav', silence(tmp, d if i < len(items) - 1 else 1.5, cache)]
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
        h = text_hash(e)
        v = voice_of(e)
        a = e.get('audio') or {}
        local = f"audio/{e['date']}.mp3"
        if a.get('hash') == h and (str(a.get('url', '')).startswith('https://') or os.path.exists(local)):
            continue
        print('음성 만들기', e['date'], flush=True)
        try:
            asyncio.run(build(e, local + '.part.mp3', v['voice'], v['rate'], v['pitch']))
            os.replace(local + '.part.mp3', local)
        except Exception as err:
            print('실패', e['date'], err, file=sys.stderr)
            failed.append(f"{e['date']}: {err}")
            if os.path.exists(local + '.part.mp3'):
                os.remove(local + '.part.mp3')
            continue
        e['audio'] = {'url': local, 'seconds': seconds(local), 'bytes': os.path.getsize(local), 'voice': v['voice'], 'hash': h}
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


if __name__ == '__main__':
    main()
