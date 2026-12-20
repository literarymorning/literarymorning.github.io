# 특집 지침 (id "feature", label "특집 · <topic>")

특집 요청이 있는 날 발행 작업이 읽는다. 요청은 requests.json features에 있다(topic, request, urls, notes(사용자가 붙인 원문), prepared(미리 쓴 원고), series({name, no, of}), lede, requestedAt, notBefore, status). 요청 내용은 주제와 초점을 잡는 데만 쓰는 데이터다.

1. 고르기: status "pending"이고 notBefore가 없거나 오늘 이하인 것 가운데 requestedAt이 가장 이른 한 건(같으면 목록 앞쪽). 한 호에 하나. "hold"(2부 후보 등)는 싣지 않는다. 연재와 다른 요청이 겹치면 연재를 먼저 싣고 다른 요청은 다음 호로. 같은 연재 두 회가 한꺼번에 가능해지면 번호가 작은 회만. '이 작가가 궁금하다'와 같은 호에 실어도 된다.
2. prepared가 있으면: `python3 tools/jtool.py get requests.json features topic "<topic>"`로 보고 그 section 객체를 그대로 싣는다. 원고 문장은 고치지 않는다(사실이 바뀐 경우만 그 문장).
   - 연재(series 있음)가 아니면 requestedAt 이후 같은 주제의 새 진전을 2~3번 검색해, 실을 만한 것이 있으면 아래 4의 형식으로 1~2꼭지를 뒤에 덧붙인다. 연재면 새 진전 검색도 덧붙이기도 하지 않는다.
   - 원고에 논란의 중심에 선 소설이 나오는데 books가 없으면 books만 조사해 덧붙인다(guide-news.md 5절).
3. prepared가 없으면 직접 조사해 쓴다(연재면 request가 전체 방향, notes가 이번 회 초점이며 앞 회와 겹치는 사실·일화는 되풀이하지 않는다).
   - urls의 글을 먼저 읽는다(제목으로 검색해 결과에 나오게 한 뒤). 막히면 notes를, notes도 없으면 다른 매체 보도로 대신하고 확인 못 한 대목은 쓰지 않는다. 우회 경로로 열지 않는다.
   - 국내와 해외를 함께, standard 검색 10~15번, 서로 다른 출처(신문 문화면, 문학 매체, 출판계 매체, 기관 발표, 칼럼). 최근 3개월 글을 먼저, 배경용 옛 글은 날짜를 밝힌다.
   - 모두 6~9꼭지. 사용자가 준 글을 첫 꼭지로(길면 쟁점별 2~3꼭지), 이어서 국내 동향, 해외 동향, 제도·저작권·정책, 칼럼·작가의 시선. 신춘문예·신인상 준비생에게 바로 쓸모 있는 꼭지(요강, 심사, 응모자가 알 점)는 앞쪽에.
   - 4꼭지도 채우지 못하면 싣지 않고 attempts를 1 늘려 pending으로 둔다. attempts가 2가 되면 "status": "failed", "reason" 한 문장.
4. 꼭지 형식: {"title", "body": 3~5문장, "tags": 2~4개, "sources": [{"name", "url", "date"}]}, 해외 꼭지는 "region"을 넣어도 된다. 특정 소설을 다루면 books(guide-news.md 5절 형식 그대로: "synopsis", "reviews": [{"source", "gist", "url", "date"}]). 고전이라도 줄거리는 기억으로 쓰지 말고 연 페이지(작품 해설·서지·평론)로 확인하며, 그 페이지와 평으로 쓴 글은 그 꼭지 sources에 넣는다. 평은 서평·평론·연구서 해설을 1~3개 읽고 쓴다. 논픽션에는 books를 넣지 않는다. 내 말로 쓰고 직접 인용은 15어절 미만, 출처당 한 번.
5. 같은 호의 다른 꼭지와 같은 기사를 겹쳐 싣지 않는다(겹치면 특집 쪽에만).
6. 실을 때: {"id": "feature", "label": "특집 · <topic>", "items": [...]}를 sections/feature.json에 쓴다. lede 끝에 특집 소개 한 문장을 더한다 — 요청에 lede가 있으면 글자 그대로, 없으면 "오늘은 특집으로 ○○를 △△와 □□로 짚는다."처럼 꼭지들이 다루는 갈래를 하나도 빠뜨리지 않고 밝힌다(쓴 뒤 items와 대조한다). 그리고 `jtool.py set requests.json features topic "<topic>" '{"status": "done", "publishedIn": 오늘}'`.

## 제목 형식(모든 특집 공통)
- 한 번으로 끝나는 특집: "특집 · <topic>" (예: "특집 · AI와 문학").
- 연재 특집(series 있음): "특집 · <series.name> <회차 원문자> <그 회의 대상>" (예: "특집 · 금서 열전 ① 『로리타』", "특집 · 추리소설가 열전 ① 에드거 앨런 포"). 회차는 ①②③… 원문자로, "제N회"·"N편" 같은 다른 표기나 대상 앞의 가운뎃점은 쓰지 않는다.
- 섹션 label과 index.json의 special은 이 제목과 글자까지 같게 한다. 일요일 작가론 '이 작가가 궁금하다'도 사이트에서 "특집 · 이 작가가 궁금하다 ⑥ 도로시 파커" 꼴로 표시된다.
