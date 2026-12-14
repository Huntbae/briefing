#!/usr/bin/env python3
"""모닝 레이더 정적 사이트 빌더.

data/issues/YYYY-MM-DD.json 을 읽어 다음을 만든다.
  - /YYYY/MM/DD/index.html  회차 전문(웹 원본)
  - /index.html             최신호 + 아카이브 목록
  - /archive/index.html     전체 아카이브
  - /about/index.html       소개·구독·개인정보 안내
  - /feed.xml               RSS 2.0
  - /mail/YYYY-MM-DD.html   메일 요약판(Apps Script가 가져가 발송)
  - /gonggo/index.html      정부·지자체 접수 중 공고 전체(data/gonggo.json 이 있을 때)
  - /sitemap.xml, /robots.txt  검색엔진용 목록

방문 통계: site.json 의 ga_measurement_id 가 있으면 모든 웹 페이지에 Google 애널리틱스 4 코드와
/assets/track.js(기사 단위 표식)를 넣는다. 메일 요약판에는 스크립트를 넣지 않고 링크에 utm 표식만 붙인다.

외부 패키지 없이 표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "data" / "issues"
SITE_URL = "https://brief.huntbae.com"
BRAND = "모닝 레이더"
TAGLINE = "어제의 변화, 오늘의 할 일 — 경제·테크·모빌리티·정부공고"
PUBLISHER = "Hunt Bae"
CONTACT = "huntbae@huntbae.com"
HOME = "https://www.huntbae.com"
WEEKDAYS = "월화수목금토일"


def load_config() -> dict:
    """site.json 의 운영 설정(구독 웹앱 주소 등)을 읽는다. 없으면 빈 값."""
    p = ROOT / "site.json"
    if p.exists():
        with p.open(encoding="utf-8") as f:
            return json.load(f)
    return {}


CONFIG = load_config()
SUBSCRIBE_APP = CONFIG.get("subscribe_url", "").strip()  # Apps Script 웹앱 /exec 주소
SUBSCRIBE_PATH = "/subscribe/"  # 사이트 안의 고정 주소(웹앱으로 넘겨 줌)
GA_ID = CONFIG.get("ga_measurement_id", "").strip()  # Google 애널리틱스 4 측정 ID(G-...). 비우면 측정하지 않음

# 방문 통계 코드. ?notrack=1 로 한 번 들어오면 그 브라우저는 집계에서 빠진다(?notrack=0 으로 해제).
_ANALYTICS_TEMPLATE = """<script>
(function(){var K='mr_notrack',q=location.search;try{if(/[?&]notrack=1/.test(q))localStorage.setItem(K,'1');if(/[?&]notrack=0/.test(q))localStorage.removeItem(K);if(localStorage.getItem(K)==='1')window['ga-disable-__GA_ID__']=true;}catch(e){}})();
</script>
<script async src="https://www.googletagmanager.com/gtag/js?id=__GA_ID__"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','__GA_ID__');</script>
<script defer src="/assets/track.js"></script>
"""
ANALYTICS_HEAD = _ANALYTICS_TEMPLATE.replace("__GA_ID__", GA_ID) if GA_ID else ""
FOOT_STATS = ('<p class="muted">이 사이트는 방문 통계를 수집합니다. <a href="/about/#stats">방문 통계 안내</a></p>' if GA_ID else "")

e = html.escape


def kdate(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.year}년 {d.month}월 {d.day}일({WEEKDAYS[d.weekday()]})"


def short(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.month}/{d.day}({WEEKDAYS[d.weekday()]})"


def dday(issue_date: str, target: str | None) -> str:
    if not target:
        return "상시"
    n = (dt.date.fromisoformat(target) - dt.date.fromisoformat(issue_date)).days
    if n == 0:
        return "D-DAY"
    return f"D-{n}" if n > 0 else f"D+{-n}"


def issue_path(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"/{y}/{m}/{d}/"


def load_gonggo() -> dict | None:
    """collect_gonggo.py 가 만든 공고 전체 목록. 없거나 비어 있으면 None."""
    p = ROOT / "data" / "gonggo.json"
    if not p.exists():
        return None
    with p.open(encoding="utf-8") as f:
        g = json.load(f)
    return g if g.get("items") else None


GONGGO = load_gonggo()
GONGGO_PATH = "/gonggo/"
NAV_GONGGO = f'<a href="{GONGGO_PATH}">공고</a>' if GONGGO else ""


def load_issues() -> list[dict]:
    issues = []
    for p in sorted(DATA.glob("*.json")):
        with p.open(encoding="utf-8") as f:
            issue = json.load(f)
        if issue.get("draft"):
            continue
        issues.append(issue)
    issues.sort(key=lambda i: i["date"], reverse=True)
    return issues


# ---------------------------------------------------------------- web pages
def page(title: str, body: str, description: str = TAGLINE, canonical: str = SITE_URL + "/", head_extra: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:type" content="article">
<link rel="alternate" type="application/rss+xml" title="{BRAND}" href="/feed.xml">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
<link rel="stylesheet" href="/assets/style.css">
{ANALYTICS_HEAD}{head_extra}</head>
<body>
<header class="site-head">
  <div class="wrap head-row">
    <a class="brand" href="/">{BRAND}</a>
    <nav>{NAV_GONGGO}<a href="/archive/">아카이브</a><a href="/about/">소개·구독</a><a href="/feed.xml">RSS</a></nav>
  </div>
</header>
<main class="wrap">
{body}
</main>
<footer class="site-foot">
  <div class="wrap">
    <p><strong>{BRAND}</strong> · 발행 {e(PUBLISHER)} · <a href="mailto:{CONTACT}">{CONTACT}</a> · <a href="{HOME}">huntbae.com</a></p>
    <p class="muted">기사 원문 저작권은 각 언론사·기관에 있습니다. 이 페이지의 요약은 발행인이 새로 쓴 글이며, 수치는 표기된 출처 기준입니다. 투자 권유가 아닙니다.</p>
    {FOOT_STATS}
  </div>
</footer>
</body>
</html>
"""


def render_sources(sources: list[dict]) -> str:
    links = " · ".join(
        f'<a href="{e(s["url"])}" rel="noopener" target="_blank">{e(s["name"])}</a> {e(s.get("date", ""))}'
        for s in sources
    )
    return f'<p class="src">출처: {links}</p>'


IMPACT_LABELS = [
    ("domestic", "국내 산업"),
    ("global", "해외 산업"),
    ("policy", "정책"),
    ("demand", "소비자·수요자"),
    ("b2b", "B2B"),
]


def render_impact(impact):
    """항목별 파급효과 분석(선택). 웹에서는 접힌 '더보기'로 보입니다."""
    if not impact:
        return ""
    rows = "".join(
        f"<dt>{label}</dt><dd>{e(impact[key])}</dd>" for key, label in IMPACT_LABELS if impact.get(key)
    )
    return (
        '<details class="impact"><summary>더보기 · 파급효과 분석</summary>'
        f'<dl>{rows}</dl><p class="note">편집부 분석입니다. 보도된 사실을 바탕으로 한 전망이며 확정된 결과가 아닙니다.</p></details>'
    )


def render_issue_body(issue: dict) -> str:
    parts = []
    sample = '<span class="badge">견본</span>' if issue.get("sample") else ""
    parts.append(
        f"""<article class="issue" data-date="{e(issue['date'])}">
<p class="meta">제{issue['issue_no']}호 · {kdate(issue['date'])} · 기준 {e(issue['cutoff'])} {sample}</p>
<h1>{e(issue['headline'])}</h1>
<p class="lead">{e(issue['lead'])}</p>"""
    )
    if issue.get("breaking"):
        parts.append(f'<div class="breaking"><strong>05시 기준 속보</strong> {e(issue["breaking"])}</div>')

    nums = "".join(
        f'<div class="num"><div class="v">{e(n["value"])}</div><div class="l">{e(n["label"])}</div><div class="n">{e(n["note"])}</div></div>'
        for n in issue["numbers"]
    )
    parts.append(f'<section><h2>오늘의 숫자</h2><div class="nums">{nums}</div></section>')

    rows = "".join(
        f'<tr><th>{e(m["name"])}</th><td>{e(m["value"])}</td><td class="{e(m.get("dir", ""))}">{e(m["change"])}</td></tr>'
        for m in issue["market"]
    )
    parts.append(
        f'<section><h2>시장 한눈에</h2><table class="mkt"><tbody>{rows}</tbody></table>'
        f'<p class="src">{e(issue.get("market_note", ""))}</p></section>'
    )

    for sec in issue["sections"]:
        items = []
        for n, it in enumerate(sec["items"], 1):
            body = "".join(f"<p>{e(p)}</p>" for p in it["body"])
            items.append(
                f"""<div class="item" id="{e(sec['id'])}-{n}">
<h3>{e(it['title'])}</h3>
{body}
<p class="sowhat"><strong>우리 회사는</strong> {e(it['so_what'])}</p>
{render_impact(it.get('impact'))}
{render_sources(it['sources'])}
</div>"""
            )
        parts.append(f'<section id="{e(sec["id"])}"><h2>{e(sec["title"])}</h2>{"".join(items)}</section>')

    radar_rows = "".join(
        f'<tr><td class="dday">{dday(issue["date"], r.get("deadline"))}</td>'
        f'<td><a href="{e(r["url"])}" rel="noopener" target="_blank">{e(r["title"])}</a><br><span class="muted">{e(r["org"])} · {e(r["note"])}</span></td>'
        f'<td>{short(r["deadline"]) if r.get("deadline") else "공고문 확인"}</td></tr>'
        for r in issue["radar"]
    )
    parts.append(
        f'<section id="radar"><h2>공고·마감 레이더</h2><table class="radar"><thead><tr><th>남은 날</th><th>공고</th><th>마감</th></tr></thead><tbody>{radar_rows}</tbody></table>{gonggo_link()}</section>'
    )

    cal = "".join(f"<li><strong>{short(c['date'])}</strong> {e(c['event'])}</li>" for c in issue["calendar"])
    parts.append(f'<section><h2>다가오는 일정</h2><ul class="cal">{cal}</ul></section>')

    chk = "".join(f"<li>{e(c)}</li>" for c in issue["checklist"])
    parts.append(f'<section class="check" id="checklist"><h2>경영자 체크리스트</h2><ul>{chk}</ul></section>')

    parts.append(
        (f'<section class="cta"><p>매일 아침 메일로 받아 보시려면 <a class="btn" href="{SUBSCRIBE_PATH}">무료 구독 신청</a></p></section></article>'
         if SUBSCRIBE_APP else
         '<section class="cta"><p>매일 아침 메일로 받아 보시려면 <a href="/about/">구독 안내</a>를 확인하십시오.</p></section></article>')
    )
    return "\n".join(parts)


def gonggo_link() -> str:
    """회차의 공고 레이더 아래에 붙는 '공고 전체' 안내. 목록이 없으면 싣지 않는다."""
    if not GONGGO:
        return ""
    return (f'<p class="more"><a href="{GONGGO_PATH}">정부·지자체 접수 중 공고 전체 보기 →</a> '
            '<span class="muted">중앙부처·17개 시도·창업·연구개발 공고를 소관별로 정리했습니다.</span></p>')


# ------------------------------------------------------- 공고 전체(/gonggo/)
def gdate(iso: str, base_year: int) -> str:
    d = dt.date.fromisoformat(iso)
    if d.year != base_year:
        return f"{d.year}.{d.month}.{d.day}"
    return f"{d.month}/{d.day}({WEEKDAYS[d.weekday()]})"


SRC_LABEL = {"bizinfo": "기업마당", "kstartup": "K-Startup", "iris": "IRIS"}


def gonggo_row(it: dict, today: str, show_org: bool = False) -> str:
    base_year = int(today[:4])
    end = it.get("end")
    dd = dday(today, end) if end else "상시·수시"
    when = gdate(end, base_year) if end else e(it.get("period") or "공고문 확인")
    bits = []
    if it.get("org") and (show_org or it["src"] == "kstartup"):
        bits.append(it["org"])
    if it.get("agency") and it["agency"] != it.get("org"):
        bits.append(it["agency"])
    if it.get("field"):
        bits.append(it["field"])
    bits.append(SRC_LABEL.get(it["src"], it["src"]))
    grp = "창업(K-Startup)" if it["src"] == "kstartup" else it["level"]
    return (
        f'<tr data-end="{e(end or "")}" data-reg="{e(it.get("reg") or "")}" data-f="{e(it.get("field") or "")}" '
        f'data-g="{e(grp)}" data-o="{e(it.get("region") if it["level"] == "지자체" and it["src"] != "kstartup" else it.get("org") or "")}">'
        f'<td class="dday{"" if end else " open"}">{dd}</td>'
        f'<td><a href="{e(it["url"])}" rel="noopener" target="_blank">{e(it["title"])}</a><br>'
        f'<span class="muted">{e(" · ".join(bits))}</span></td>'
        f'<td class="when">{when}</td></tr>'
    )


def gonggo_table(rows: list[dict], today: str, show_org: bool = False) -> str:
    dated = sorted((r for r in rows if r.get("end")), key=lambda r: (r["end"], r["title"]))
    undated = sorted((r for r in rows if not r.get("end")), key=lambda r: (r.get("reg") or "", r["title"]), reverse=True)
    body = "".join(gonggo_row(r, today, show_org) for r in dated + undated)
    return ('<table class="radar gtab"><thead><tr><th>남은 날</th><th>공고</th><th>마감</th></tr></thead>'
            f'<tbody>{body}</tbody></table>')


def gonggo_group(gid: str, name: str, rows: list[dict], today: str, show_org: bool = False) -> str:
    return (f'<details class="ggrp" id="{gid}"><summary>{e(name)} <span class="gcnt">{len(rows)}</span>건</summary>'
            f'{gonggo_table(rows, today, show_org)}</details>')


def render_gonggo(g: dict) -> str:
    today = g["date"]
    t = dt.date.fromisoformat(today)
    items = [i for i in g["items"] if not (i.get("end") and i["end"] < today)]
    week = (t + dt.timedelta(days=7)).isoformat()
    since = (t - dt.timedelta(days=7)).isoformat()
    urgent = [i for i in items if i.get("end") and i["end"] <= week]
    fresh = [i for i in items if (i.get("reg") or "") >= since]

    central = [i for i in items if i["src"] != "kstartup" and i["level"] == "중앙부처"]
    local = [i for i in items if i["src"] != "kstartup" and i["level"] == "지자체"]
    startup = [i for i in items if i["src"] == "kstartup"]

    def bucket(rows: list[dict], key: str) -> list[tuple[str, list[dict]]]:
        m: dict[str, list[dict]] = {}
        for r in rows:
            m.setdefault(r.get(key) or "기타", []).append(r)
        return sorted(m.items(), key=lambda kv: (-len(kv[1]), kv[0]))

    central_b, local_b, startup_b = bucket(central, "org"), bucket(local, "region"), bucket(startup, "level")

    def chips(prefix: str, buckets: list[tuple[str, list[dict]]]) -> str:
        return "".join(f'<a href="#{prefix}{n}">{e(name)} <b>{len(rows)}</b></a>' for n, (name, rows) in enumerate(buckets, 1))

    def groups(prefix: str, buckets: list[tuple[str, list[dict]]]) -> str:
        return "".join(gonggo_group(f"{prefix}{n}", name, rows, today) for n, (name, rows) in enumerate(buckets, 1))

    fields = bucket(items, "field")
    f_opts = "".join(f'<option value="{e(n)}">{e(n)} ({len(r)})</option>' for n, r in fields)
    g_opts = (f'<option value="g:중앙부처">중앙부처 전체 ({len(central)})</option>'
              f'<option value="g:지자체">지자체 전체 ({len(local)})</option>'
              f'<option value="g:창업(K-Startup)">창업(K-Startup) ({len(startup)})</option>'
              '<optgroup label="시도별">'
              + "".join(f'<option value="o:{e(n)}">{e(n)} ({len(r)})</option>' for n, r in local_b)
              + '</optgroup><optgroup label="부처별">'
              + "".join(f'<option value="o:{e(n)}">{e(n)} ({len(r)})</option>' for n, r in central_b)
              + "</optgroup>")

    srcs = " · ".join(
        f'<a href="{e(s["url"])}" rel="noopener" target="_blank">{e(s["name"])}</a> {s["collected"]:,}건' for s in g["sources"]
    )
    dup = g.get("duplicates_removed", 0)
    body = f"""<article class="issue gonggo" data-date="{e(today)}">
<p class="meta">공고 전체 · {kdate(today)} · 기준 {e(g['updated'])}</p>
<h1>정부·지자체 사업공고 전체</h1>
<p class="lead">중앙부처와 17개 시도, 창업·연구개발 분야에서 지금 접수 중인 공고 {len(items):,}건을 소관별로 정리했습니다. 공고명을 누르면 원문으로 이동합니다.</p>
<section><h2>한눈에</h2><div class="nums">
<div class="num"><div class="v">{len(items):,}건</div><div class="l">접수 중 공고</div><div class="n">중앙부처 {len(central):,} · 지자체 {len(local):,} · 창업(K-Startup) {len(startup):,}</div></div>
<div class="num"><div class="v">{len(urgent):,}건</div><div class="l">7일 안에 마감</div><div class="n">{gdate(today, t.year)}부터 {gdate(week, t.year)}까지 마감하는 공고</div></div>
<div class="num"><div class="v">{len(fresh):,}건</div><div class="l">최근 7일 새 공고</div><div class="n">{gdate(since, t.year)} 이후 등록된 공고</div></div>
</div></section>
<section id="gfind"><h2>찾기</h2>
<div class="gfilter">
<input type="search" id="gq" placeholder="공고명·기관 검색 (예: 스마트공장, 수출, 횡성)" aria-label="공고 검색">
<select id="gg" aria-label="소관"><option value="">소관 전체</option>{g_opts}</select>
<select id="gf" aria-label="분야"><option value="">분야 전체</option>{f_opts}</select>
<select id="gd" aria-label="마감"><option value="">마감 전체</option><option value="7">7일 안에 마감</option><option value="30">30일 안에 마감</option><option value="dated">마감일이 정해진 공고</option><option value="open">상시·예산 소진 시까지</option></select>
<label><input type="checkbox" id="gn"> 최근 7일 새 공고만</label>
</div>
<p class="muted" id="gstat">소관 이름을 누르면 목록이 펼쳐집니다. 검색하거나 조건을 고르면 맞는 공고만 보입니다.</p>
</section>
<section id="urgent"><h2>7일 안에 마감</h2>
<details class="ggrp" id="g-urgent" open><summary>마감 임박 <span class="gcnt">{len(urgent)}</span>건</summary>{gonggo_table(urgent, today, True)}</details></section>
<section id="central"><h2>중앙부처 {len(central):,}건</h2>
<p class="gchips">{chips('c', central_b)}</p>{groups('c', central_b)}</section>
<section id="local"><h2>지자체 {len(local):,}건</h2>
<p class="gchips">{chips('l', local_b)}</p>{groups('l', local_b)}</section>
<section id="startup"><h2>창업지원(K-Startup) {len(startup):,}건</h2>
<p class="muted">K-Startup에 올라온 모집 중 공고입니다. 운영 주체별로 나눴습니다.</p>{groups('s', startup_b)}</section>
<section><h2>수집 기준</h2><ul>
<li>출처: {srcs}. 같은 공고가 여러 곳에 올라온 {dup}건은 하나만 남겼습니다.</li>
<li>각 사이트에서 '접수 중·모집 중'으로 표시된 공고만 담았습니다. 마감일이 지난 공고는 자동으로 빠집니다.</li>
<li>마감 칸의 '예산 소진시까지', '상시 접수' 등은 원문 표기를 그대로 옮긴 것입니다. 신청 자격과 정확한 마감 시각은 반드시 공고문에서 확인하십시오.</li>
<li>나라장터 입찰공고와 개인 대상 복지 사업은 담지 않았습니다. 평일 아침 회차 발행 때 함께 갱신합니다.</li>
</ul></section>
</article>"""
    desc = f"중앙부처·17개 시도·창업·연구개발 분야 접수 중 공고 {len(items):,}건을 소관별·마감일순으로 정리했습니다. 기준 {g['updated']}"
    return page(f"정부·지자체 사업공고 전체 — {BRAND}", body, desc, SITE_URL + GONGGO_PATH,
                head_extra='<script defer src="/assets/gonggo.js"></script>\n')


def render_index(issues: list[dict]) -> str:
    latest = issues[0]
    rest = "".join(
        f'<li><a href="{issue_path(i["date"])}">{kdate(i["date"])} · {e(i["headline"])}</a></li>' for i in issues[1:20]
    )
    more = f'<section><h2>지난 호</h2><ul class="list">{rest}</ul><p><a href="/archive/">전체 아카이브 →</a></p></section>' if rest else ""
    intro = f'<p class="tagline">{TAGLINE}</p>'
    body = intro + render_issue_body(latest).replace("<h1>", f'<h1><a href="{issue_path(latest["date"])}">', 1).replace("</h1>", "</a></h1>", 1) + more
    return page(f"{BRAND} — {TAGLINE}", body)


def render_archive(issues: list[dict]) -> str:
    items = "".join(
        f'<li><span class="muted">제{i["issue_no"]}호 · {kdate(i["date"])}</span><br><a href="{issue_path(i["date"])}">{e(i["headline"])}</a></li>'
        for i in issues
    )
    return page(f"아카이브 — {BRAND}", f'<h1>아카이브</h1><ul class="list">{items}</ul>', canonical=SITE_URL + "/archive/")


def subscribe_block() -> str:
    privacy = ("수집 항목은 이메일(필수)과 이름·소속(선택)이며, 메일 발송 목적에만 쓰고 구독 해지 시 발송을 멈춥니다. "
               "신청하시면 확인 메일이 가며, 메일 안의 버튼을 눌러야 구독이 시작됩니다. 메일 하단 링크로 언제든 해지할 수 있습니다.")
    if SUBSCRIBE_APP:
        return f'<p><a class="btn" href="{SUBSCRIBE_PATH}">무료 구독 신청</a></p><p class="muted">{privacy}</p>'
    return (f'<p>구독 신청 양식은 준비 중입니다. 먼저 받아 보고 싶으시면 <a href="mailto:{CONTACT}?subject=모닝 레이더 구독 신청">{CONTACT}</a>로 '
            f'이름과 이메일을 보내 주십시오.</p><p class="muted">{privacy}</p>')


def render_subscribe() -> str:
    """/subscribe/ — 구독 웹앱으로 넘겨 주는 고정 주소. 웹앱 주소가 바뀌어도 사이트 링크는 그대로 둔다."""
    if not SUBSCRIBE_APP:
        return page(f"구독 — {BRAND}", '<h1>구독 신청</h1><p>구독 양식을 준비 중입니다. <a href="/about/">소개·구독</a>을 확인하십시오.</p>',
                    canonical=SITE_URL + SUBSCRIBE_PATH)
    url = e(SUBSCRIBE_APP)
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>구독 신청 — {BRAND}</title>
<meta http-equiv="refresh" content="0; url={url}">
<link rel="canonical" href="{SITE_URL}{SUBSCRIBE_PATH}">
<link rel="stylesheet" href="/assets/style.css">
</head><body><main class="wrap"><p>구독 신청 양식으로 이동합니다. 이동하지 않으면 <a href="{url}">여기</a>를 누르십시오.</p></main></body></html>
"""


def stats_block() -> str:
    """방문 통계 수집 고지(/about/#stats). 측정 ID가 없으면 싣지 않는다."""
    if not GA_ID:
        return ""
    return """<section id="stats"><h2>방문 통계 안내</h2><ul>
<li>이 사이트와 www.huntbae.com은 Google 애널리틱스로 방문 통계를 수집합니다. 어떤 글이 많이 읽히는지 알아 편집에 반영하기 위한 것입니다.</li>
<li>수집하는 것은 방문한 페이지, 머문 시간, 들어온 경로(검색·메일·링크), 대략적인 지역, 기기 종류입니다. 이름·이메일 같은 개인을 알아볼 수 있는 정보는 수집하지 않으며, 구독자 명단과 연결하지도 않습니다.</li>
<li>이를 위해 브라우저에 쿠키가 저장됩니다. 메일에서 넘어오는 링크에는 "메일에서 온 방문"임을 나타내는 표식이 붙지만 누가 눌렀는지는 담기지 않습니다.</li>
<li>집계에서 빠지려면 <a href="/?notrack=1">이 링크</a>를 한 번 누르십시오(해당 브라우저에 적용, <a href="/?notrack=0">다시 포함</a>). Google이 제공하는 <a href="https://tools.google.com/dlpage/gaoptout" rel="noopener" target="_blank">차단 부가기능</a>을 쓰셔도 됩니다.</li></ul></section>"""


def render_about() -> str:
    body = f"""<article class="issue">
<h1>{BRAND} 소개</h1>
<p class="lead">{BRAND}는 평일 아침, 전날까지 나온 경제·테크·모빌리티 뉴스와 정부 공고를 골라 경영자가 할 일과 함께 정리하는 브리핑입니다.</p>
<section><h2>무엇을 담나요</h2><ul>
<li>오늘의 숫자 3개와 시장 지표</li>
<li>경제·시장, 테크·AI, 모빌리티·스마트시티 주요 소식과 “우리 회사는” 한 줄</li>
<li>지원사업·입찰·의견수렴 공고의 마감 D-day</li>
{'<li>정부·지자체 접수 중 공고 전체 목록(<a href="' + GONGGO_PATH + '">공고</a>). 기업마당·K-Startup·IRIS 기준으로 평일 아침 갱신합니다.</li>' if GONGGO else ''}
<li>이번 주 경영자 체크리스트</li></ul></section>
<section><h2>편집 원칙</h2><ul>
<li>전날 24시까지의 정보를 기준으로 하며, 새벽 속보는 따로 표시합니다.</li>
<li>모든 항목에 출처와 원문 링크를 답니다. 기사 문장은 옮기지 않고 새로 씁니다.</li>
<li>정책은 사실과 경영 영향만 쓰고, 정치적 평가는 하지 않습니다.</li>
<li>오류는 이 웹 페이지에서 고치고 정정 사실을 표시합니다.</li></ul></section>
<section><h2>메일로 받기</h2>
{subscribe_block()}</section>
{stats_block()}
<section><h2>발행인</h2><p>{e(PUBLISHER)} · <a href="{HOME}">huntbae.com</a> · <a href="mailto:{CONTACT}">{CONTACT}</a></p></section>
</article>"""
    return page(f"소개·구독 — {BRAND}", body, canonical=SITE_URL + "/about/")


# --------------------------------------------------------------------- RSS
def render_feed(issues: list[dict]) -> str:
    def rfc822(iso: str) -> str:
        d = dt.datetime.fromisoformat(iso + "T06:00:00+09:00")
        return d.strftime("%a, %d %b %Y %H:%M:%S +0900")

    items = "".join(
        f"""<item><title>{e(i['headline'])}</title><link>{SITE_URL}{issue_path(i['date'])}</link>
<guid isPermaLink="true">{SITE_URL}{issue_path(i['date'])}</guid><pubDate>{rfc822(i['date'])}</pubDate>
<description>{e(i['lead'])}</description></item>"""
        for i in issues[:30]
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>{BRAND}</title><link>{SITE_URL}/</link><description>{e(TAGLINE)}</description><language>ko</language>
{items}
</channel></rss>
"""


# -------------------------------------------------------------- mail digest
def utm(url: str, date: str, content: str) -> str:
    """메일에서 사이트로 오는 링크에 출처 표식을 붙인다(누가 눌렀는지는 담지 않는다)."""
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}utm_source=newsletter&utm_medium=email&utm_campaign=morning-radar-{date}&utm_content={content}"


def render_mail(issue: dict) -> str:
    """메일 클라이언트용 요약판. 표 레이아웃 + 인라인 스타일만 쓴다.

    {{UNSUBSCRIBE_URL}} 은 Apps Script가 구독자별 해지 링크로 바꾼다.
    """
    url = SITE_URL + issue_path(issue["date"])
    font = "font-family:'Apple SD Gothic Neo','Malgun Gothic',sans-serif;"
    nums = "".join(
        f'<td width="33%" valign="top" style="padding:10px;border:1px solid #e3e6ec;{font}">'
        f'<div style="font-size:22px;font-weight:700;color:#1f3864">{e(n["value"])}</div>'
        f'<div style="font-size:13px;color:#333;margin-top:2px">{e(n["label"])}</div></td>'
        for n in issue["numbers"]
    )
    mkt = "".join(
        f'<tr><td style="padding:4px 0;{font}font-size:14px;color:#333">{e(m["name"])}</td>'
        f'<td align="right" style="padding:4px 0;{font}font-size:14px;color:#111">{e(m["value"])}</td>'
        f'<td align="right" style="padding:4px 0 4px 10px;{font}font-size:13px;color:{"#c00000" if m.get("dir") == "up" else "#2f5597"}">{e(m["change"])}</td></tr>'
        for m in issue["market"]
    )
    secs = []
    for sec in issue["sections"]:
        rows = []
        for n, it in enumerate(sec["items"], 1):
            more = (
                f'<p style="margin:4px 0 0;{font}font-size:13px"><a href="{e(utm(url, issue["date"], "more-" + sec["id"] + "-" + str(n)))}#{e(sec["id"])}-{n}" style="color:#4472c4">파급효과 분석 더보기 &rarr;</a></p>'
                if it.get("impact") else ""
            )
            rows.append(
                f'<p style="margin:14px 0 4px;{font}font-size:16px;font-weight:700;color:#111">{e(it["title"])}</p>'
                f'<p style="margin:0 0 4px;{font}font-size:14px;line-height:1.6;color:#333">{e(it["body"][0])}</p>'
                f'<p style="margin:0;{font}font-size:13px;line-height:1.6;color:#1f3864"><strong>우리 회사는</strong> {e(it["so_what"])}</p>'
                + more
            )
        secs.append(
            f'<tr><td style="padding:18px 24px 0;{font}"><p style="margin:0;font-size:12px;font-weight:700;color:#4472c4;letter-spacing:1px">{e(sec["title"])}</p>{"".join(rows)}</td></tr>'
        )
    radar = "".join(
        f'<tr><td width="64" style="padding:4px 0;{font}font-size:13px;font-weight:700;color:#c00000">{dday(issue["date"], r.get("deadline"))}</td>'
        f'<td style="padding:4px 0;{font}font-size:14px"><a href="{e(r["url"])}" style="color:#1f3864">{e(r["title"])}</a></td></tr>'
        for r in issue["radar"]
    )
    chk = "".join(f'<li style="margin:2px 0">{e(c)}</li>' for c in issue["checklist"])
    breaking = (
        f'<tr><td style="padding:12px 24px 0;{font}font-size:14px;color:#c00000"><strong>05시 기준 속보</strong> {e(issue["breaking"])}</td></tr>'
        if issue.get("breaking")
        else ""
    )
    sample = " (견본)" if issue.get("sample") else ""
    gonggo_mail = (
        f'<p style="margin:8px 0 0;{font}font-size:13px"><a href="{e(utm(SITE_URL + GONGGO_PATH, issue["date"], "gonggo"))}" style="color:#4472c4">정부·지자체 접수 중 공고 전체 보기 &rarr;</a></p>'
        if GONGGO else ""
    )
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>[{BRAND}] {short(issue['date'])} {e(issue['headline'])}</title></head>
<body style="margin:0;padding:0;background:#f3f4f7">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f7"><tr><td align="center" style="padding:16px 8px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff;border:1px solid #e3e6ec">
<tr><td style="padding:20px 24px 0;{font}">
<p style="margin:0;font-size:13px;color:#4472c4;font-weight:700">{BRAND} · 제{issue['issue_no']}호{sample}</p>
<p style="margin:4px 0 0;font-size:12px;color:#777">{kdate(issue['date'])} · 기준 {e(issue['cutoff'])}</p>
<h1 style="margin:12px 0 8px;font-size:21px;line-height:1.4;color:#111">{e(issue['headline'])}</h1>
<p style="margin:0;font-size:14px;line-height:1.6;color:#333">{e(issue['lead'])}</p></td></tr>
{breaking}
<tr><td style="padding:16px 24px 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>{nums}</tr></table></td></tr>
<tr><td style="padding:16px 24px 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">{mkt}</table></td></tr>
{''.join(secs)}
<tr><td style="padding:18px 24px 0;{font}"><p style="margin:0 0 6px;font-size:12px;font-weight:700;color:#4472c4;letter-spacing:1px">공고·마감 레이더</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{radar}</table>{gonggo_mail}</td></tr>
<tr><td style="padding:18px 24px 0;{font}"><p style="margin:0 0 6px;font-size:12px;font-weight:700;color:#4472c4;letter-spacing:1px">경영자 체크리스트</p>
<ul style="margin:0;padding-left:18px;font-size:14px;line-height:1.6;color:#333">{chk}</ul></td></tr>
<tr><td align="center" style="padding:22px 24px"><a href="{e(utm(url, issue['date'], 'cta'))}" style="display:inline-block;padding:12px 22px;background:#1f3864;color:#ffffff;text-decoration:none;font-size:15px;font-weight:700;{font}">웹에서 전문과 출처 보기</a></td></tr>
<tr><td style="padding:14px 24px 20px;border-top:1px solid #e3e6ec;{font}font-size:12px;line-height:1.6;color:#777">
발행: {e(PUBLISHER)} · {CONTACT} · <a href="{e(utm(HOME, issue['date'], 'footer-home'))}" style="color:#777">huntbae.com</a><br>
요약은 발행인이 새로 쓴 글이며 수치는 웹 전문에 표기한 출처 기준입니다. 투자 권유가 아닙니다.<br>
더 이상 받지 않으시려면 <a href="{{{{UNSUBSCRIBE_URL}}}}" style="color:#777">수신거부</a>를 눌러 주십시오. To unsubscribe, <a href="{{{{UNSUBSCRIBE_URL}}}}" style="color:#777">click here</a>.
</td></tr>
</table></td></tr></table>
</body></html>
"""


# ----------------------------------------------------------------- sitemap
def render_sitemap(issues: list[dict]) -> str:
    urls = [(SITE_URL + "/", issues[0]["date"]), (SITE_URL + "/archive/", issues[0]["date"]), (SITE_URL + "/about/", None)]
    if GONGGO:
        urls.append((SITE_URL + GONGGO_PATH, GONGGO["date"]))
    urls += [(SITE_URL + issue_path(i["date"]), i["date"]) for i in issues]
    rows = ""
    for u, d in urls:
        lastmod = "<lastmod>" + d + "</lastmod>" if d else ""
        rows += "<url><loc>" + e(u) + "</loc>" + lastmod + "</url>\n"
    head = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    return head + rows + "</urlset>\n"


# --------------------------------------------------------------------- main
def write(rel: str, text: str) -> None:
    out = ROOT / rel.lstrip("/")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")


def main() -> int:
    issues = load_issues()
    if not issues:
        print("no issues", file=sys.stderr)
        return 1
    for i in issues:
        canonical = SITE_URL + issue_path(i["date"])
        title = f"[{BRAND}] {short(i['date'])} {i['headline']}"
        write(issue_path(i["date"]) + "index.html", page(title, render_issue_body(i), i["lead"], canonical))
        write(f"/mail/{i['date']}.html", render_mail(i))
    write("/index.html", render_index(issues))
    write("/archive/index.html", render_archive(issues))
    write("/about/index.html", render_about())
    write("/subscribe/index.html", render_subscribe())
    if GONGGO:
        write(GONGGO_PATH + "index.html", render_gonggo(GONGGO))
    write("/feed.xml", render_feed(issues))
    write("/sitemap.xml", render_sitemap(issues))
    write("/robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    print(f"built {len(issues)} issue(s); latest {issues[0]['date']}"
          + (f"; gonggo {len(GONGGO['items'])} item(s) as of {GONGGO['updated']}" if GONGGO else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
