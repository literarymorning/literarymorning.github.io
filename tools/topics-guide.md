# 작가가 준 소재 (운영자 요청 2027-01-01)

운영자(작가)가 "이런 게 있더라", "요즘 꽂힌 게 있는데" 하고 소재를 건네면 **되묻지 않고 알아서 갈래를 정해 저장해 두었다가** 차례가 오면 글로 쓴다.

## 받기 (대화에서)
1. 무엇인지 검색해 확인한다. 같은 이름이 여럿이면 말한 맥락에 맞는 것으로 고르고, 그래도 갈리면 그때만 묻는다. 새 작품은 기억으로 단정하지 않는다.
2. 갈 곳을 정한다.
   - 영화·애니메이션·만화·미술·음악·건축·스포츠·사건사고 → **Drive**: `topics.json`에 channel "drive", field는 여덟 갈래 가운데 하나.
   - 소설 한 편 → **Night**: `topics.json`에 channel "night". 장편이면 form "장편소설"(장편 주간에 쓴다). 그 소설의 집·방·길이 이야기의 핵심이면 **Spaces**: `essays.json`의 requests(README 참고).
   - 작가 한 사람 → **Authors**: `requests.json`의 writers.
   - 여러 작품을 묶는 주제, 문단의 일 → **Morning 특집**: `requests.json`의 features.
   - 둘에 걸치면 가장 깊어질 곳 하나로. 만화 원작 애니메이션은 작가가 말한 쪽으로.
3. 이미 다룬 것인지 본다(nights.json, drives.json, essays.json, authors.json). 다뤘으면 그렇다고 알리고 다른 각도를 제안한다.
4. 저장하고 main에 푸시한 뒤, 무엇을 어디에 넣었고 언제쯤 나오는지 한두 문장으로 알린다.

## topics.json의 항목
{"id": "채널-영문이나 숫자 슬러그", "channel": "night"|"drive", "field"(drive) 또는 "form"(night), "title", "titleOriginal", "by", "said": 작가가 한 말 그대로, "notes": 확인한 사실, "leads": 물음의 실마리 두셋, "care": 조심할 것, "urls": 확인한 주소, "askedAt", "notBefore"(있을 때만), "status": "pending"|"done"|"hold"}
- said에는 작가가 왜 끌렸는지가 담겨 있다. 말했으면 꼭 적고, 글의 물음을 세울 때 그쪽으로 기운다.
- `python3 tools/jtool.py add topics.json topics id <id> '{…}'`

## 쓰기 (Night·Drive 작업)
- `tools/reading_brief.py`가 "작가가 준 소재"를 보여 주면 갈래의 차례보다 **먼저** 쓴다. 받은 순서대로.
- meta에 "topic": id를 넣는다. 발행 도구가 done으로 바꾸고 publishedIn을 적는다. 커밋에 topics.json을 넣는다.
- notes와 leads는 출발점이다. 사실은 다시 확인하고, 더 나은 물음이 있으면 바꾼다. 작가가 골랐다고 칭찬으로 기울지 않는다. 약점이나 갈리는 평도 근거와 함께 말한다.
- 글과 방송에 "작가가 신청한", "요청을 받아" 같은 말을 넣지 않는다.
- 본문을 구할 수 없거나 확인이 안 되면 status는 pending으로 두고 reason에 까닭을 적은 뒤 다음 소재나 갈래의 차례로 넘어간다.
