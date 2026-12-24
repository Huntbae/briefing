#!/usr/bin/env python3
"""정부·지자체 사업공고 수집기.

접수 중인 공고를 아래 세 곳에서 모두 모아 data/gonggo.json 으로 저장한다.
  - 기업마당(bizinfo.go.kr)   중앙부처·17개 시도 지원사업 공고
  - K-Startup(k-startup.go.kr) 창업지원 사업공고
  - IRIS(iris.go.kr)          범부처 국가 연구개발(R&D) 사업공고

외부 패키지 없이 표준 라이브러리만 쓴다. 실행: python3 -I collect_gonggo.py
수집 건수가 비정상적으로 적으면(사이트 장애 등) 기존 파일을 덮어쓰지 않고 오류로 끝낸다.

기업마당은 쪽을 쉬지 않고 연달아 요청하면 접속이 한동안 막힌다(2026-12-24·25 사례).
그래서 쪽마다 몇 초씩 쉬며 천천히 받는다. 전체 수집에 5분 안팎이 걸린다.
중간에 막히면 여러 번 두드리지 않고 한 번만 다시 시도한 뒤 오류로 끝낸다.
"""
from __future__ import annotations

import datetime as dt
import html
import http.cookiejar
import json
import pathlib
import random
import re
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "data" / "gonggo.json"
KST = dt.timezone(dt.timedelta(hours=9))
UA = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9",
}
MIN_BIZINFO = 300  # 이보다 적게 모이면 수집 실패로 본다
BIZ_PAUSE = (2.5, 4.0)  # 기업마당 쪽 사이 쉬는 시간(초) 범위
BIZ_RETRY_WAIT = 45  # 기업마당 쪽이 실패했을 때 한 번 다시 시도하기 전 기다리는 시간(초)

# 브라우저처럼 쿠키를 유지한다(쪽마다 새 방문자로 보이지 않게)
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

REGION_SHORT = {
    "서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천",
    "광주광역시": "광주", "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종",
    "경기도": "경기", "강원특별자치도": "강원", "충청북도": "충북", "충청남도": "충남",
    "전북특별자치도": "전북", "전라북도": "전북", "전라남도": "전남", "경상북도": "경북",
    "경상남도": "경남", "제주특별자치도": "제주", "전남광주통합특별시": "전남광주",
}


def fetch(url: str, data: bytes | None = None, tries: int = 3, wait: float | None = None,
          referer: str | None = None, timeout: int = 40) -> str:
    last = None
    for n in range(tries):
        try:
            headers = dict(UA)
            if referer:
                headers["Referer"] = referer
            if data is not None:
                headers["X-Requested-With"] = "XMLHttpRequest"
                headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
            req = urllib.request.Request(url, data=data, headers=headers)
            with OPENER.open(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as ex:  # noqa: BLE001 - 재시도 후 마지막 오류를 올린다
            last = ex
            if n + 1 < tries:
                time.sleep(wait if wait is not None else 2 + n * 3)
    raise RuntimeError(f"가져오기 실패: {url} ({last!r})")


def text(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(html.unescape(s))
    return re.sub(r"\s+", " ", s).strip()


def iso(s: str) -> str | None:
    m = re.search(r"(\d{4})[-.](\d{1,2})[-.](\d{1,2})", s or "")
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
    except ValueError:
        return None


# ------------------------------------------------------------------ 기업마당
def collect_bizinfo() -> list[dict]:
    base = "https://www.bizinfo.go.kr/sii/siia/selectSIIA200View.do?rows=15&schEndAt=N&cpage="
    items: dict[str, dict] = {}
    page, total_pages = 1, 1
    list_url = "https://www.bizinfo.go.kr/sii/siia/selectSIIA200View.do"
    while page <= total_pages and page <= 400:
        # 실패하면 한 번만, 충분히 기다렸다가 다시 시도한다(연달아 두드리면 차단이 길어진다)
        h = fetch(base + str(page), tries=2, wait=BIZ_RETRY_WAIT, referer=list_url, timeout=30)
        m = re.search(r"<tbody>(.*?)</tbody>", h, re.S)
        rows = re.split(r"<tr[^>]*>", m.group(1))[1:] if m else []
        got = 0
        for tr in rows:
            pid = re.search(r"pblancId=(PBLN_\d+)", tr)
            tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
            if not pid or len(tds) < 7:
                continue
            got += 1
            if page == 1 and got == 1:
                no = re.sub(r"\D", "", text(tds[0]))
                if no:
                    total_pages = (int(no) + 14) // 15
            period = text(tds[3])
            pm = re.fullmatch(r"(\d{4}-\d{2}-\d{2}) ~ (\d{4}-\d{2}-\d{2})", period)
            org = text(tds[4])
            local = bool(re.search(r"(시|도)$", org))
            items[pid.group(1)] = {
                "src": "bizinfo",
                "id": pid.group(1),
                "title": text(tds[2]),
                "field": text(tds[1]),
                "org": org,
                "agency": text(tds[5]),
                "level": "지자체" if local else "중앙부처",
                "region": REGION_SHORT.get(org, re.sub(r"(특별자치도|특별자치시|통합특별시|특별시|광역시|도)$", "", org)) if local else "전국",
                "start": pm.group(1) if pm else None,
                "end": pm.group(2) if pm else None,
                "period": period,
                "reg": iso(text(tds[6])),
                "url": "https://www.bizinfo.go.kr/sii/siia/selectSIIA200Detail.do?pblancId=" + pid.group(1),
            }
        if got == 0:
            break
        if page == 1 or page % 10 == 0 or page == total_pages:
            print(f"기업마당 {page}/{total_pages}쪽, 누적 {len(items)}건", file=sys.stderr, flush=True)
        page += 1
        if page <= total_pages:
            time.sleep(random.uniform(*BIZ_PAUSE))
    return list(items.values())


# ------------------------------------------------------------------ K-Startup
KS_LEVEL = {"공공": "중앙·공공기관", "지자체": "지자체", "민간": "민간", "교육": "대학"}


def collect_kstartup() -> list[dict]:
    base = "https://www.k-startup.go.kr/web/contents/bizpbanc-ongoing.do?page="
    items: dict[str, dict] = {}
    for page in range(1, 80):
        h = re.sub(r"<script.*?</script>", "", fetch(base + str(page)), flags=re.S)
        lis = re.split(r'<li class="notice"', h)[1:]
        before = len(items)
        for li in lis:
            sn = re.search(r"go_view\((\d+)\)", li)
            if not sn:
                continue
            flags = [(c.strip(), text(t)) for c, t in re.findall(r'<span class="flag([^"]*)">(.*?)</span>', li, re.S)]
            lists = [text(x) for x in re.findall(r'<span class="list">(.*?)</span>', li, re.S)]

            def get(key: str) -> str:
                return next((x[len(key):].strip() for x in lists if x.startswith(key)), "")

            others = [x for x in lists if not re.match(r"(등록일자|시작일자|마감일자|조회)", x)]
            sector = next((t for c, t in flags if c == "agency"), "")
            tm = re.search(r'<p class="tit">(.*?)</p>', li, re.S)
            end = iso(get("마감일자"))
            start = iso(get("시작일자"))
            items[sn.group(1)] = {
                "src": "kstartup",
                "id": sn.group(1),
                "title": text(tm.group(1)) if tm else "",
                "field": next((t for c, t in flags if c.startswith("type")), ""),
                "org": (others[1] if len(others) > 1 else (others[0] if others else "")),
                "agency": (others[1] if len(others) > 1 else (others[0] if others else "")),
                "level": KS_LEVEL.get(sector, sector or "기타"),
                "region": "",
                "start": start,
                "end": end,
                "period": f"{start or ''} ~ {end or ''}".strip(" ~") if (start or end) else "공고문 확인",
                "reg": iso(get("등록일자")),
                "url": "https://www.k-startup.go.kr/web/contents/bizpbanc-ongoing.do?schM=view&pbancSn=" + sn.group(1),
            }
        if not lis or len(items) == before:
            break
        time.sleep(random.uniform(0.8, 1.5))
    return list(items.values())


# ----------------------------------------------------------------------- IRIS
def collect_iris() -> list[dict]:
    url = "https://www.iris.go.kr/contents/retrieveBsnsAncmBtinSituList.do"
    items: dict[str, dict] = {}
    for page in range(1, 100):
        j = json.loads(fetch(url, data=f"pageIndex={page}&ancmPrg=ancmIng".encode()))
        for r in j.get("listBsnsAncmBtinSitu", []):
            start, end = iso(r.get("rcveStrDe", "")), iso(r.get("rcveEndDe", ""))
            items[r["ancmId"]] = {
                "src": "iris",
                "id": r["ancmId"],
                "title": text(r.get("ancmTl", "")),
                "field": "연구개발(R&D)",
                "org": text(r.get("blngGovdSeNm", "")),
                "agency": text(r.get("sorgnNm", "")),
                "level": "중앙부처",
                "region": "전국",
                "start": start,
                "end": end,
                "period": f"{start or ''} ~ {end or ''}".strip(" ~") if (start or end) else "공고문 확인",
                "reg": iso(r.get("ancmDe", "")),
                "url": "https://www.iris.go.kr/contents/retrieveBsnsAncmView.do?ancmPrg=ancmIng&ancmId=" + r["ancmId"],
            }
        if page >= j.get("paginationInfo", {}).get("totalPageCount", 1):
            break
    return list(items.values())


def norm(title: str) -> str:
    return re.sub(r"[\W_]+", "", title).lower()


def main() -> int:
    try:
        biz = collect_bizinfo()
    except Exception as ex:  # noqa: BLE001
        print(f"기업마당 수집 중 끊겼습니다. 저장하지 않습니다. 바로 다시 실행하지 마십시오(차단이 길어집니다). {ex}", file=sys.stderr)
        return 1
    if len(biz) < MIN_BIZINFO:
        print(f"기업마당 수집 건수가 너무 적습니다({len(biz)}건). 저장하지 않습니다.", file=sys.stderr)
        return 1
    errors = []
    try:
        ks = collect_kstartup()
    except Exception as ex:  # noqa: BLE001
        ks, _ = [], errors.append(f"K-Startup: {ex}")
    try:
        iris = collect_iris()
    except Exception as ex:  # noqa: BLE001
        iris, _ = [], errors.append(f"IRIS: {ex}")

    # 같은 공고가 여러 곳에 올라온 경우 기업마당 > IRIS > K-Startup 순으로 하나만 남긴다
    seen, items, dup = set(), [], 0
    for it in biz + iris + ks:
        key = norm(it["title"])
        if not it["title"] or key in seen:
            dup += 1
            continue
        seen.add(key)
        items.append(it)

    now = dt.datetime.now(KST)
    out = {
        "updated": now.strftime("%Y-%m-%d %H:%M KST"),
        "date": now.date().isoformat(),
        "sources": [
            {"id": "bizinfo", "name": "기업마당", "url": "https://www.bizinfo.go.kr/", "collected": len(biz),
             "note": "중앙부처·17개 시도 지원사업 공고(접수 중)"},
            {"id": "kstartup", "name": "K-Startup", "url": "https://www.k-startup.go.kr/", "collected": len(ks),
             "note": "창업지원 사업공고(모집 중)"},
            {"id": "iris", "name": "IRIS(범부처통합연구지원시스템)", "url": "https://www.iris.go.kr/", "collected": len(iris),
             "note": "국가 연구개발(R&D) 사업공고(접수 중)"},
        ],
        "duplicates_removed": dup,
        "errors": errors,
        "items": items,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"collected {len(items)} (bizinfo {len(biz)}, kstartup {len(ks)}, iris {len(iris)}, dup {dup}); errors: {errors or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
