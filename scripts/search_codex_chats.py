#!/usr/bin/env python3
"""Search local VSCode Codex session records."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import codex_chat_lib as chat


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Search only VSCode Codex local records under ~/.codex."
    )
    parser.add_argument("query", nargs="+", help="Natural language query or keyword string")
    parser.add_argument("--from-date", help="Keep sessions updated on or after YYYY-MM-DD")
    parser.add_argument("--to-date", help="Keep sessions updated on or before YYYY-MM-DD")
    parser.add_argument("--cwd", dest="cwd_filter", help="Only keep sessions whose cwd contains this text")
    parser.add_argument("--max-results", type=int, default=10, help="Maximum results to print")
    parser.add_argument("--root", default=str(chat.DEFAULT_CODEX_ROOT), help=argparse.SUPPRESS)
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    query = " ".join(args.query)
    results = chat.search_sessions(
        query,
        root=Path(args.root),
        max_results=args.max_results,
        from_date=args.from_date,
        to_date=args.to_date,
        cwd_filter=args.cwd_filter,
    )
    if args.json:
        print(
            json.dumps(
                {
                    "scope": "VSCode Codex local records only",
                    "checked_paths": [str(path) for path in chat.checked_source_paths(args.root)],
                    "query": query,
                    "results": chat.search_results_to_dicts(results),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    print(chat.format_search_results(query, results, root=Path(args.root), max_results=args.max_results))


if __name__ == "__main__":
    main()
