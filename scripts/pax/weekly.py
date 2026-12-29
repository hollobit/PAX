"""주간 점검(collect_prompt.md §5)이 이번 주에 끝났는지 — 빠지면 다음 회차가 알아채게 한다.

    PYTHONPATH=scripts python3 -m pax.weekly          # 밀렸으면 안내를 찍고 종료 코드 1
    PYTHONPATH=scripts python3 -m pax.weekly --done   # 끝낸 뒤 오늘 날짜로 기록

'월요일 오전 회차에서만'이라는 문장에만 기대던 2026-12-28에 주간 점검이 통째로 빠졌고 아무 신호도
없었다. 이제 매 회차 도는 `pax.run post-collect`가 끝날 때 밀린 주간 점검을 알린다.
기록은 비공개 파일에 따로 둔다 — data/state.json은 회차 세션이 통째로 다시 쓴다.
"""
from __future__ import annotations

import argparse
import datetime
import sys
from pathlib import Path

from pax.jsonio import load_json, write_json
from pax.timeutil import kst_now, kst_today

ROOT = Path(__file__).resolve().parents[2]
RECORD = Path("data/private/weekly_check.json")


def last_done(root: Path = ROOT) -> datetime.date | None:
    record = load_json(Path(root) / RECORD, default={})
    try:
        return datetime.date.fromisoformat(record["last_done"])
    except (KeyError, TypeError, ValueError):
        return None  # 기록이 없거나 깨졌으면 안 한 것으로 본다


def mark_done(root: Path, day: datetime.date) -> None:
    write_json(Path(root) / RECORD, {"last_done": day.isoformat()})


def due_since(done: datetime.date | None, now: datetime.datetime) -> datetime.date | None:
    """이번 주 월요일 이후 점검 기록이 없으면 그 월요일을, 있으면 None을 돌려준다."""
    monday = now.date() - datetime.timedelta(days=now.weekday())
    return None if done is not None and done >= monday else monday


def message(monday: datetime.date) -> str:
    # '오류'는 회차 세션이 출력을 거르는 낱말이라 일부러 넣는다
    return (f"오류(절차 누락): {monday.isoformat()} 주의 주간 점검이 아직 없다 — 요일과 상관없이 이번 회차에 "
            "scripts/collect_prompt.md '주간 점검'을 수행하고 post-collect를 다시 돌린 뒤 "
            "`python3 -m pax.weekly --done`으로 기록한다")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m pax.weekly")
    ap.add_argument("--done", action="store_true", help="오늘 주간 점검을 끝냈다고 기록한다")
    args = ap.parse_args(argv)
    if args.done:
        mark_done(ROOT, kst_today())
    done = last_done(ROOT)
    monday = due_since(done, kst_now())
    print(message(monday) if monday else f"주간 점검: 이번 주 완료({done})")
    return 1 if monday else 0


if __name__ == "__main__":
    sys.exit(main())
