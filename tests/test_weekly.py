import datetime as dt

from pax import weekly

MON = dt.date(2026, 12, 28)
D = dt.timedelta


def _dt(day, hour):
    return dt.datetime.combine(day, dt.time(hour, 33))


def test_due_from_monday_morning_until_done():
    done = MON - D(days=7)
    assert weekly.due_since(done, _dt(MON - D(days=1), 23)) is None   # 일요일: 지난주 것으로 충분
    assert weekly.due_since(done, _dt(MON, 7)) == MON                 # 월요일 오전 회차
    assert weekly.due_since(done, _dt(MON + D(days=1), 15)) == MON    # 건너뛰면 화요일에도 계속 알린다
    assert weekly.due_since(done, _dt(MON + D(days=6), 23)) == MON


def test_not_due_after_done_this_week():
    assert weekly.due_since(MON, _dt(MON, 15)) is None
    assert weekly.due_since(MON + D(days=1), _dt(MON + D(days=6), 7)) is None    # 늦게 보충해도 그 주는 끝
    assert weekly.due_since(MON + D(days=1), _dt(MON + D(days=7), 7)) == MON + D(days=7)


def test_never_recorded_is_due():
    assert weekly.due_since(None, _dt(MON + D(days=3), 7)) == MON


def test_mark_and_read_roundtrip(tmp_path):
    assert weekly.last_done(tmp_path) is None
    weekly.mark_done(tmp_path, MON)
    assert weekly.last_done(tmp_path) == MON


def test_broken_record_counts_as_not_done(tmp_path):
    path = tmp_path / weekly.RECORD
    path.parent.mkdir(parents=True)
    path.write_text('{"last_done": "어제"}', encoding="utf-8")
    assert weekly.last_done(tmp_path) is None


def test_message_survives_error_filter():
    # 회차 세션은 후처리 출력을 '오류'로 걸러 본다 — 이 낱말이 없으면 경고가 안 보인다
    text = weekly.message(MON)
    assert "오류" in text and "2026-12-28" in text and "주간 점검" in text


def test_post_collect_warns_but_does_not_fail(tmp_path, capsys):
    import json
    from pax import run
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "cases.json").write_text(json.dumps({"cases": []}), encoding="utf-8")

    class Done:
        returncode = 0

    ok = lambda cmd, **kw: Done()  # noqa: E731
    assert run.post_collect(root=tmp_path, runner=ok) == 0
    assert "주간 점검" in capsys.readouterr().out
    weekly.mark_done(tmp_path, weekly.kst_today())
    assert run.post_collect(root=tmp_path, runner=ok) == 0
    assert "주간 점검" not in capsys.readouterr().out
