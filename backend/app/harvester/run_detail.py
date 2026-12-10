"""Orchestrate the full detail harvest by walking the detail view sequentially.

The detail view's "Posterior" action advances one record at a time in collection
order. We open the first record, read it, then step forward until no further
advance is possible, writing each enriched record to JSONL. Resumable: on restart
it skips the first N already-captured records and fast-forwards.

Usage:
    python -m app.harvester.run_detail \
        --out data/harvest/ft_detail.jsonl \
        --expected 1171 --delay 0.3 [--limit N]
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from pathlib import Path

from playwright.sync_api import sync_playwright

from app.harvester.detail import DetailHarvester


def _count_done(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(1 for _ in path.open(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="app.harvester.run_detail")
    p.add_argument("--out", default="data/harvest/ft_detail.jsonl")
    p.add_argument("--expected", type=int, default=1171)
    p.add_argument("--delay", type=float, default=0.3)
    p.add_argument("--step-wait", type=int, default=2200, help="ms to wait after each step")
    p.add_argument("--limit", type=int, default=0, help="0 = all")
    args = p.parse_args(argv)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    resume_from = _count_done(out_path)
    target = args.limit or args.expected
    print(f"resume_from={resume_from} target={target}")
    if resume_from >= target:
        print("Already complete.")
        return 0

    ok = resume_from
    errors = 0
    stalls = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"])
        page = browser.new_page()
        dh = DetailHarvester(page)
        dh.open_first()

        # Fast-forward past already-captured records on resume. Use the same
        # wait as normal stepping and tolerate transient navigation errors so
        # the page stays consistent.
        ff = 0
        while ff < resume_from:
            try:
                dh.go_next(timeout_ms=args.step_wait)
                ff += 1
                if ff % 100 == 0:
                    print(f"  fast-forward {ff}/{resume_from}")
            except Exception:  # noqa: BLE001
                page.wait_for_timeout(1500)

        with out_path.open("a", encoding="utf-8") as fh:
            index = resume_from
            while index < target:
                try:
                    rec = dh.read_current()
                    d = asdict(rec)
                    d["collection_order"] = index + 1
                    fh.write(json.dumps(d, ensure_ascii=False) + "\n")
                    fh.flush()
                    ok += 1
                except Exception as e:  # noqa: BLE001
                    errors += 1
                    print(f"  ! index {index}: {e}")
                index += 1
                if index >= target:
                    break
                try:
                    advanced = dh.go_next(timeout_ms=args.step_wait)
                except Exception:  # noqa: BLE001 - navigation race; settle and retry
                    page.wait_for_timeout(1800)
                    try:
                        advanced = dh.go_next(timeout_ms=args.step_wait + 1200)
                    except Exception:  # noqa: BLE001
                        advanced = False
                if not advanced:
                    stalls += 1
                    if stalls >= 4:
                        print(f"  stalled at index {index}; stopping for resume.")
                        break
                    dh.go_next(timeout_ms=args.step_wait + 1500)
                else:
                    stalls = 0
                if index % 25 == 0:
                    print(f"  progress: {index}/{target} ({errors} err)")
                time.sleep(args.delay)
        browser.close()

    print(f"\nDone: {ok} captured total, {errors} errors. Output: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
