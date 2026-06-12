#!/usr/bin/env python3
"""Render a filtered excerpt for one local VSCode Codex session."""

from __future__ import annotations

import argparse
from pathlib import Path

import codex_chat_lib as chat


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render one VSCode Codex local session without system/developer noise."
    )
    parser.add_argument("target", help="Thread id, title fragment, or session JSONL path")
    parser.add_argument("--max-chars", type=int, default=12000, help="Maximum output characters")
    parser.add_argument("--include", action="append", default=[], help="Only include lines containing this text")
    parser.add_argument("--exclude", action="append", default=[], help="Exclude lines containing this text")
    parser.add_argument("--root", default=str(chat.DEFAULT_CODEX_ROOT), help=argparse.SUPPRESS)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    print(
        chat.render_thread_excerpt(
            args.target,
            root=Path(args.root),
            max_chars=args.max_chars,
            include_terms=args.include,
            exclude_terms=args.exclude,
        )
    )


if __name__ == "__main__":
    main()
