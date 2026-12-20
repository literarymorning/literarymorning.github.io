# The Literary Morning (문학 조간)

월·수·금 아침에 발행되는 문학 소식 브리핑. 화·목·토 아침에는 비평 꼭지 ‘공간으로 읽는 소설’을 싣고, 일요일은 쉰다.
소설 공모와 당선 결과, 지원금·레지던시, 신간·서점가, 칼럼·서평, 문단 이슈, 해외 문학을 싣는다.

- `index.html` 페이지
- `index.json` 모든 호의 목록(최신 호가 맨 앞)
- `issues/YYYY-MM.json` 한 달치 호를 날짜별로 묶은 파일
- `requests.json` ‘이 작가가 궁금하다’(일요일 작가론, 초기 1~5회는 호 안의 특집) 요청 대기열과 특집 요청 대기열
- `craft-log.json` 월·수·금 ‘쓰는 사람’ 꼭지(창작 에세이·인터뷰)의 출처 목록과 소개한 글 기록
- `essays.json` ‘공간으로 읽는 소설’ 목록과 독자 요청, `essays/YYYY-MM-DD.json` 글 전문(본문·핵심 논점·낭독용 원고·참고문헌), `audio/` 낭독 mp3

## 공간으로 읽는 소설

화·목·토 아침에 소설 한 편의 공간 구조를 장소와 함께 분석하는 비평을 싣는다(계절과 날씨는 작품 안에서 의미가 있을 때만 다룬다). 장편은 세 부로 나누어 장편 주간(격주)의 화·목·토에 잇달아 싣는다. 한국 작품은 웹에서는 저작권이 끝난 근대·고전 작품만 고르고(문장웹진·신춘문예 같은 웹 공개 현대 단편은 브리핑이 다루므로 제외), 소장 전자책 서재에 있는 한국 작품은 현대 작품도 다룬다. 해외는 고전과 현대 작품을 모두 다룬다. 집필 지침은 `tools/essay-guide.md`, 발행 도구는 `tools/essay_brief.py`와 `tools/essay_publish.py`. 분석 대상 작품의 원문이나 신뢰할 수 있는 판본을 직접 열어 확인한 뒤에만 쓴다. 판본은 공개 원문 외에 운영자가 구글 드라이브로 보기 공유한 소장 전자책(정식 출간본)도 쓰며, `tools/epub_text.py`로 본문을 뽑아 읽는다. 전자책 파일과 뽑은 본문은 저장소에 넣지 않는다. 글이 올라오면 GitHub Actions(`.github/workflows/essay-audio.yml`, `tools/essay_audio.py`)가 낭독용 원고로 mp3를 만들어 `audio/YYYY-MM-DD.mp3`에 올리고, 페이지에 재생기가 실린다. 사이트 용량을 아끼려고 최근 45편만 `audio/`에 두고 그보다 오래된 파일은 저장소 릴리스 `audio-archive`로 옮긴다. 음성 파일이 없거나 재생되지 않으면 읽는 기기의 한국어 음성으로 대신 읽어 준다.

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
