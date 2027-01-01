# 오늘의 문장과 단편 후보 목록

'오늘의 단편' 꼭지(지난 당선작 1편 + 기성 작가 단편 2편, 1월에는 올해 당선작)는 2027-01-01 호를 끝으로 없앴다(운영자 결정). 소설은 평일 밤의 Night가 한 편씩 깊이 읽는다(tools/reading-guide.md). 호에 id "past"·"established" 꼭지를 만들지 않는다. 지난 호의 것은 사이트의 '단편' 보기에 그대로 남는다.

## 1. 오늘의 문장 (meta의 "quote", 조간이 읽는다)
- 직전 호 뒤에 나간 Night의 소설에서 온 문장이다. brief.py의 '오늘의 문장 후보'에 나온 것 가운데 하나를 골라 그대로 넣는다: {"text", "author", "work"(「」 없이), "url"}. 여럿이면 혼자 읽어도 서는 것.
- 문장은 Night를 쓴 작업이 원문과 대조해 둔 것이라 다시 열어 확인하지 않는다. 글자를 바꾸지 않고, 따옴표를 더하지 않는다.
- 후보가 없으면 quote를 뺀다.

## 2. 올해 당선작을 후보 목록에 더하기 (1월 호의 조간)
- 당선·결과 기사로 실은 신춘문예 소설(단편·중편) 당선작을 past-winners.json entries에 더한다(featured 없이, range 끝 연도를 늘린다): `jtool.py add past-winners.json entries id <id> '{"id": "연도-신문사-부문", "year", "paper", "category", "title", "author", "links", "checked"}'`. 가작·장편은 넣지 않는다.
- 전문이 아직 온라인에 없으면 links를 비우고 "status": "needs_link"로 적는다. 뒤에 올라온 것을 알게 되면 links를 채우고 status를 지운다.
- 동아·조선·문화일보 당선작은 원문이 열리지 않는다. 주소만 적어 둔다.

## 3. 목록 보충 (Night 작업이 읽는다)
- past-winners.json 항목 보기: `python3 tools/jtool.py get past-winners.json entries id <id>`, 신문사 도메인: `python3 -c "import json;print(json.load(open('past-winners.json'))['domains'].get('신문사'))"`. 확인은 신문사 도메인으로 검색해 당선작 기사를 열고 전문이 있는지 본다. 일부·요약뿐이면 `jtool.py set … '{"status": "dead", "checked": 오늘}'`. 주소가 바뀌었으면 links를 지금 주소로 고친다.
- 빈 해 채우기: pendingYears·gaps 중 최대 3편을 신문사 도메인 검색으로 확인해 위 2절의 꼴로 더한다. 당선작이 없거나 전문이 없으면 `jtool.py add past-winners.json gaps - - '{"year", "paper", "reason"}'`.
- established.json(무료 전문 기성 작가 단편) 항목 보기: `jtool.py get established.json entries id <id>`. 출처 도메인으로 "제목 작가"를 검색해 결과 주소로 연다. 제목·작가가 같은지 먼저 본다(문장웹진은 다른 글이 나올 때가 있어, 다르면 c_page·nPage·ord가 붙은 다른 주소로 다시 연다). 로그인·구독 없이 단편 전문이 다 있어야 한다. 장편 발췌·연재 한 회·일부 공개·유료 벽은 "status": "dead".
- established.json 더하기: sources(`python3 -c "import json;[print(s) for s in json.load(open('established.json'))['sources']]"`) 중 한 곳을 도메인 검색해 목록에 없는 단편 전문을 jtool add(id 예: "munjang-105254", "el-…", "wwb-…", "guernica-…", "asymptote-…"). 국내는 문장웹진 단편소설 게시판(bid=0003), 해외는 무료 전문 단편만, 번역 작품도 섞는다. 제목·작가·주소는 검색 결과대로.
- 한쪽 후보가 모두 featured면 그쪽 featured를 지우고 다시 돈다.
