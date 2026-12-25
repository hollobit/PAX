"""AX혁신 스토어 동기화(scripts/sync_axstore.py) — 대조·출처 주소·익명화."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import sync_axstore as ax  # noqa: E402
from pax.schema import validate_case  # noqa: E402


def _case(cid, **kw):
    base = {"id": cid, "date": "2026-12-01", "collected_at": "2026-12-01", "source": "kakao",
            "link": None, "org": "기관", "org_type": "공직 개인", "title": "t", "summary": "s", "tags": ["a"]}
    return {**base, **kw}


def test_repo_key_maps_store_ip_to_gitlab_path():
    assert ax.repo_key("http://114.110.156.144/NS/Repo") == "ns/repo"
    assert ax.repo_key("https://gitlab.aigov.go.kr/ns/repo.git") == "ns/repo"
    assert ax.repo_key("https://example.com/ns/repo") is None


def test_institution_drops_personal_name():
    assert ax.institution("행정안전부 홍길동") == "행정안전부"
    assert ax.institution("서울특별시 광진구 김철수") == "서울특별시 광진구"
    assert ax.institution("홍길동") == ""           # 이름만 있으면 버린다
    assert ax.institution("국립농업과학원") == "국립농업과학원"


def test_match_and_annotate_are_pure():
    cases = [_case("a", link="https://gitlab.aigov.go.kr/ns/tool"), _case("b")]
    projects = [{"id": 7, "webUrl": "http://114.110.156.144/ns/tool"}, {"id": 8, "webUrl": "http://114.110.156.144/x/y"}]
    matched = ax.match(projects, cases)
    assert matched == {"7": "a"}
    new, changed = ax.annotate(cases, {"a": "7"})
    assert changed == 1 and new[0]["axstore_url"] == "https://axstore.aigov.go.kr/#/app/7"
    assert "axstore_url" not in cases[0]  # 원본은 그대로


def test_summary_has_source_and_no_names():
    cases = [_case("a", link="https://gitlab.aigov.go.kr/ns/tool", axstore_url="https://axstore.aigov.go.kr/#/app/7")]
    projects = [{"id": 7, "webUrl": "http://114.110.156.144/ns/tool", "namespace": "통일부 홍길동", "field": "공공행정"},
                {"id": 8, "webUrl": "http://114.110.156.144/x/y", "namespace": "통일부 김영희", "field": "민원"}]
    s = ax.summarize({"meta": {}}, projects, ax.match(projects, cases), cases, "snap")
    assert s["source"]["url"] == "https://axstore.aigov.go.kr/"
    assert s["in_pax"] == 1 and s["not_in_pax"] == 1 and s["pax_with_axstore"] == 1
    assert s["orgs"] == [{"org": "통일부", "listed": 2, "in_pax": 1}]
    assert "홍길동" not in str(s) and "김영희" not in str(s)


def test_schema_axstore_source_requires_store_url_and_repo_link():
    ok = _case("0123456789abcdef", source="axstore", link="https://gitlab.aigov.go.kr/ns/tool",
               axstore_url="https://axstore.aigov.go.kr/#/app/9")
    assert validate_case(ok) == []
    assert validate_case({**ok, "axstore_url": None})
    assert validate_case({**ok, "link": None})
    assert validate_case(_case("d", axstore_url="https://evil.example/#/app/1"))
