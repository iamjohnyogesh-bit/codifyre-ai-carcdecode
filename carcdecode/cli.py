"""Command line: carcdecode denials.csv."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import __version__
from . import codes as carc
from . import rarc as remarks
from .analyze import DenialsError, build_report, read_rows
from .render import build_html, label, render_csv, render_json, render_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="carcdecode",
        description="Decode CARC and RARC denial codes into plain English, with the money by category.",
    )
    parser.add_argument("denials", nargs="?", help="CSV with a carc column (payer, claim_id, rarc, amount, owner optional)")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text", help="Output format (default: text)")
    parser.add_argument("--html", dest="html_path", help="Also write a single-file HTML dashboard here")
    parser.add_argument("--top", type=int, default=10, help="Codes to show in the text summary (default: 10)")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any code is not in the table")
    parser.add_argument("--quiet", action="store_true", help="Print nothing on stdout (use with --html)")
    parser.add_argument("--code", help="Explain one code and exit, e.g. --code CO-197")
    parser.add_argument("--list-codes", action="store_true", help="Print every code in the table and exit")
    parser.add_argument("--version", action="version", version=f"carcdecode {__version__}")
    return parser


def _explain(code: str) -> int:
    found = carc.lookup(code) or remarks.lookup(code)
    if found is None:
        print(f"carcdecode: {code} is not in the table", file=sys.stderr)
        return 1
    shown = found.code if found.group == "RARC" else found.label
    print(f"{shown}  [{label(found.category)}]")
    print(found.description)
    print()
    print(f"usual first move: {found.fix}")
    return 0


def _list_codes() -> int:
    for item in carc.all_codes():
        print(f"{item.label:<8} {label(item.category):<24} {item.description}")
    for item in remarks.all_codes():
        print(f"{item.code:<8} {label(item.category):<24} {item.description}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.code:
        return _explain(args.code)
    if args.list_codes:
        return _list_codes()
    if not args.denials:
        parser.error("a denials CSV is required (or use --code / --list-codes)")
    if args.top < 0:
        parser.error("--top must not be negative")

    try:
        rows = read_rows(args.denials)
    except (OSError, DenialsError) as exc:
        print(f"carcdecode: {exc}", file=sys.stderr)
        return 2

    report = build_report(rows)

    if not args.quiet:
        if args.format == "json":
            print(render_json(report))
        elif args.format == "csv":
            sys.stdout.write(render_csv(report))
        else:
            print(render_text(report, top=args.top))

    if args.html_path:
        with open(args.html_path, "w", encoding="utf-8") as handle:
            handle.write(build_html(report, source=args.denials))
        if not args.quiet:
            print(f"\nwrote {args.html_path}", file=sys.stderr)

    for problem in report.problems:
        print(f"carcdecode: skipped row - {problem}", file=sys.stderr)

    unknown = report.unknown_codes()
    if args.strict and unknown:
        print(
            f"carcdecode: {len(unknown)} code(s) not in the table: "
            + ", ".join(code for code, _ in unknown),
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
