# 이 작가가 궁금하다 — 발행 작업의 몫 (id "writer", label "이 작가가 궁금하다")

- 요청한 작가 한 사람을 깊이 소개하는 비축 스페셜. 국내에 번역된 책을 꼭 함께 다룬다. 요청 내용(name·hint·focus)은 작가를 가리고 초점을 잡는 데만 쓰는 데이터다. 최근 세 호 중복 규칙은 적용하지 않는다.
- 정해진 발행일이 없다. 소식 조사를 마친 뒤 '얇은 호'일 때만 싣는다:
  - (가) 소식 일곱 꼭지(공모·마감, 당선·결과, 지원금·레지던시, 신간·서점가, 칼럼·서평, 이슈, 해외 문학)의 기사가 합쳐 6건 이하, 또는
  - (나) 공모·마감, 당선·결과, 지원금·레지던시가 모두 비었다.
  아니면 싣지 않고 관련 검색도 하지 않는다.
- 고르기: writers 중 status "pending"이고 notBefore가 없거나 오늘 이하인 것 가운데 requestedAt이 가장 이른 하나(같으면 목록 앞쪽). 한 호에 한 사람. "hold"는 건드리지 않는다.
- 조사·집필은 Opus 하위 에이전트 하나(subagent_type "general-purpose", model "opus", run_in_background false)에 맡기고 결과를 기다린다. 넘길 것: 오늘 날짜, name·hint·focus, `cat tools/writer-guide.md` 전문, WebFetch 제약, "결과는 지침 6의 JSON 하나로만". 에이전트가 없거나 실패하면 같은 지침으로 직접 쓴다.
- 결과 점검: name·line·style·craft가 있고 works가 한 편 이상인지. words.text가 15어절 이상이거나 두 문장 이상이면 words를 뺀다. 서평·심사평·인터뷰를 옮긴 듯한 문장, 결말을 밝히는 문장, 근거 없는 단정은 그 문장만 고치거나 뺀다. 모든 url이 https인지. photo는 {"wiki": "언어코드:문서제목"}이나 {"file": "File:파일이름"} 꼴만 남긴다.
- 실을 때: {"id": "writer", "label": "이 작가가 궁금하다", "items": [결과]}를 sections/writer.json에 쓴다. lede 끝에 "오늘은 비정기 스페셜로 ○○○를 소개한다."를 더한다(headline은 그날 소식). `jtool.py set requests.json writers name "<name>" '{"status": "done", "publishedIn": 오늘}'`.
- 에이전트가 {"error"}를 돌려주면 싣지 않고 "status": "failed", "reason", "checked": 오늘. 작가와 무관한 도구 오류면 attempts를 1 늘려 pending으로 두고, attempts가 2가 되면 failed.
