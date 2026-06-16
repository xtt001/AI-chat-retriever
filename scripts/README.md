# Scripts

These scripts search only VSCode OpenAI Codex local records:

- `~/.codex/session_index.jsonl`
- `~/.codex/sessions/**/*.jsonl`
- `~/.codex/archived_sessions/*.jsonl`

They do not search Copilot, Web ChatGPT history, Obsidian notes, or other chat tools.

## Search Results

```bash
python3 scripts/search_codex_chats.py "ACT 50Hz" --max-results 10
```

## Thread Excerpt

```bash
python3 scripts/render_thread_excerpt.py "<thread-id-or-jsonl-path>" --max-chars 12000
```

## Problem Evidence Pack

```bash
python3 scripts/build_problem_evidence_pack.py "ACT 50Hz" --max-results 5
```

## Retrieval Review Pack

给当前 Codex session 的 AI 判断用：先输出候选会话、命中片段和分类标准，再由 AI 在当前对话里筛出真正相关的 thread ids。

```bash
python3 scripts/build_retrieval_review_pack.py "ACT 50Hz" --max-results 8
python3 scripts/build_problem_evidence_pack.py "ACT 50Hz" --threads "<selected-thread-ids>"
```

## Usage Audit Suggestions

只读分析过往 Codex 对话，输出哪些反复背景、流程或纠偏点可能值得沉淀到 `AGENTS.md` 或 skill。脚本不会修改文件。

```bash
python3 scripts/build_usage_audit_report.py "AGENTS skill 反复背景" --max-results 5
```

Useful filters:

```bash
--cwd excavator_testbed
--from-date 2026-06-01
--to-date 2026-06-11
--threads thread-id-1,thread-id-2
```
