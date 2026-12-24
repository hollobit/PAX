"""기념일 배경(season.js)이 공통 스타일을 쓰는 페이지마다 실려 있는지 확인한다."""
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"
# 3D PAX는 화면 전체를 3D 캔버스가 덮어 배경 장식이 보이지 않으므로 뺀다
EXCLUDED = {"pax3d.html"}


def test_season_script_on_every_styled_page():
    missing = [p.name for p in sorted(SITE.glob("*.html"))
               if p.name not in EXCLUDED and "style.css" in p.read_text(encoding="utf-8")
               and "season.js" not in p.read_text(encoding="utf-8")]
    assert missing == []


def test_case_page_template_loads_season_script():
    src = (SITE.parent / "scripts" / "build_case_pages.py").read_text(encoding="utf-8")
    assert '../season.js?v=' in src and '{season_js}' in src


def test_season_table_has_matching_css_rules():
    js = (SITE / "season.js").read_text(encoding="utf-8")
    css = (SITE / "style.css").read_text(encoding="utf-8")
    names = re.findall(r"name:\s*'([\w-]+)'", js)
    assert names, "SEASONS 표가 비어 있음"
    for name in names:
        assert f'[data-season="{name}"]' in css, f"{name} 배경 규칙이 style.css에 없음"


def test_theme_toggle_on_every_styled_page_before_season():
    """화면 모드(theme.js)는 첫 화면 전에 적용되도록 배경 스크립트보다 먼저 실린다."""
    for p in sorted(SITE.glob("*.html")):
        text = p.read_text(encoding="utf-8")
        if p.name in EXCLUDED or "style.css" not in text:
            continue
        assert "theme.js" in text, f"{p.name}에 theme.js 없음"
        assert text.index("theme.js") < text.index("season.js"), p.name


def test_no_undefined_css_variables_with_fallback():
    """정의 없는 변수의 기본값(#fff 등)은 다크 모드에서 흰 카드로 남는다 — 정의된 변수만 쓴다."""
    css = (SITE / "style.css").read_text(encoding="utf-8")
    defined = set(re.findall(r"(--[\w-]+)\s*:", css))
    undefined = {v for v in re.findall(r"var\((--[\w-]+)\s*,", css) if v not in defined} - {"--i"}
    assert undefined == set()
