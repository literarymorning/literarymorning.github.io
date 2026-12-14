# 오늘의 단편과 오늘의 문장 (매호 9단계에서 읽는다)

## 1. 평소 (2월~12월): 지난 당선작 1편 + 기성 작가 단편 2편(국내 1, 해외 1)

### 지난 신춘문예 당선작 (id "past", label "지난 당선작")
- 아래 코드로 후보 8편을 뽑아 앞에서부터 확인하고 처음 성공한 한 편을 쓴다. 다 실패하면 다시 실행한다.
  `python3 -c "import json,random; d=json.load(open('/home/claude/site/past-winners.json')); p=[e for e in d['entries'] if not e.get('featured') and e.get('status') not in ('needs_link','dead')]; random.SystemRandom().shuffle(p); print('남은 후보', len(p)); [print(e['id']) for e in p[:8]]"`
- 정보는 `python3 tools/jtool.py get past-winners.json entries id <id>`, 도메인은 `python3 -c "import json;print(json.load(open('past-winners.json'))['domains'].get('신문사'))"`.
- 동아·조선·문화일보 당선작은 원문이 열리지 않으니 건너뛴다(dead로 적지 않는다).
- 확인: 신문사 도메인으로 검색해 당선작 기사를 열고 전문이 있는지 본다(일부·요약이면 실패). 실패 → `jtool.py set … '{"status": "dead", "checked": 오늘}'` 후 다음 후보. 성공 → links를 지금 주소로 고치고 checked·featured에 오늘.
- 같은 신문사 그해 심사평을 한 번 검색해, 열어 확인되면 links에 {"label": "심사평"}을 더한다(links 전체를 set). 한 기사에 함께 실렸으면 note에 밝힌다.
- 항목: {"origin": "2018 대전일보 · 단편소설", "title": "「제목」 작가", "body": 인물·배경·중심 상황 2~4문장, "craft": 신춘문예 준비생이 배울 점 1~2문장(시점, 첫 문단 진입, 문장 리듬, 구성, 소재의 각도를 본문 근거로. 칭찬 말고 관찰), "reviewGist": 심사평을 읽었을 때만 높이 산 점·아쉬운 점 1~2문장(직접 쓴다), "judges"(확인했을 때만), "links", "note", "pastId"}. 심사평을 못 찾았으면 note에 "심사평은 온라인에서 찾지 못했다."
- 목록 보충은 "남은 후보"가 30편 미만일 때만: pendingYears·gaps 중 최대 4편을 신문사 도메인 검색으로 확인해 `jtool.py add past-winners.json entries id <id> '{"id": "연도-신문사-부문", "year", "paper", "category", "title", "author", "links", "checked"}'`. 당선작이 없거나 전문이 없으면 `jtool.py add past-winners.json gaps - - '{"year", "paper", "reason"}'`. 가작·장편은 넣지 않는다.
- 후보가 모두 featured면 python3로 featured를 지우고 다시 돈다.

### 기성 작가 단편 (id "established", label "기성 작가 단편")
- 아래 코드로 쪽마다 후보 8편을 뽑아 국내·해외 한 편씩 쓴다. 한쪽이 다 실패하면 다시 실행한다.
  ```
  python3 - <<'EOF'
  import json, random
  r = random.SystemRandom()
  d = json.load(open('/home/claude/site/established.json'))
  for s in ['국내', '해외']:
      p = [e for e in d['entries'] if e['side'] == s and not e.get('featured') and e.get('status') != 'dead']
      r.shuffle(p)
      print(s, '남은 후보', len(p), ' '.join(e['id'] for e in p[:8]))
  EOF
  ```
- 정보는 `jtool.py get established.json entries id <id>`. 출처 도메인으로 "제목 작가"를 검색해 결과 주소로 연다. 제목·작가가 같은지 먼저 본다(문장웹진은 다른 글이 나올 때가 있어, 다르면 c_page·nPage·ord가 붙은 다른 주소로 다시 연다).
- 로그인·구독 없이 단편 전문이 다 있어야 한다. 장편 발췌·연재 한 회·일부 공개·유료 벽은 실패 → status "dead", checked. 성공 → url을 지금 주소로, author·year 채우고 checked·featured에 오늘.
- 항목(국내 먼저): {"origin": "국내 · 문장웹진 2025년 7월" / "해외 · 나라 또는 원어 · 매체", "title": "「제목」 작가"(해외는 "「원제」 우리말 표기"), "body": 2~4문장, "craft": 1~2문장, "links": 국내 [{"label": "전문 읽기", "url"}], 해외 [{"label": "원문 읽기", "url", "translate": true}], "note": 작가 소개 한 문장(연 페이지에 나온 것만, 해외는 국적·원어·번역자), "establishedId"}.
- 목록 보충은 한쪽 "남은 후보"가 20편 미만일 때만 그쪽에 2~3편: sources(`python3 -c "import json;[print(s) for s in json.load(open('established.json'))['sources']]"`) 중 한 곳을 도메인 검색해 목록에 없는 단편 전문을 jtool add(id 예: "munjang-105254", "el-…", "wwb-…", "guernica-…", "asymptote-…"). 국내는 문장웹진 단편소설 게시판(bid=0003), 해외는 무료 전문 단편만, 번역 작품도 섞는다. 제목·작가·주소는 검색 결과대로.
- 한쪽 후보가 모두 featured면 그쪽 featured를 지우고 다시 돈다.

## 2. 1월 신춘 시즌 (1월 1~31일 호)
- 오늘의 단편을 그해 1월 1일자 신춘문예 소설(단편·중편) 당선작 2~3편으로 싣는다(id "past", label "올해 당선작", origin "2027 동아일보 · 중편소설"). 기성 작가 단편은 싣지 않는다.
- 1월 첫 호는 당선·결과 조사를 먼저 마치고 당선작을 past-winners.json entries에 더한 뒤(featured 없이, range 끝 연도를 늘린다) 고른다. 남은 후보:
  `python3 -c "import json,datetime; y=datetime.date.today().year; d=json.load(open('/home/claude/site/past-winners.json')); p=[e for e in d['entries'] if e.get('year')==y and not e.get('featured') and e.get('status')!='dead']; print('올해 남은 후보', len(p)); [print(e['id'], e['paper'], e['title']) for e in p]"`
- 주요 일간지(동아·조선·경향·한국·서울·세계·문화·한겨레) 당선작을 지역지보다 먼저. 확인 방법과 항목 형식은 위 '지난 당선작'과 같다.
- 전문이 아직 온라인에 없으면 고르지 않고 checked만 적는다(1월 마지막 호까지 없으면 "needs_link"). 전문이 있지만 원문이 막힌 주요 일간지 당선작은 '원문 막힘'으로 보고한다.
- 올해 당선작이 바닥나거나 그날 성공한 것이 없으면 지난 당선작으로 채워 2~3편을 맞춘다. 2월 첫 호부터 평소 규칙.

## 3. 오늘의 문장 (meta의 "quote")
- 형식 {"text", "author", "work"(「」 없이), "url"}. issue가 홀수면 국내 기성 단편에서, 짝수면 지난 당선작에서 고른다(마땅치 않으면 다른 쪽). 해외 번역문에서는 고르지 않는다. 1월에는 그날 올해 당선작에서.
- 오늘 열어 읽은 본문에서 혼자 읽어도 서는 서술 문장 하나(이미지·감각, 또렷한 생각). 대사·결말이나 반전을 드러내는 문장·맞춤법이 틀린 문장은 제외. 15어절 미만. 한 글자도 바꾸지 않고 문장부호까지 옮기며, 따옴표는 넣지 않는다.
- 확인: 같은 주소를 다시 열어 "이 문장이 본문에 글자 그대로 있는지 yes/no, 있으면 그 문장과 바로 앞 문장을 그대로" 묻는다. 확인될 때만 싣고, 다른 문장으로 한 번 더 시도해도 안 되면 quote를 뺀다.
- 이 문장이 그 작품의 유일한 직접 인용이다(body·craft·note에는 원문을 옮기지 않는다).
