from conftest import make_case
from pax.schema import validate_case


def test_valid_case_passes():
    assert validate_case(make_case()) == []


def test_missing_required_field_rejected():
    case = make_case()
    del case["org"]
    errors = validate_case(case)
    assert any("org" in e for e in errors)


def test_unknown_source_rejected():
    errors = validate_case(make_case(source="blog"))
    assert any("source" in e for e in errors)


def test_kakao_case_with_shared_https_link_passes():
    case = make_case(source="kakao", link="https://icaretok.nemc.or.kr/pec/")
    assert validate_case(case) == []


def test_kakao_case_with_non_https_link_rejected():
    errors = validate_case(make_case(source="kakao", link="http://data.go.kr/"))
    assert any("link" in e for e in errors)


def test_kakao_case_with_javascript_link_rejected():
    errors = validate_case(make_case(source="kakao", link="javascript:alert(1)"))
    assert any("link" in e for e in errors)


def test_kakao_case_with_null_link_passes():
    assert validate_case(make_case(source="kakao", link=None)) == []


def test_threads_link_must_be_threads_url():
    errors = validate_case(make_case(link="https://example.com/post/1"))
    assert any("link" in e for e in errors)


def test_threads_case_with_null_link_passes():
    # 작성자 요청 등으로 원문 게시물 링크를 내린 Threads 사례 — 출처 표기만 남긴다.
    assert validate_case(make_case(source="threads", link=None)) == []


def test_bad_date_format_rejected():
    errors = validate_case(make_case(date="2026/08/05"))
    assert any("date" in e for e in errors)


def test_unknown_org_type_rejected():
    errors = validate_case(make_case(org_type="사기업"))
    assert any("org_type" in e for e in errors)


def test_empty_tags_rejected():
    errors = validate_case(make_case(tags=[]))
    assert any("tags" in e for e in errors)


def test_empty_summary_rejected():
    errors = validate_case(make_case(summary="  "))
    assert any("summary" in e for e in errors)

def test_case_url_https_passes():
    assert validate_case(make_case(case_url="https://hosungseo.github.io/korea100/")) == []


def test_case_url_absent_passes():
    assert validate_case(make_case()) == []


def test_case_url_non_https_rejected():
    errors = validate_case(make_case(case_url="http://example.com/"))
    assert any("case_url" in e for e in errors)


def test_popularity_positive_int_passes():
    assert validate_case(make_case(popularity=754)) == []


def test_popularity_absent_passes():
    assert validate_case(make_case()) == []


def test_popularity_non_positive_rejected():
    errors = validate_case(make_case(popularity=0))
    assert any("popularity" in e for e in errors)


def test_popularity_non_int_rejected():
    errors = validate_case(make_case(popularity="많음"))
    assert any("popularity" in e for e in errors)


def test_model_dependency_accepts_non_llm():
    assert validate_case(make_case(model_dependency="없음(비LLM)")) == []


def test_models_used_validation():
    assert validate_case(make_case(models_used=["Claude", "EXAONE 3.5"])) == []
    errors = validate_case(make_case(models_used=["", "GPT-4"]))
    assert any("models_used" in e for e in errors)


def test_model_dependency_accepts_byo():
    assert validate_case(make_case(model_dependency="모델 중립(BYO)")) == []
