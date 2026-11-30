"""Command-line interface.

Examples:
    python -m docflow process samples/invoices --schema invoice
    python -m docflow process samples/tickets --schema ticket --provider gemini
    python -m docflow export --schema invoice --out invoices.csv
"""
from __future__ import annotations

import argparse
import json
import logging
import sys

from dotenv import load_dotenv

from .extractor import ExtractionError, extract
from .loaders import iter_files, load_text
from .schemas import SCHEMAS, get_schema
from .storage import Store


def cmd_process(args, llm=None) -> int:
    schema = get_schema(args.schema)
    if llm is None:
        from .llm import OpenAICompatibleClient

        llm = OpenAICompatibleClient(provider=args.provider, model=args.model)
    store = Store(args.db)

    ok = failed = 0
    for path in iter_files(args.path):
        try:
            result = extract(load_text(path), schema, llm, max_retries=args.retries)
        except (ExtractionError, ValueError) as e:
            failed += 1
            print(f"✗ {path.name}: {e}", file=sys.stderr)
            continue
        store.save(str(path), args.schema, result.data, result.attempts)
        ok += 1
        print(f"✓ {path.name} ({result.attempts} attempt{'s' if result.attempts > 1 else ''})")
        if args.verbose:
            print(json.dumps(result.data.model_dump(mode="json"), indent=2, ensure_ascii=False))

    print(f"\nDone: {ok} extracted, {failed} failed → {args.db}")
    return 0 if failed == 0 else 1


def cmd_export(args) -> int:
    n = Store(args.db).export_csv(args.schema, args.out)
    print(f"Exported {n} {args.schema} records → {args.out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="docflow", description="Extract structured data from documents with LLMs")
    p.add_argument("--db", default="docflow.db", help="SQLite database path")
    sub = p.add_subparsers(dest="command", required=True)

    pr = sub.add_parser("process", help="Extract data from a file or folder")
    pr.add_argument("path", help="File or folder (.txt, .md, .eml, .pdf)")
    pr.add_argument("--schema", required=True, choices=list(SCHEMAS))
    pr.add_argument("--provider", help="openai | gemini | groq | ollama (default: $DOCFLOW_PROVIDER)")
    pr.add_argument("--model", help="Override the provider's default model")
    pr.add_argument("--retries", type=int, default=2, help="Self-correction retries on invalid output")
    pr.add_argument("-v", "--verbose", action="store_true", help="Print extracted JSON")

    ex = sub.add_parser("export", help="Export stored results to CSV")
    ex.add_argument("--schema", required=True, choices=list(SCHEMAS))
    ex.add_argument("--out", required=True)
    return p


def main(argv=None) -> int:
    load_dotenv()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    args = build_parser().parse_args(argv)
    return cmd_process(args) if args.command == "process" else cmd_export(args)


if __name__ == "__main__":
    raise SystemExit(main())
