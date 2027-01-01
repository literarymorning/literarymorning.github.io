# The Literary Morning (문학 조간)

평일에는 소설 한 편을 읽는 Night와 영화·미술·음악·건축·스포츠 등을 읽는 Drive를, 화·금 아침에는 문학 소식 브리핑을 싣는다. 토요일 아침에는 비평 꼭지 ‘공간으로 읽는 소설’을, 일요일 아침에는 요청이 있을 때 작가론 ‘이 작가가 궁금하다’를 싣는다.
소식은 요일로 나눈다(2027-01-05부터): 화요일은 공모·마감, 지원금·레지던시, 이슈, 금요일은 쓰는 사람, 신간·서점가, 칼럼·서평, 해외 문학. 특집과 당선·결과는 두 날 모두.

- `index.html` 페이지
- `index.json` 모든 호의 목록(최신 호가 맨 앞)
- `issues/YYYY-MM.json` 한 달치 호를 날짜별로 묶은 파일
- `requests.json` ‘이 작가가 궁금하다’(일요일 작가론, 초기 1~5회는 호 안의 특집) 요청 대기열과 특집 요청 대기열
- `craft-log.json` 금요일 ‘쓰는 사람’ 꼭지(창작 에세이·인터뷰)의 출처 목록과 소개한 글 기록
- `essays.json` ‘공간으로 읽는 소설’ 목록과 독자 요청, `essays/YYYY-MM-DD.json` 글 전문(본문·핵심 논점·낭독용 원고·참고문헌), `audio/` 낭독 mp3(작가론은 `author-날짜.mp3`)

- `topics.json` 작가가 준 소재(Night·Drive에서 차례보다 먼저 쓴다). 받아서 나누는 법은 `tools/topics-guide.md`
- `nights.json`·`drives.json` Night·Drive 목록, `nights/`·`drives/` 글 전문, `nights/plans/` 장편 주간의 설계도, `prepared/` 미리 써 둔 원고
- `covers.json`·`covers/` 표지 그림

## Night·Drive (2027-01-04부터)

평일마다 원고 하나가 이 사이트의 글이 되고 라디오 앱 RADIODIO의 방송이 된다. Night는 소설 한 편(내 서재, 문장웹진, 해외 단편, 구텐베르크, 신춘문예), Drive는 영화·미술·건축·만화·애니메이션·음악·스포츠·사건사고 가운데 하나. 회마다 물음 하나와 발견 다섯. 장편은 네 주에 한 번, 월~금 다섯 회로 읽는다. 지침은 `tools/reading-guide.md`, 오늘 쓸 것은 `tools/reading_brief.py`, 발행은 `tools/reading_publish.py`(라디오 저장소의 `episodes/`까지 함께 만든다).
목소리는 라디오 저장소의 Actions가 한 번만 만들고, 이곳의 `.github/workflows/reading-audio.yml`(`tools/reading_audio.py`)이 그것을 받아 mp3 하나로 이어 `readings-audio` 가지에 둔다. 40일이 지나면 릴리스 `readings-audio-archive`로 옮긴다.

## 표지 그림

글마다 그림 한 장을 깔고 제호와 회차만 얹는다. **글마다 다른 그림이고, 한 번 쓴 그림은 다시 쓰지 않는다.** 글을 쓸 때 고른 그림은 그 글의 파일에 `cover`로 남고(조간은 호 안에), `.github/workflows/covers.yml`(`tools/cover_fetch.py`)이 위키미디어 커먼즈에서 받아 두 크기로 줄이고 제호의 색(그림에서 가장 밝은 빛)과 아래쪽 어둠을 뽑아 `covers.json`에 적는다. 고르지 않은 글에는 `covers-stock.json`의 여분이 차례로 걸린다. 저작권이 끝났거나 CC0인 것만 받는다. 고르는 법은 `tools/cover-guide.md`, 쓴 그림과 여분은 `tools/covers.py`.

## 지면

머리말의 차례는 Morning, Stories, Culture, Spaces, Authors(운영자 결정 2027-01-01). Stories는 라디오의 Night, Culture는 Drive와 같은 원고이고, 파일 이름·주소·도구에서는 night·drive를 그대로 쓴다. 지면의 빛깔(바탕, 글자, 단추)은 그날의 표지에서 온다(`index.html`의 `tint`, 명암비 4.6 이상으로 맞춘다). Morning은 찾아보는 지면이라 상자와 표를 쓰고, 나머지 넷은 읽는 지면이라 상자 없이 표지를 조각내어 부분 사이에 둔다(`renderEssay`, `body.rd`). 표지가 아직 없는 글은 요일 빛깔로 나온다. 표지 바로 밑에는 그림의 출처만 작게 적는다. 발행 날짜는 지난 호 목록에만 나온다(운영자 결정 2027-01-01).

## 공간으로 읽는 소설

토요일 아침에 소설 한 편의 공간 구조를 장소와 함께 분석하는 비평을 싣는다(계절과 날씨는 작품 안에서 의미가 있을 때만, 건축의 눈으로 보는 것은 원문이 허락할 때만). 장편은 두 부로 나누어 두 주에 걸쳐 싣고, 단편 두 편과 번갈아 간다. 한국 작품은 웹에서는 저작권이 끝난 근대·고전 작품만 고르고(문장웹진·신춘문예 같은 웹 공개 현대 단편은 Night가 다루므로 제외), 소장 전자책 서재에 있는 한국 작품은 현대 작품도 다룬다. 해외는 고전과 현대 작품을 모두 다룬다. 집필 지침은 `tools/essay-guide.md`, 발행 도구는 `tools/essay_brief.py`와 `tools/essay_publish.py`. 분석 대상 작품의 원문이나 신뢰할 수 있는 판본을 직접 열어 확인한 뒤에만 쓴다. 판본은 공개 원문 외에 운영자가 구글 드라이브로 보기 공유한 소장 전자책(정식 출간본)도 쓰며, `tools/epub_text.py`로 본문을 뽑아 읽는다. 전자책 파일과 뽑은 본문은 저장소에 넣지 않는다. 글이 올라오면 GitHub Actions(`.github/workflows/essay-audio.yml`, `tools/essay_audio.py`)가 낭독용 원고로 mp3를 만들어 `audio/YYYY-MM-DD.mp3`에 올리고, 페이지에 재생기가 실린다. 목소리는 구글 제미나이 음성 합성(저장소 비밀값 `GEMINI_API_KEY`, 무료 한도 하루 10번이라 RADIODIO와 다른 프로젝트의 키)이고, 키가 없거나 한도를 다 쓴 날은 edge-tts로 대신 만든 뒤 매일 한국 시간 17:20(한도 초기화 직후) 실행에서 제미나이로 바꾼다. 남는 횟수로 지난 글도 최근 것부터 바꾼다. 사이트 용량을 아끼려고 최근 45편만 `audio/`에 두고 그보다 오래된 파일은 저장소 릴리스 `audio-archive`로 옮긴다. 음성 파일이 없거나 재생되지 않으면 읽는 기기의 한국어 음성으로 대신 읽어 준다.

`essays.json`의 `requests`에 다음을 더하면 다음 회에 그 작품을 먼저 다룬다.

```json
{"work": "작품 제목", "author": "작가", "note": "특히 보고 싶은 점(없으면 생략)", "requestedAt": "YYYY-MM-DD", "notBefore": "YYYY-MM-DD(없으면 생략)", "status": "pending"}
```

## 이 작가가 궁금하다

`requests.json`의 `writers`에 요청을 하나 더하면 일요일 아침 작가론(`authors/YYYY-MM-DD.json`)으로 실린다. 한 주에 한 사람씩, 먼저 들어온 요청부터 싣는다. 제1~5회(2026년 10~11월)는 그날 호 맨 앞의 특집으로 실렸고, 회차는 그 뒤로 이어서 센다(`tools/author_publish.py`).

```json
{"name": "작가 이름", "hint": "동명이인을 가를 단서(대표작, 국적 등, 없으면 생략)", "focus": "특히 궁금한 점(없으면 생략)", "requestedAt": "YYYY-MM-DD", "notBefore": "이 날짜 전에는 싣지 않음(YYYY-MM-DD, 없으면 생략)", "status": "pending"}
```

실리면 `status`가 `done`이 되고 `publishedIn`에 실린 날짜가 적힌다. 작가를 특정하지 못하면 `failed`와 `reason`이 적힌다.
