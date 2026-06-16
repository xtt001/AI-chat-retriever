#!/usr/bin/env python3
"""Evaluate the smarter retrieval workflow on a small golden fixture."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

import codex_chat_lib as chat


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def build_fixture(root: Path) -> None:
    write_jsonl(
        root / "session_index.jsonl",
        [
            {
                "id": "thread-act-50hz-core",
                "thread_name": "ACT 50Hz 推理延迟排查",
                "updated_at": "2026-06-16T09:30:00Z",
            },
            {
                "id": "thread-act-50hz-distractor",
                "thread_name": "ACT 论文和 50Hz 控制频率解释",
                "updated_at": "2026-06-16T10:30:00Z",
            },
        ],
    )
    write_jsonl(
        root / "sessions/2026/06/16/rollout-thread-act-50hz-core.jsonl",
        [
            {
                "timestamp": "2026-06-16T09:00:00Z",
                "type": "session_meta",
                "payload": {
                    "id": "thread-act-50hz-core",
                    "cwd": "/Users/xuntang/智能挖机/excavator_testbed",
                },
            },
            {
                "timestamp": "2026-06-16T09:01:00Z",
                "type": "event_msg",
                "payload": {"type": "user_message", "message": "帮我排查 ACT 50Hz 推理延迟"},
            },
            {
                "timestamp": "2026-06-16T09:02:00Z",
                "type": "response_item",
                "payload": {
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "text", "text": "根因是推理阻塞，修复是拆分模型调用，验证 pytest 通过。"}],
                },
            },
        ],
    )
    write_jsonl(
        root / "sessions/2026/06/16/rollout-thread-act-50hz-distractor.jsonl",
        [
            {
                "timestamp": "2026-06-16T10:00:00Z",
                "type": "session_meta",
                "payload": {
                    "id": "thread-act-50hz-distractor",
                    "cwd": "/Users/xuntang/Documents/Obsidian/PersonalKnowledgeVault",
                },
            },
            {
                "timestamp": "2026-06-16T10:01:00Z",
                "type": "event_msg",
                "payload": {
                    "type": "user_message",
                    "message": "讲解 ACT 论文，顺便解释机器人控制频率 50Hz 是什么概念",
                },
            },
        ],
    )


def run_eval(root: Path) -> tuple[bool, str]:
    query = "ACT 50Hz 推理延迟"
    results = chat.search_sessions(query, root=root, max_results=5)
    candidate_ids = [result.thread_id for result in results]
    review_pack = chat.build_retrieval_review_pack(query, root=root, max_results=5)
    selected_pack = chat.build_problem_evidence_pack(
        query,
        root=root,
        selected_targets=["thread-act-50hz-core"],
    )

    checks = {
        "baseline_recalls_core": "thread-act-50hz-core" in candidate_ids,
        "baseline_also_recalls_distractor": "thread-act-50hz-distractor" in candidate_ids,
        "review_pack_has_ai_rubric": "核心相关 / 背景相关 / 可能相关 / 误召回" in review_pack,
        "selected_reconstruction_has_root_cause": "根因是推理阻塞" in selected_pack,
        "selected_reconstruction_excludes_distractor": "thread-act-50hz-distractor" not in selected_pack,
    }
    ok = all(checks.values())
    lines = [
        "## Retrieval Quality Eval",
        "",
        f"Query: {query}",
        f"Baseline candidates: {', '.join(candidate_ids) or 'none'}",
        "Expected semantic selection: thread-act-50hz-core",
        "",
        "### Checks",
    ]
    for name, passed in checks.items():
        lines.append(f"- {name}: {'PASS' if passed else 'FAIL'}")
    lines.extend(
        [
            "",
            "### Interpretation",
            "- A good first-stage retriever should recall both the core session and plausible distractors.",
            "- The in-session AI review step is useful because it can exclude distractors before reconstruction.",
            "- The final selected reconstruction should contain the root-cause evidence and exclude distractor thread ids.",
        ]
    )
    return ok, "\n".join(lines)


def main() -> None:
    tempdir = tempfile.mkdtemp(prefix="codex-chat-retrieval-eval-")
    root = Path(tempdir)
    try:
        build_fixture(root)
        ok, report = run_eval(root)
        print(report)
    finally:
        shutil.rmtree(root)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
