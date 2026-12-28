# 공간으로 읽는 소설(essays/*.json)과 이 작가가 궁금하다(authors/*.json)의 낭독용 원고(readAloud)로 mp3를 만든다. GitHub Actions(.github/workflows/essay-audio.yml)에서 실행한다.
# - 목소리 1순위: 구글 제미나이 음성 합성(2026-12-21 운영자가 "제미나이가 자연스럽다"며 바꿈). 저장소 비밀값 GEMINI_API_KEY가 있을 때만 쓴다.
#   RADIODIO와 다른 프로젝트의 키라 한도가 따로다(무료: 1분 3번, 하루 10번, 한국 시간 오후 5시 무렵 초기화).
#   원고를 문단 경계에서 GEMINI_CHUNK자 안팎으로 나눠(한 편 약 6천 자 → 3번) 읽히고 이어 붙인다.
#   목소리는 글의 narrator(소설 화자의 성별)에 따라 GEMINI_VOICES에서 고른다.
# - 제미나이를 쓸 수 없으면(키 없음, 하루 한도 다 씀, 오류) 예전처럼 edge-tts(마이크로소프트 음성)로 만들어 글에 소리가 빠지지 않게 하고,
#   나중 실행에서 제미나이로 바꾼다.
# - 실행 방식(TTS_MODE): 'new'(글이 올라올 때) — 음성이 없거나 원고가 바뀐 글만 만든다.
#   'all'(매일 한도 초기화 직후·수동 실행) — 그다음 edge 목소리로 남아 있는 지난 글을 오래된 것부터(1회부터, 2026-12-23 운영자 요청) 제미나이로 바꾼다.
#   한 편을 다 만들 횟수가 안 남아도 남은 만큼 조각을 만들어 보관해 두고 다음 실행에서 잇는다.
#   다음 날 아침이 새 글 날(토요일)이면 그 몫(RESERVE번)을 남기고 쓴다(backfill_budget).
# - 만든 조각(wav)은 TTS_CACHE에 두어(워크플로가 actions/cache로 다음 실행에 넘김) 한도에 걸려 멈춘 글도 이어 만든다.
# - 만든 파일은 audio/YYYY-MM-DD.mp3(작가론은 audio/author-YYYY-MM-DD.mp3) 에 두고(사이트가 audio/mpeg로 내보내 휴대폰에서 바로 재생됨), 글 파일에 audio 정보를 적는다.
# - 사이트 용량(1GB)을 넘지 않게 최근 KEEP편만 audio/에 두고, 그보다 오래된 파일은 저장소 릴리스(audio-archive)로 옮긴다.
# - 원고나 설정이 바뀌면(hash가 달라지면) 다시 만든다. 실패한 글은 건너뛰고 /tmp/audio_failed 에 적는다(한도에 걸린 것은 실패로 치지 않음).
# - tools/voice_sample.py 가 이 파일의 build()·build_gemini()로 목소리 견본을 만든다.
import asyncio, base64, glob, hashlib, json, math, os, random, re, shutil, subprocess, sys, tempfile, time
import urllib.error, urllib.request

# ---------- edge-tts (대신 쓰는 목소리) ----------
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
KEEP = 45            # audio/에 남겨 둘 최근 편수(주 2회면 다섯 달 남짓, 300MB 안팎)
TAG = 'audio-archive'
REPO = os.environ.get('GITHUB_REPOSITORY', 'literarymorning/literarymorning.github.io')

# ---------- 제미나이 ----------
GEMINI_KEY = os.environ.get('GEMINI_API_KEY', '').strip()
GEMINI_BASE = os.environ.get('GEMINI_BASE', 'https://generativelanguage.googleapis.com/v1beta').rstrip('/')
GEMINI_MODELS = ['gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts']
GEMINI_VOICES = {'남성': 'Charon', '여성': 'Sulafat'}
GEMINI_STYLE = ('A Korean literary critic reading a short essay about a novel aloud on an evening radio program, for one attentive listener. '
                '{voice}. Unhurried, measured pace: a short breath at each comma, a clear pause after each sentence, '
                'and a longer pause between paragraphs. Sincere and quietly thoughtful, with no exaggerated emphasis; '
                'never theatrical or announcer-like. Read every word exactly as written.')
GEMINI_TONE = {'남성': 'Low, calm and even male voice', '여성': 'Low, calm and warm female voice'}
GEMINI_CHUNK = 2200          # 한 번에 읽힐 글자 수 기준(약 7분 분량. 한 번에 받을 수 있는 소리는 10분 남짓)
GEMINI_MAX = 2600            # 한 조각의 최대 글자 수(문단 끝에서 나누다 보면 기준을 조금 넘을 수 있음)
GEMINI_GAP = float(os.environ.get('GEMINI_GAP', '21'))   # 1분에 3번 → 21초씩 띄움
GEMINI_BITRATE = '48k'
CHUNK_GAP = 1.4              # 조각 사이 쉼(초). 조각은 늘 문단 끝에서 나뉜다
DAILY = int(os.environ.get('GEMINI_DAILY', '10'))         # 하루 무료 한도
RESERVE = 4                  # 새 글이 올라올 아침 몫으로 남겨 둘 요청 수(한 편 3번 + 다시 만들기 1번)
ESSAY_DAYS = {5, 6}          # 토요일(공간)·일요일(작가론) 아침에 새 글(월=0)
CACHE = os.environ.get('TTS_CACHE', '.tts-cache')
MODE = os.environ.get('TTS_MODE', 'all')

# ---------- 시그널 음악 ----------
# 낭독 앞뒤에 붙이는 여는·닫는 음악. 완성된 mp3에 섞으므로 목소리를 다시 만들지 않는다(제미나이 한도와 상관없음).
# 글 파일의 audio.signal이 없는 음성에만 한 번 붙인다. 이미 붙은 파일에는 다시 붙이지 않으므로, 음악을 바꾸면 그 뒤에 만든 음성부터 바뀐다.
SIGNAL = 'v1'
SIGNAL_OPEN = 'tools/signal/space-open.mp3'
SIGNAL_CLOSE = 'tools/signal/space-close.mp3'
SIGNAL_LEAD = 4.2            # 여는 음악이 끝나기 몇 초 전에 낭독 파일이 시작할지(잦아드는 음악 위로 목소리가 들어온다. 파일 앞 0.6초는 쉼)
SIGNAL_UNDER = 3.0           # 닫는 음악이 마지막 말 밑에서 떠오르기 시작하는 때(말이 끝나기 몇 초 전)

failed = []


class QuotaDay(Exception):
    """오늘 제미나이 무료 한도를 다 씀"""


class KeyBad(Exception):
    """키가 맞지 않거나 이 키로는 음성을 쓸 수 없음"""


class GeminiFail(Exception):
    pass


class BadAudio(Exception):
    pass


def voice_of(e):
    return VOICES.get(e.get('narrator')) or VOICES[DEFAULT_NARRATOR]


def is_author(e):
    return 'writer' in e


def local_of(e):
    return f"audio/{'author-' if is_author(e) else ''}{e['date']}.mp3"


def corner_of(e):
    return '이 작가가 궁금하다' if is_author(e) else '공간으로 읽는 소설'


def narrator_of(e):
    return e.get('narrator') if e.get('narrator') in GEMINI_VOICES else DEFAULT_NARRATOR


def gemini_voice_of(e):
    return GEMINI_VOICES[narrator_of(e)]


def gemini_style_of(e):
    style = GEMINI_STYLE.format(voice=GEMINI_TONE[narrator_of(e)])
    return style.replace('a short essay about a novel aloud', "a short essay about a novelist's work aloud") if is_author(e) else style


def text_hash(e):
    v = voice_of(e)
    key = f"{v['voice']}|{v['rate']}|{v['pitch']}|{PACING}|{BITRATE}"
    return hashlib.sha1(f"{key}\n{e['readAloud']}".encode()).hexdigest()[:16]


def gemini_hash(e):
    key = f"gemini|{GEMINI_MODELS[0]}|{gemini_voice_of(e)}|{gemini_style_of(e)}|{GEMINI_CHUNK}|{CHUNK_GAP}|{GEMINI_BITRATE}"
    return hashlib.sha1(f"{key}\n{e['readAloud']}".encode()).hexdigest()[:16]


def run(*a):
    subprocess.run(a, check=True)


async def speak(text, path, voice=None, rate=None, pitch=None):
    import edge_tts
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


def paras_of(e):
    return [' '.join(p.split()) for p in e['readAloud'].split('\n\n') if p.strip()]


def encode(e, parts, tmp, out, bitrate, af=None):
    with open(f'{tmp}/list.txt', 'w') as fh:
        for f in parts:
            fh.write(f"file '{f}'\n")
    title = f"{corner_of(e)} 제{e.get('no')}회 — {e.get('title', '')}"
    run('ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/list.txt',
        *(['-af', af] if af else []),
        '-ac', '1', '-ar', '24000', '-c:a', 'libmp3lame', '-b:a', bitrate,
        '-metadata', f'title={title}', '-metadata', 'artist=The Literary Morning',
        '-metadata', f'album={corner_of(e)}', '-metadata', f"date={e['date'][:4]}", out)


async def build(e, out, voice=None, rate=None, pitch=None, pacing=None):
    pacing = pacing or PACING
    paras = paras_of(e)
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
        encode(e, parts, tmp, out, BITRATE)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------- 제미나이 ----------

def chunks_of(paras, limit=GEMINI_CHUNK, hard=None):
    """문단을 고르게 묶는다(조각은 늘 문단 끝에서 나뉨). 조각 수는 전체/limit 올림, 나누는 자리는 전체를 그 수로 고르게 가른 자리에
    가장 가까운 문단 끝. 그렇게 나눈 조각이 hard자를 넘으면 조각 수를 하나 늘린다. 한 문단이 limit보다 길면 문장에서 나눈다."""
    hard = hard or max(limit, GEMINI_MAX if limit == GEMINI_CHUNK else limit)
    units = []
    for p in paras:
        if len(p) <= limit:
            units.append(p)
            continue
        cur = ''
        for s in sentences(p):
            if cur and len(cur) + 1 + len(s) > limit:
                units.append(cur)
                cur = s
            else:
                cur = f'{cur} {s}' if cur else s
        if cur:
            units.append(cur)
    if not units:
        return []
    cum = [0]
    for u in units:
        cum.append(cum[-1] + len(u) + 2)
    total = cum[-1] - 2
    for n in range(max(1, math.ceil(total / limit)), len(units) + 1):
        cuts, prev = [], 0
        for k in range(1, n):
            want = total * k / n
            lo, hi = prev + 1, len(units) - (n - k)
            if lo > hi:
                break
            i = min(range(lo, hi + 1), key=lambda j: abs(cum[j] - want))
            cuts.append(i)
            prev = i
        if len(cuts) != n - 1:
            continue
        bounds = [0] + cuts + [len(units)]
        out = ['\n\n'.join(units[bounds[t]:bounds[t + 1]]) for t in range(n)]
        if all(len(c) <= hard for c in out):
            return out
    return units


def split_half(text):
    """잘못 읽힌 조각을 둘로 나눈다(문단, 없으면 문장 경계)."""
    ps = text.split('\n\n')
    if len(ps) >= 2:
        sizes = [len(p) for p in ps]
        acc, best, bi = 0, None, 1
        for i in range(1, len(ps)):
            acc += sizes[i - 1]
            d = abs(acc - (sum(sizes) - acc))
            if best is None or d < best:
                best, bi = d, i
        return ['\n\n'.join(ps[:bi]), '\n\n'.join(ps[bi:])]
    ss = sentences(text)
    if len(ss) >= 2:
        h = len(ss) // 2
        return [' '.join(ss[:h]), ' '.join(ss[h:])]
    return None


def syllables(t):
    return len(re.findall(r'[가-힣0-9]', t))


class Gemini:
    def __init__(self, key):
        self.key = key
        self.model_i = 0
        self.variant = 0
        self.last = 0.0
        self.requests = 0       # 이번 실행에서 한도에 잡힌(소리를 받은) 요청 수
        self.out_for_day = False
        self.cap = None         # 이번 실행에서 더 쓰지 않을 요청 수(지난 글 바꾸기)

    def _wait(self):
        d = self.last + GEMINI_GAP - time.time()
        if d > 0:
            time.sleep(d)
        self.last = time.time()

    def _body(self, text, voice, style):
        if self.variant == 0:
            vc = {'voice': voice}
        else:
            vc = {'prebuiltVoiceConfig': {'voiceName': voice}}
        if self.variant < 2:
            part = {'text': text, 'speechMetadata': {'style': style}}
        else:   # 마지막 방법: 지시를 글 앞에 붙인다
            part = {'text': f'Read the following Korean text aloud. Style: {style}\n\n{text}'}
        return {'contents': [{'role': 'user', 'parts': [part]}],
                'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': vc}}}

    def _post(self, text, voice, style):
        model = GEMINI_MODELS[self.model_i]
        req = urllib.request.Request(f'{GEMINI_BASE}/models/{model}:generateContent',
                                     data=json.dumps(self._body(text, voice, style)).encode(),
                                     headers={'Content-Type': 'application/json', 'x-goog-api-key': self.key}, method='POST')
        self._wait()
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return 200, r.read()
        except urllib.error.HTTPError as err:
            return err.code, err.read()

    def say(self, text, voice, style):
        """한 조각을 읽혀 (wav 바이트, finishReason)을 돌려준다."""
        if self.cap is not None and self.requests >= self.cap:
            raise QuotaDay("이번 실행에 쓰기로 한 횟수를 다 씀")
        net = 0
        minute = 0
        while True:
            try:
                code, raw = self._post(text, voice, style)
            except (urllib.error.URLError, TimeoutError, OSError) as err:
                net += 1
                if net > 3:
                    raise GeminiFail(f'제미나이에 연결하지 못함: {err}')
                time.sleep(20 * net)
                continue
            body = raw.decode('utf-8', 'replace')
            try:
                j = json.loads(body)
            except ValueError:
                j = {}
            if code == 200:
                self.requests += 1
                cand = (j.get('candidates') or [{}])[0]
                ps = (cand.get('content') or {}).get('parts') or []
                part = next((p for p in ps if p.get('inlineData') or p.get('inline_data')), None)
                if not part:
                    raise BadAudio(f"소리 없는 답({cand.get('finishReason')})")
                d = part.get('inlineData') or part.get('inline_data')
                mime = (d.get('mimeType') or d.get('mime_type') or '').lower()
                data = base64.b64decode(d.get('data') or '')
                if not data[:4] == b'RIFF':
                    m = re.search(r'rate=(\d+)', mime)
                    data = wav_of(data, int(m.group(1)) if m else 24000)
                return data, cand.get('finishReason')
            msg = ((j.get('error') or {}).get('message') or body)[:300]
            if code == 429:
                # 어느 한도인지(하루·1분, 요청·토큰)와 그 값을 기록에 남긴다
                lim = re.findall(r'"(quotaId|quotaValue|quotaMetric|model|retryDelay)":\s*"([^"]+)"', body)
                print('  429 한도:', ' · '.join(f'{k}={v}' for k, v in lim) or body[:600].replace('\n', ' '), flush=True)
                if re.search(r'per.?day|PerDay|daily', body, re.I):
                    self.out_for_day = True
                    raise QuotaDay(msg)
                minute += 1
                if minute > 4:
                    raise GeminiFail(f'1분 한도가 풀리지 않음: {msg}')
                m = re.search(r'"retryDelay":\s*"(\d+)', body)
                time.sleep(max(int(m.group(1)) + 2 if m else 30, 20))
                continue
            if code == 403 or (code == 400 and re.search(r'api key|API_KEY', msg, re.I)):
                raise KeyBad(msg)
            if code == 404 and self.model_i < len(GEMINI_MODELS) - 1:
                print('모델 없음, 다음 모델로:', GEMINI_MODELS[self.model_i], flush=True)
                self.model_i += 1
                continue
            if code == 400 and self.variant < 2:
                print(f'요청 형식 {self.variant}을(를) 받지 않음, 다음 형식으로: {msg[:120]}', flush=True)
                self.variant += 1
                continue
            if code >= 500:
                net += 1
                if net > 3:
                    raise GeminiFail(f'제미나이 서버 오류 {code}: {msg}')
                time.sleep(20 * net)
                continue
            raise GeminiFail(f'제미나이 오류 {code}: {msg}')


def wav_of(pcm, rate):
    import struct
    return (b'RIFF' + struct.pack('<I', 36 + len(pcm)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, rate, rate * 2, 2, 16)
            + b'data' + struct.pack('<I', len(pcm)) + pcm)


def wav_seconds(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def chunk_key(text, voice, style):
    return hashlib.sha1(f'{GEMINI_MODELS[0]}|{voice}|{style}\n{text}'.encode()).hexdigest()[:20]


def plausible(text, secs):
    """글자 수에 비해 소리가 너무 짧으면(잘림) 또는 너무 길면(되풀이·긴 침묵) 다시 만든다."""
    n = syllables(text)
    if n < 20:
        return secs > 0.3
    rate = n / max(secs, 0.01)
    return 2.0 <= rate <= 11.0


def gemini_piece(g, text, voice, style, used, depth=0):
    """조각 하나를 wav 파일들로(잘리면 둘로 나눠) 만든다. 이미 만든 조각은 보관함에서 꺼낸다."""
    os.makedirs(CACHE, exist_ok=True)
    k = chunk_key(text, voice, style)
    path = f'{CACHE}/{k}.wav'
    if os.path.exists(path) and os.path.getsize(path) > 44:
        used.append(path)
        return [path]
    try:
        data, finish = g.say(text, voice, style)
        tmp = path + '.part.wav'
        with open(tmp, 'wb') as fh:
            fh.write(data)
        secs = wav_seconds(tmp)
        if finish not in (None, 'STOP', 'FINISH_REASON_UNSPECIFIED') or not plausible(text, secs):
            os.remove(tmp)
            raise BadAudio(f'{finish}, {syllables(text)}자에 {secs:.0f}초')
        os.replace(tmp, path)
        used.append(path)
        return [path]
    except BadAudio as err:
        halves = split_half(text) if depth < 2 else None
        print(f'  조각을 다시 만듦({err})' + (', 둘로 나눔' if halves else ''), flush=True)
        if not halves:
            if depth >= 3:
                raise GeminiFail(f'이 대목을 제대로 읽지 못함: {err}')
            return gemini_piece(g, text, voice, style, used, depth + 1)
        out = []
        for h in halves:
            out += gemini_piece(g, h, voice, style, used, depth + 1)
        return out


def gemini_need(e):
    """아직 보관함에 없는 조각 수(= 필요한 요청 수 어림)."""
    voice, style = gemini_voice_of(e), gemini_style_of(e)
    return sum(1 for c in chunks_of(paras_of(e)) if not os.path.exists(f'{CACHE}/{chunk_key(c, voice, style)}.wav'))


def build_gemini(g, e, out, voice=None):
    voice = voice or gemini_voice_of(e)
    style = gemini_style_of(e)
    chunks = chunks_of(paras_of(e))
    tmp = tempfile.mkdtemp()
    used = []
    try:
        cache = {}
        parts = [silence(tmp, 0.6, cache)]
        for ci, c in enumerate(chunks):
            print(f'  조각 {ci + 1}/{len(chunks)} ({len(c)}자)', flush=True)
            for j, w in enumerate(gemini_piece(g, c, voice, style, used)):
                t = f'{tmp}/c{ci:02d}_{j:02d}.wav'
                run('ffmpeg', '-loglevel', 'error', '-i', w, '-af', TRIM, '-ac', '1', '-ar', '24000', '-c:a', 'pcm_s16le', t)
                if len(parts) > 1:
                    parts.append(silence(tmp, CHUNK_GAP if j == 0 else 0.9, cache))
                parts.append(t)
        parts.append(silence(tmp, 1.5, cache))
        encode(e, parts, tmp, out, GEMINI_BITRATE, af='loudnorm=I=-18:TP=-1.5:LRA=11')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return used


# ---------- 공통 ----------

def seconds(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', path],
                       capture_output=True, text=True, check=True)
    return round(float(r.stdout.strip()))


def save(p, e):
    with open(p, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(e, ensure_ascii=False, indent=1 if is_author(e) else None))


def has_file(e):
    a = e.get('audio') or {}
    return str(a.get('url', '')).startswith('https://') or os.path.exists(local_of(e))


def add_signal(local):
    """낭독 mp3의 앞뒤에 시그널 음악을 섞는다. 실패하면 원래 파일을 그대로 둔다."""
    out = local + '.sig.mp3'
    try:
        start = wav_seconds(SIGNAL_OPEN) - SIGNAL_LEAD
        n = wav_seconds(local)
        if start <= 0 or n <= 0 or wav_seconds(SIGNAL_CLOSE) <= 0:
            raise RuntimeError('소리 길이를 읽지 못함')
        a, b = round(start * 1000), round((start + n - 1.5 - SIGNAL_UNDER) * 1000)   # 낭독 끝 1.5초는 쉼
        fmt = 'aresample=24000,aformat=sample_fmts=fltp:channel_layouts=mono'
        run('ffmpeg', '-loglevel', 'error', '-y', '-i', local, '-i', SIGNAL_OPEN, '-i', SIGNAL_CLOSE, '-filter_complex',
            f'[0:a]{fmt},adelay={a}[v];[1:a]{fmt}[o];[2:a]{fmt},adelay={b}[c];'
            '[v][o][c]amix=inputs=3:duration=longest:normalize=0,alimiter=limit=0.95:level=0[m]',
            '-map', '[m]', '-map_metadata', '0', '-ac', '1', '-ar', '24000', '-c:a', 'libmp3lame', '-b:a', GEMINI_BITRATE, out)
        os.replace(out, local)
        return True
    except Exception as err:
        print('  시그널을 붙이지 못함', local, err, file=sys.stderr, flush=True)
        failed.append(f'{local} 시그널: {str(err)[:200]}')
        return False
    finally:
        if os.path.exists(out):
            os.remove(out)


def signal_past(items):
    """시그널이 없는 지난 음성(audio/에 있는 것)에 붙인다."""
    for p, e in items:
        a = e.get('audio') or {}
        local = local_of(e)
        if a.get('url') != local or a.get('signal') or not os.path.exists(local):
            continue
        if add_signal(local):
            a.update(seconds=seconds(local), bytes=os.path.getsize(local), signal=SIGNAL)
            save(p, e)
            print('시그널', local, a['seconds'], '초', flush=True)


def set_audio(p, e, local, engine, voice, h):
    sig = add_signal(local)
    e['audio'] = {'url': local, 'seconds': seconds(local), 'bytes': os.path.getsize(local), 'engine': engine, 'voice': voice, 'hash': h}
    if sig:
        e['audio']['signal'] = SIGNAL
    save(p, e)
    print('완료', local, engine, voice, e['audio']['seconds'], '초', e['audio']['bytes'], 'B', flush=True)


def try_gemini(g, p, e, local):
    print('제미나이로 만들기', e['date'], gemini_voice_of(e), flush=True)
    try:
        used = build_gemini(g, e, local + '.part.mp3')
        os.replace(local + '.part.mp3', local)
    except QuotaDay as err:
        print('  오늘 제미나이 한도를 다 씀 — 나중 실행에서 이어 만든다:', str(err)[:160], flush=True)
        return False
    except KeyBad as err:
        print('  제미나이 키 문제:', err, file=sys.stderr, flush=True)
        failed.append(f'제미나이 키를 쓸 수 없음(저장소 Settings → Secrets의 GEMINI_API_KEY 확인): {str(err)[:160]}')
        g.out_for_day = True
        return False
    except Exception as err:
        print('  제미나이 실패', e['date'], err, file=sys.stderr, flush=True)
        failed.append(f"{e['date']} 제미나이: {str(err)[:200]}")
        return False
    finally:
        if os.path.exists(local + '.part.mp3'):
            os.remove(local + '.part.mp3')
    for f in used:   # 다 만든 글의 조각은 보관함에서 지운다
        if os.path.exists(f):
            os.remove(f)
    set_audio(p, e, local, 'gemini', gemini_voice_of(e), gemini_hash(e))
    return True


def try_edge(p, e, local):
    v = voice_of(e)
    print('edge-tts로 만들기', e['date'], v['voice'], flush=True)
    try:
        asyncio.run(build(e, local + '.part.mp3', v['voice'], v['rate'], v['pitch']))
        os.replace(local + '.part.mp3', local)
    except Exception as err:
        print('실패', e['date'], err, file=sys.stderr)
        failed.append(f"{e['date']}: {err}")
        if os.path.exists(local + '.part.mp3'):
            os.remove(local + '.part.mp3')
        return False
    set_audio(p, e, local, 'edge', v['voice'], text_hash(e))
    return True


def prune_cache(days=21):
    if not os.path.isdir(CACHE):
        return
    cut = time.time() - days * 86400
    for f in glob.glob(f'{CACHE}/*'):
        if os.path.getmtime(f) < cut or f.endswith('.part.wav'):
            os.remove(f)


def backfill_budget(now=None):
    """지난 글 바꾸기에 쓸 요청 수. 한도는 한국 시간 오후 4~5시에 초기화되므로, 그 뒤부터 다음 날 아침까지는 같은 한도를 쓴다.
    그 사이에 새 글 아침이 끼면 RESERVE번을 남긴다."""
    if os.environ.get('BACKFILL'):
        return int(os.environ['BACKFILL'])
    import datetime
    kst = (now or datetime.datetime.now(datetime.timezone.utc)) + datetime.timedelta(hours=9)
    if kst.hour >= 16:
        essay_morning = (kst + datetime.timedelta(days=1)).weekday() in ESSAY_DAYS
    else:
        essay_morning = kst.weekday() in ESSAY_DAYS and kst.hour < 11
    return DAILY - RESERVE if essay_morning else DAILY


def main():
    os.makedirs('audio', exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    g = Gemini(GEMINI_KEY) if GEMINI_KEY else None
    if not g:
        print('GEMINI_API_KEY가 없어 edge-tts로만 만든다', flush=True)
    items = []
    for p in sorted(glob.glob('essays/*.json') + glob.glob('authors/*.json'), key=os.path.basename, reverse=True):   # 최근 글부터
        e = json.load(open(p, encoding='utf-8'))
        if e.get('readAloud'):
            items.append((p, e))

    # 1) 음성이 없거나 원고·설정이 바뀐 글: 제미나이를 먼저, 안 되면 edge
    later = []
    for p, e in items:
        a = e.get('audio') or {}
        local = local_of(e)
        ok_g = g and a.get('hash') == gemini_hash(e) and has_file(e)
        ok_e = a.get('hash') == text_hash(e) and has_file(e)
        if ok_g or (not g and ok_e):
            continue
        if ok_e:            # edge 목소리로 남아 있는 지난 글 → 2)에서
            later.append((p, e))
            continue
        if g and not g.out_for_day and try_gemini(g, p, e, local):
            continue
        try_edge(p, e, local)

    # 2) 지난 글을 제미나이로 바꾸기('all' 실행에서만, 오래된 글부터, 정한 횟수까지. 다 못 만든 글은 조각을 보관해 다음 실행에서 잇는다)
    if g and MODE == 'all' and later:
        start = g.requests
        budget = backfill_budget()
        print(f'지난 글 바꾸기: 이번에 {budget}번까지', flush=True)
        g.cap = start + budget
        for p, e in sorted(later, key=lambda x: x[1]['date']):
            if g.out_for_day or (g.requests >= g.cap and gemini_need(e)):
                break
            try_gemini(g, p, e, local_of(e))
        g.cap = None
        print(f'지난 글 바꾸기에 {g.requests - start}번 씀', flush=True)
        left = sum(1 for _, e in items if (e.get('audio') or {}).get('engine') != 'gemini')
        print(f'edge 목소리로 남은 글: {left}편', flush=True)
    prune_cache()
    signal_past(items)

    # 오래된 음성은 릴리스로 옮긴다
    old = sorted(glob.glob('audio/*.mp3'), key=lambda f: f[-14:], reverse=True)[KEEP:]
    if old:
        if subprocess.run(['gh', 'release', 'view', TAG], capture_output=True).returncode != 0:
            run('gh', 'release', 'create', TAG, '--title', '공간으로 읽는 소설 음성 보관',
                '--notes', '석 달이 지난 공간으로 읽는 소설 낭독 mp3를 보관한다.')
        for f in old:
            name = os.path.basename(f)
            run('gh', 'release', 'upload', TAG, f, '--clobber')
            p = f'authors/{name[7:-4]}.json' if name.startswith('author-') else f'essays/{name[:-4]}.json'
            if os.path.exists(p):
                e = json.load(open(p, encoding='utf-8'))
                if e.get('audio'):
                    e['audio']['url'] = f'https://github.com/{REPO}/releases/download/{TAG}/{name}'
                    save(p, e)
            os.remove(f)
            print('보관', name, flush=True)

    if g:
        print(f'제미나이 요청 {g.requests}번', flush=True)
    if failed:
        open('/tmp/audio_failed', 'w').write('\n'.join(failed) + '\n')


if __name__ == '__main__':
    main()
