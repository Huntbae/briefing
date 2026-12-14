# 모닝 레이더 (brief.huntbae.com)

평일 아침 발행하는 경제·테크·모빌리티·정부공고 브리핑의 웹 아카이브입니다. 웹이 원본이고, 메일은 같은 원고의 요약판입니다.

## 구조

| 경로 | 내용 |
| --- | --- |
| `data/issues/YYYY-MM-DD.json` | 회차 원고(유일한 원본) |
| `data/gonggo.json` | 정부·지자체 접수 중 공고 전체(수집기가 만드는 파일) |
| `collect_gonggo.py` | 기업마당·K-Startup·IRIS에서 접수 중 공고를 모아 `data/gonggo.json` 생성(표준 라이브러리만 사용) |
| `build.py` | 원고 JSON → 웹 페이지·RSS·메일 HTML·공고 전체 페이지 생성(표준 라이브러리만 사용) |
| `gonggo/index.html` | 공고 전체 페이지(빌드 산출물). 검색·조건 고르기는 `assets/gonggo.js` |
| `.github/workflows/build.yml` | `data/`·`build.py`·`assets/`가 바뀌면 빌드해서 산출물을 `main`에 커밋 |
| `YYYY/MM/DD/index.html` | 회차 전문(빌드 산출물) |
| `mail/YYYY-MM-DD.html` | 메일 요약판. `{{UNSUBSCRIBE_URL}}`은 발송 스크립트가 구독자별로 치환 |
| `feed.xml` | RSS 2.0 |
| `assets/style.css` | 웹 스타일 |
| `CNAME` | `brief.huntbae.com` |

## 방문 통계

- `site.json`의 `ga_measurement_id`(Google 애널리틱스 4 측정 ID)가 있으면 빌드가 모든 웹 페이지에 측정 코드와 `assets/track.js`를 넣습니다. 값을 비우면 측정하지 않습니다.
- `assets/track.js`는 기사 단위 표식을 보냅니다: `article_view`(기사 읽음), `more_open`(더보기 펼침), `source_click`(출처·공고 링크), `subscribe_click`(구독 링크). 공통 값은 `issue_date`, `section_id`, `article_id`, `article_title`입니다.
- 메일 요약판에는 스크립트를 넣지 않고, 사이트로 오는 링크에 `utm_source=newsletter&utm_medium=email&utm_campaign=morning-radar-날짜` 표식만 붙입니다. 누가 눌렀는지는 담지 않습니다.
- 본인 방문을 빼려면 그 브라우저로 `https://brief.huntbae.com/?notrack=1`을 한 번 엽니다(`?notrack=0`으로 해제).
- 수집 고지는 `/about/#stats`와 각 페이지 하단에 있습니다.
- `sitemap.xml`과 `robots.txt`도 빌드가 만듭니다.

## 발행 방법

1. `python3 -I collect_gonggo.py`로 `data/gonggo.json`을 갱신합니다(공고 전체 페이지용. 국내 망에서 실행).
2. `data/issues/`에 새 회차 JSON을 추가합니다(아래 스키마).
3. `python3 -I build.py`로 오류가 없는지 확인합니다.
4. `data/gonggo.json`과 회차 JSON을 `main`에 올리면 GitHub Actions(`사이트 빌드`)가 `build.py`를 실행해 산출물을 커밋하고, GitHub Pages가 배포합니다. 산출물을 직접 빌드해 함께 커밋해도 됩니다.

공고 전체 페이지(`/gonggo/`)는 `data/gonggo.json`이 있을 때만 만들어지며, 상단 메뉴와 회차의 공고 레이더 아래에 링크가 붙습니다. 수집 건수가 비정상적으로 적으면 수집기는 기존 파일을 덮어쓰지 않습니다.

`"draft": true`인 회차는 빌드에서 제외됩니다.

## 회차 JSON 스키마

```json
{
  "date": "YYYY-MM-DD",        // 발행일(메일이 나가는 날)
  "issue_no": 1,
  "sample": false,             // 견본이면 true
  "cutoff": "YYYY-MM-DD 24:00 KST",
  "headline": "한 줄 제목",
  "lead": "2~3문장 리드",
  "breaking": null,            // 05시 기준 속보가 있으면 한 줄 문자열
  "numbers": [{"value": "", "label": "", "note": ""}],      // 정확히 3개
  "market": [{"name": "", "value": "", "change": "", "dir": "up|down"}],
  "market_note": "시세 출처",
  "sections": [{"id": "economy|tech|mobility", "title": "", "items": [
    {"title": "", "body": ["문단"], "so_what": "우리 회사는 한 줄",
     "impact": {"domestic": "국내 산업", "global": "해외 산업", "policy": "정책",
                "demand": "소비자·수요자", "b2b": "B2B 영향"},   // 선택. 웹에서 '더보기'로 접혀 보임
     "sources": [{"name": "", "url": "", "date": "YYYY-MM-DD"}]}]}],
  "radar": [{"title": "", "org": "", "deadline": "YYYY-MM-DD|null", "kind": "", "url": "", "note": ""}],
  "calendar": [{"date": "YYYY-MM-DD", "event": ""}],
  "checklist": ["5~7줄"]
}
```

## 편집 원칙

- 전날 24:00 마감. 당일 새벽 속보는 `breaking` 한 줄로만 넣습니다.
- 기사 문장은 옮기지 않고 새로 씁니다. 모든 항목에 출처·날짜·원문 링크를 답니다.
- 언론사 사진·방송 화면은 쓰지 않습니다.
- 수치는 원문 2곳과 대조하고, 1곳뿐이면 출처를 명시합니다.
- 정책은 사실과 경영 영향만 쓰고 정치적 평가는 하지 않습니다.
- `impact`(파급효과 분석)는 편집부 전망입니다. 본문에 확인된 사실만 근거로 쓰고 새 수치를 만들지 않습니다. 메일에는 웹 항목으로 가는 '더보기' 링크만 붙습니다.
- 오류는 이 저장소의 원고를 고쳐 정정합니다.
