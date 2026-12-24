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
