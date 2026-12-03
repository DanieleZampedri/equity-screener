"""Command line interface."""

import argparse
import logging
import sys
from typing import Optional

from . import jobs, pipeline


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="equity-screener", description="Run the screener on the sample data."
    )
    parser.add_argument("--sheet", action="append", help="process only this sheet (repeatable)")
    parser.add_argument("--dry-run", action="store_true", help="do not write to Excel")
    parser.add_argument("-v", "--verbose", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    try:
        job = jobs.demo_job()
        summary = pipeline.run(
            job.workbook,
            job.provider,
            job.converter,
            sheets=args.sheet,
            dry_run=args.dry_run,
            pacing=job.pacing,
            on_ticker=lambda t, ok: logging.info("%s %s", "OK  " if ok else "FAIL", t),
        )
    except FileNotFoundError as exc:
        logging.error("%s", exc)
        return 1
    except KeyboardInterrupt:
        logging.warning("Interrupted")
        return 130

    logging.info("Processed %d tickers, %d failed.", summary.processed, summary.failed)
    if not args.dry_run:
        logging.info("Saved to %s", job.workbook)
    return 0


if __name__ == "__main__":
    sys.exit(main())
