#!/usr/bin/env python3
"""Build a candidate pack for in-session AI semantic retrieval review."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import codex_chat_lib as chat


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a candidate pack for Codex to semantically select relevant local sessions."
    )
    parser.add_argument("query", nargs="+", help="Problem keyword or natural language query")
    parser.add_argument("--from-date", help="Keep sessions updated on or after YYYY-MM-DD")
    parser.add_argument("--to-date", help="Keep sessions updated on or before YYYY-MM-DD")
    parser.add_argument("--cwd", dest="cwd_filter", help="Only keep sessions whose cwd contains this text")
    parser.add_argument("--max-results", type=int, default=8, help="Maximum candidate sessions to inspect")
    parser.add_argument("--root", default=str(chat.DEFAULT_CODEX_ROOT), help=argparse.SUPPRESS)
    parser.add_argument("--json", action="store_true", help="Wrap the Markdown review pack in JSON")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    query = " ".join(args.query)
    markdown = chat.build_retrieval_review_pack(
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
                    "mode": "in-session AI semantic retrieval review",
                    "query": query,
                    "markdown": markdown,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    print(markdown)


if __name__ == "__main__":
    main()
