"""AX혁신 스토어(axstore.aigov.go.kr) 목록 동기화 — 출처 표시와 현황 분석.

스토어는 공공 깃랩 저장소를 기관별로 소개하는 앱 목록이다(공개 조회 API `/api/projects`).
이 스크립트는
  1) 목록을 받아 비공개 스냅숏(data/private/axstore/projects-날짜.json)으로 남기고,
  2) 같은 저장소를 가리키는 PAX 사례에 `axstore_url`(스토어 앱 페이지)을 붙이며,
  3) 공개용 현황(site/data/axstore.json — 분야·기관 분포, PAX와 겹침)을 쓴다.
`--candidates 파일`을 주면 PAX에 없는 앱 목록을 비공개 파일로 따로 쓴다(선별 등재용).

스토어 `namespace`는 "기관 실명" 형태라, 공개 산출물에는 기관 부분만 쓰고 이름은 버린다.
네트워크가 안 되면 가장 최근 스냅숏으로 계속한다(후처리 전체를 멈추지 않는다).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pax.jsonio import read_json, write_json  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STORE = "https://axstore.aigov.go.kr/"
API = STORE + "api/projects"
APP_URL = STORE + "#/app/{id}"
SNAP_DIR = ROOT / "data/private/axstore"
CASES = ROOT / "data/cases.json"
OUT = ROOT / "site/data/axstore.json"
GITLAB_HOSTS = ("gitlab.aigov.go.kr", "114.110.156.144")
KST = timezone(timedelta(hours=9))
ORG_SUFFIX = re.compile(r"(부|처|청|원|시|군|구|도|공단|공사|센터|재단|위원회|학교|대학교|연구소|본부|관리소|사업소)$")
TOP_ORGS = 15


def repo_key(url: str | None) -> str | None:
    """공공 깃랩(또는 같은 경로의 GitHub) 저장소 주소 → 'ns/repo' 소문자. 아니면 None."""
    if not url:
        return None
    m = re.match(r"https?://([^/]+)/([^/#?]+)/([^/#?]+)", url.strip())
    if not m:
        return None
    host, ns, repo = m.group(1).lower(), m.group(2), m.group(3)
    if host not in GITLAB_HOSTS and host != "github.com":
        return None
    return f"{ns}/{repo.removesuffix('.git')}".lower()


def norm_url(url: str | None) -> str:
    return (url or "").strip().lower().rstrip("/").replace("http://", "https://")


def institution(namespace: str | None) -> str:
    """'행정안전부 홍길동' → '행정안전부'. 기관으로 보이는 부분이 없으면 ''(이름만 있는 경우 등)."""
    tokens = (namespace or "").split()
    if len(tokens) >= 2 and re.fullmatch(r"[가-힣]{2,4}", tokens[-1]):
        return " ".join(tokens[:-1])
    if len(tokens) == 1 and len(tokens[0]) >= 4 and ORG_SUFFIX.search(tokens[0]):
        return tokens[0]
    return ""


def gitlab_url(web_url: str) -> str:
    """스토어가 IP로 주는 깃랩 주소를 공개 도메인 주소로 바꾼다."""
    return re.sub(r"^https?://114\.110\.156\.144/", "https://gitlab.aigov.go.kr/", web_url or "")


def fetch(timeout: int = 60) -> dict:
    req = urllib.request.Request(API, headers={"User-Agent": "Mozilla/5.0 (PAX archive sync)",
                                               "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 — 고정 https 주소
        return json.loads(r.read().decode("utf-8"))


def load_store(src: Path | None, no_fetch: bool) -> tuple[dict, str]:
    if src:
        return read_json(src), src.name
    today = datetime.now(KST).strftime("%Y-%m-%d")
    if not no_fetch:
        try:
            doc = fetch()
            write_json(SNAP_DIR / f"projects-{today}.json", doc, compact=True)
            return doc, f"projects-{today}.json"
        except Exception as e:  # 네트워크·형식 오류 — 스냅숏으로 계속한다
            print(f"AX혁신 스토어 조회 실패({type(e).__name__}: {e}) — 최근 스냅숏 사용", file=sys.stderr)
    snaps = sorted(SNAP_DIR.glob("projects-*.json"))
    if not snaps:
        raise FileNotFoundError("스냅숏 없음")
    return read_json(snaps[-1]), snaps[-1].name


def index_cases(cases: list[dict]) -> tuple[dict[str, str], dict[str, str]]:
    by_repo: dict[str, str] = {}
    by_url: dict[str, str] = {}
    for c in cases:
        for k in ("link", "case_url", "mirror_url"):
            u = c.get(k)
            if not u:
                continue
            by_url.setdefault(norm_url(u), c["id"])
            key = repo_key(u)
            if key:
                by_repo.setdefault(key, c["id"])
    return by_repo, by_url


def match(projects: list[dict], cases: list[dict]) -> dict[str, str]:
    """스토어 앱 id → PAX 사례 id."""
    by_repo, by_url = index_cases(cases)
    out: dict[str, str] = {}
    for p in projects:
        cid = by_repo.get(repo_key(p.get("webUrl")) or "") or by_url.get(norm_url(gitlab_url(p.get("webUrl"))))
        if cid:
            out[str(p["id"])] = cid
    return out


def annotate(cases: list[dict], app_of_case: dict[str, str]) -> tuple[list[dict], int]:
    """사례에 axstore_url을 붙인 새 목록과 바뀐 건수. 스토어에서 사라진 앱의 주소는 그대로 둔다(이력)."""
    changed = 0
    out = []
    for c in cases:
        app = app_of_case.get(c["id"])
        url = APP_URL.format(id=app) if app else None
        if url and c.get("axstore_url") != url:
            out.append({**c, "axstore_url": url})
            changed += 1
        else:
            out.append(c)
    return out, changed


def summarize(doc: dict, projects: list[dict], matched: dict[str, str], cases: list[dict],
              snapshot: str) -> dict:
    meta = doc.get("meta") or {}
    in_pax = set(matched)
    fields: Counter = Counter()
    fields_in: Counter = Counter()
    orgs: Counter = Counter()
    orgs_in: Counter = Counter()
    status: Counter = Counter()
    for p in projects:
        pid = str(p["id"])
        f = p.get("field") or "미분류"
        fields[f] += 1
        org = institution(p.get("namespace"))
        if org:
            orgs[org] += 1
        if pid in in_pax:
            fields_in[f] += 1
            if org:
                orgs_in[org] += 1
        for s in p.get("status") or []:
            status[s] += 1
    counts = meta.get("counts") or {}
    return {
        "source": {"name": "AX혁신 스토어", "url": STORE, "api": API,
                   "store_synced_at": meta.get("syncedAt"), "snapshot": snapshot,
                   "note": "스토어 공개 조회 API 기준. 기관명은 스토어 등록 정보에서 기관 부분만 표시."},
        "repo_counts": {k: counts.get(k) for k in ("public", "internal", "private", "total")},
        "listed": len(projects),
        "in_pax": len(in_pax),
        "not_in_pax": len(projects) - len(in_pax),
        "pax_with_axstore": sum(1 for c in cases if c.get("axstore_url")),
        "pax_from_axstore": sum(1 for c in cases if c.get("source") == "axstore"),
        "fields": [{"field": f, "listed": n, "in_pax": fields_in.get(f, 0)} for f, n in fields.most_common()],
        "orgs": [{"org": o, "listed": n, "in_pax": orgs_in.get(o, 0)}
                 for o, n in orgs.most_common(TOP_ORGS) if n >= 2],
        "status": dict(status.most_common()),
    }


def candidates(projects: list[dict], matched: dict[str, str]) -> list[dict]:
    keep = ("id", "name", "description", "longDescription", "webUrl", "field", "status", "score",
            "starCount", "forkCount", "tags", "features", "useCases", "createdAt", "updatedAt", "readmeCheck")
    out = []
    for p in projects:
        if str(p["id"]) in matched:
            continue
        row = {k: p.get(k) for k in keep}
        row["org_hint"] = institution(p.get("namespace"))
        row["gitlab_url"] = gitlab_url(p.get("webUrl"))
        row["axstore_url"] = APP_URL.format(id=p["id"])
        out.append(row)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", type=Path, help="받아 둔 /api/projects 응답 파일(네트워크 대신)")
    ap.add_argument("--no-fetch", action="store_true", help="네트워크 없이 최근 스냅숏으로")
    ap.add_argument("--candidates", type=Path, help="PAX에 없는 앱 목록을 쓸 비공개 파일")
    args = ap.parse_args()
    try:
        doc, snapshot = load_store(args.src, args.no_fetch)
    except FileNotFoundError:
        print("AX혁신 스토어: 조회 실패·스냅숏 없음 — 건너뜀", file=sys.stderr)
        return 0
    projects = doc.get("projects") or []
    ledger = read_json(CASES)
    cases = ledger["cases"]
    matched = match(projects, cases)
    app_of_case = {cid: app for app, cid in matched.items()}
    new_cases, changed = annotate(cases, app_of_case)
    if changed:
        write_json(CASES, {**ledger, "cases": new_cases})
    summary = summarize(doc, projects, matched, new_cases, snapshot)
    prev = read_json(OUT) if OUT.exists() else None
    if prev != summary:
        write_json(OUT, summary)
    if args.candidates:
        write_json(args.candidates, candidates(projects, matched))
    print(f"AX혁신 스토어 {len(projects)}건 · PAX 겹침 {len(matched)}건 · 출처 주소 갱신 {changed}건"
          f" · 미등재 {len(projects) - len(matched)}건 ({snapshot})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
