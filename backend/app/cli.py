"""Command-line entry point for ingestion and inspection.

Usage:
    python -m app.cli ingest path/to/file.xlsx [--sheet 0] [--json out.json]
"""

from __future__ import annotations

import argparse
import json
import sys

from app.ingestion import ingest_excel


def _cmd_ingest(args: argparse.Namespace) -> int:
    dataset = ingest_excel(args.path, sheet=args.sheet)
    report = dataset.ingestion_report()

    print(f"Source: {report['source_file']}")
    print(f"Artworks ingested: {report['artwork_count']}\n")
    for item in report["completeness"]:
        status = "complete" if not item["missing"] else f"missing: {', '.join(item['missing'])}"
        print(f"  - {item['title']}  [{status}]")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(dataset.model_dump(mode="json"), fh, indent=2, ensure_ascii=False)
        print(f"\nFull dataset written to {args.json}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="Ingest an Excel file into the dataset model")
    p_ingest.add_argument("path", help="Path to the .xlsx file")
    p_ingest.add_argument("--sheet", default=0, help="Sheet index or name (default 0)")
    p_ingest.add_argument("--json", help="Optional path to write the full dataset JSON")
    p_ingest.set_defaults(func=_cmd_ingest)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
