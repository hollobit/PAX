from pax.urls import case_urls


def test_case_urls_lists_filled_slots_in_fixed_order():
    c = {"link": "https://a", "case_url": "", "mirror_url": "https://c"}
    assert case_urls(c) == ["https://a", "https://c"]
    assert case_urls({}) == []


from pax.urls import preferred_url


def test_preferred_url_skips_mcp_endpoint_for_repo():
    # MCP 접속 주소(/mcp·/sse)는 사람이 열어 볼 화면이 아니다 — 저장소를 대신 보여 준다.
    c = {"link": "https://github.com/a/b-mcp", "case_url": "https://b.onrender.com/mcp"}
    assert preferred_url(c) == "https://github.com/a/b-mcp"
    c = {"link": "https://gitlab.aigov.go.kr/a/b", "case_url": "https://b.vercel.app/sse/"}
    assert preferred_url(c) == "https://gitlab.aigov.go.kr/a/b"


def test_preferred_url_keeps_service_and_lone_endpoint():
    # MCP 안내 페이지 같은 일반 서비스 주소는 그대로 서비스다.
    c = {"link": "https://factbat.com/", "case_url": "https://factbat.com/mcp-guide"}
    assert preferred_url(c) == "https://factbat.com/mcp-guide"
    # 접속 주소밖에 없으면 그것이라도 돌려준다.
    assert preferred_url({"case_url": "https://x.example/mcp"}) == "https://x.example/mcp"
