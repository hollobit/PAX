#!/usr/bin/env python3
"""사례 대상 URL의 생존과 저장소 유지보수 상태를 점검해 cases.json에 기록한다.

- link_ok: 대상 URL(case_url 우선, 없으면 link)이 응답하는가 (HEAD→GET 폴백)
- maintenance: 저장소 최근 활동 기준 활발(≤60일)/정체(≤180일)/방치(>180일)
- health_checked: 점검일

로드맵 1-6: "이미 안 되는 도구가 정상처럼 보이는" 구조의 해소.
사용: python3 scripts/check_health.py  (전건 재점검 — 주 1회 권장)
"""
import concurrent.futures
import datetime
import re
import urllib.parse


from pax.jsonio import read_json, write_json  # noqa: E402
from pax.http import curl, curl_json, gh_api  # noqa: E402
from pax.ledger import require_valid_cases  # noqa: E402
from pax.timeutil import kst_today  # noqa: E402


CASES = "data/cases.json"
ACTIVE_DAYS, STALE_DAYS = 60, 180
# 링크 생존 확인은 사례 수만큼 돈다 — 공통 재시도(2회·20초)를 그대로 쓰면 죽은 링크 하나에 80초 가까이 걸린다.
# 한 번만 더 시도하고 10초에 끊는다(HEAD·GET 두 방식 합쳐 최악 40초 남짓).
LINK_TIMEOUT_S, LINK_RETRIES = 10, 1


# 406(Not Acceptable)은 서버가 응답했다는 뜻 — MCP 엔드포인트는 SSE Accept 없는 요청에 406을 준다.
# CF_CHALLENGE는 내부 표식: Cloudflare가 자동 요청에 봇 확인 화면(403 + cf-mitigated: challenge)을 준 경우 —
# 사람이 브라우저로 열면 열리는 살아 있는 사이트다(chatgpt.site 등, 2026-12-07 주간 점검 오탐 17건).
CF_CHALLENGE = 1403
ALIVE_EXTRA = {406, CF_CHALLENGE}


def alive(code: int) -> bool:
    return 200 <= code < 400 or code in ALIVE_EXTRA


def parse_status(out: str) -> int:
    """curl -w 출력 "코드|cf-mitigated 값"을 상태 코드로. Cloudflare 봇 확인 화면이면 CF_CHALLENGE."""
    code_s, _, mitigated = out.strip().partition("|")
    try:
        code = int(code_s or 0)
    except ValueError:
        return 0
    if code == 403 and mitigated.strip().lower() == "challenge":
        return CF_CHALLENGE
    return code


def http_status(url: str) -> int:
    code = 0
    for method in (["-I"], []):  # HEAD 먼저, 성공이 아니면 GET — HEAD에만 404를 주는 서버가 있다(2026-11-23)
        r = curl(url, "-o", "/dev/null", "-w", "%{http_code}|%header{cf-mitigated}", *method,
                 timeout=LINK_TIMEOUT_S, retries=LINK_RETRIES)
        code = parse_status((r.stdout or "") if r else "")
        if alive(code):
            return code
    return code


def repo_activity(url: str):
    """저장소 (최근 활동 ISO, 스타 수) 또는 (None, None)."""
    m = re.match(r"https://github\.com/([\w.\-]+/[\w.\-]+)", url)
    if m:
        info = gh_api(f"repos/{m.group(1)}", jq="{p: .pushed_at, s: .stargazers_count}")
        if isinstance(info, dict):
            return info.get("p"), info.get("s")
        return None, None  # 한 저장소의 실패가 주간 점검 전체를 멈추지 않게
    m = re.match(r"https://gitlab\.aigov\.go\.kr/([\w.\-/]+?)/?$", url)
    if m:
        pid = urllib.parse.quote(m.group(1), safe="")
        info = curl_json(f"https://gitlab.aigov.go.kr/api/v4/projects/{pid}", timeout=12)
        if isinstance(info, dict):
            return info.get("last_activity_at"), info.get("star_count")
        return None, None
    return None, None


def check_case(c):
    target = c.get("case_url") or c.get("link")
    if not target:
        return c["id"], None, None, {}
    code = http_status(target)
    link_ok = alive(code)
    maint = None
    stars = {}  # 플랫폼별 스타 — 미러 사례는 양쪽이 다르다
    for u in (c.get("link"), c.get("case_url"), c.get("mirror_url")):
        if not u:
            continue
        platform = ("github" if "github.com/" in u
                    else "gitlab" if "gitlab.aigov" in u else None)
        if not platform or platform in stars:
            continue
        ts, s = repo_activity(u)
        if s is not None:
            stars[platform] = s
        if ts and maint is None:
            age = (datetime.datetime.now(datetime.timezone.utc)
                   - datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))).days
            maint = "활발" if age <= ACTIVE_DAYS else ("정체" if age <= STALE_DAYS else "방치")
    return c["id"], link_ok, maint, stars


def main():
    data = read_json(CASES)
    cases = data["cases"]
    today = kst_today().isoformat()
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        results = {cid: (ok, maint, stars) for cid, ok, maint, stars in ex.map(check_case, cases)}
    dead = active = stale = idle = 0
    for c in cases:
        ok, maint, stars = results.get(c["id"], (None, None, {}))
        if stars:
            if "github" in stars:
                c["stars_github"] = stars["github"]
            if "gitlab" in stars:
                c["stars_gitlab"] = stars["gitlab"]
            # 하위 호환: 대표 스타는 GitHub 우선
            c["stars"] = stars.get("github", stars.get("gitlab"))
        if ok is None:
            continue
        c["link_ok"] = ok
        c["health_checked"] = today
        if maint:
            c["maintenance"] = maint
            active += maint == "활발"; stale += maint == "정체"; idle += maint == "방치"
        if not ok:
            dead += 1
            print(f"  링크 끊김: {c['title'][:40]} ← {c.get('case_url') or c.get('link')}")
    require_valid_cases(data)  # 원장 전체를 다시 쓰기 전에 — 한 건이라도 깨졌으면 쓰지 않는다
    write_json(CASES, data)
    print(f"점검 완료 — 끊김 {dead}건 / 유지보수: 활발 {active}·정체 {stale}·방치 {idle}")


if __name__ == "__main__":
    main()
