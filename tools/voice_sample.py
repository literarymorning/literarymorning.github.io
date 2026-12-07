# 공간으로 읽는 소설: 목소리·쉼 견본을 만든다(.github/workflows/voice-sample.yml, 수동 실행). 결과는 samples/ 에 두고 작업 결과물(artifact)로 올린다.
# 환경 변수 CONFIGS(JSON 목록: name, voice, rate, pitch, pacing), DATE(글 날짜), PARAS(앞에서 몇 문단), TEXT(주면 글 대신 이 원고를 읽음).
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import essay_audio as A

DEFAULT = [
    {'name': 'A-sunhi-v1', 'voice': 'ko-KR-SunHiNeural', 'pacing': 'v1'},
    {'name': 'B-sunhi-v2', 'voice': 'ko-KR-SunHiNeural', 'pacing': 'v2'},
    {'name': 'C-injoon-v2', 'voice': 'ko-KR-InJoonNeural', 'pacing': 'v2'},
    {'name': 'D-hyunsu-v2', 'voice': 'ko-KR-HyunsuMultilingualNeural', 'pacing': 'v2'},
]
cfgs = json.loads(os.environ.get('CONFIGS') or 'null') or DEFAULT
date = os.environ.get('DATE') or '2026-12-07'
n = int(os.environ.get('PARAS') or 6)
e = json.load(open(f'essays/{date}.json', encoding='utf-8'))
e = dict(e, readAloud=os.environ.get('TEXT') or '\n\n'.join(e['readAloud'].split('\n\n')[:n]))
os.makedirs('samples', exist_ok=True)
for c in cfgs:
    out = f"samples/{c['name']}.mp3"
    try:
        asyncio.run(A.build(e, out, c.get('voice'), c.get('rate'), c.get('pitch'), c.get('pacing')))
        print('견본', out, A.seconds(out), '초', flush=True)
    except Exception as err:
        print('실패', c['name'], err, flush=True)
