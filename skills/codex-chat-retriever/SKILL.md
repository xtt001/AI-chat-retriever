---
name: codex-chat-retriever
description: Retrieve and reconstruct past VSCode OpenAI Codex local chat records from ~/.codex/session_index.jsonl, ~/.codex/sessions/**/*.jsonl, and ~/.codex/archived_sessions/*.jsonl; use when the user asks to find previous Codex conversations, evidence chains, debugging history, or problem-solving context.
---

# Codex Chat Retriever

Use this skill when the user asks to search or reconstruct past VSCode OpenAI Codex conversations.

## Mandatory Scope Confirmation

Before any formal retrieval, ask exactly:

```text
我将搜索 VSCode Codex 本地记录 ~/.codex/session_index.jsonl、~/.codex/sessions/**/*.jsonl 和 ~/.codex/archived_sessions/*.jsonl，不搜索 Copilot 或其他聊天记录。可以开始吗？
```

Wait for confirmation. If the user asks to include Copilot, ChatGPT web history, Obsidian notes, or other sources, explain that version one only supports VSCode Codex local records.

## Retrieval Workflow

After confirmation:

1. Run A search results first:

```bash
python3 scripts/search_codex_chats.py "<query>" --max-results 10
```

2. If the user asks to expand a session, render a filtered excerpt:

```bash
python3 scripts/render_thread_excerpt.py "<thread-id-or-jsonl-path>" --max-chars 12000
```

3. If the user asks for the whole problem process, first build an AI semantic review candidate pack:

```bash
python3 scripts/build_retrieval_review_pack.py "<query>" --max-results 8
```

Then, in the current Codex conversation, read the candidate pack and classify every candidate as:

```md
- 核心相关
- 背景相关
- 可能相关，需要展开
- 误召回，应排除
```

Do not merge every candidate by default. Select only the core-related thread ids, or render excerpts for uncertain candidates before selecting.

After selecting thread ids, build the B reconstruction draft with explicit `--threads`:

```bash
python3 scripts/build_problem_evidence_pack.py "<query>" --threads "<thread-id-1>,<thread-id-2>"
```

4. If the user asks to review their Codex usage style, repeated background, repeated instructions, or whether something should become `AGENTS.md` guidance or a skill, build the D read-only usage audit report:

```bash
python3 scripts/build_usage_audit_report.py "<query>" --max-results 8
```

Use `--cwd`, `--from-date`, `--to-date`, and `--threads` when the user narrows scope.

## Output Rules

- A search results should stay compact: top sessions, timestamps, cwd, thread id, relevance, snippets, and suggested action.
- B problem reconstruction is an evidence-driven draft, not a formal Problem Card. For broad or ambiguous queries, always use the AI semantic review pack before reconstruction.
- C Problem Card is only reserved. Do not generate or write a formal Problem Card unless the user explicitly asks later.
- D usage audit is a read-only suggestion report. It may recommend candidate `AGENTS.md` rules, candidate skills, prompt-habit improvements, or items that are not worth solidifying yet. Do not modify `AGENTS.md`, create skill files, or install/update plugins unless the user explicitly asks in a later step.
- The AI review step runs inside the current Codex session. The scripts do not call OpenAI APIs directly and do not send raw records anywhere outside the current local workflow.
- Keep raw transcript quotes short. Prefer summaries with source references.
- Distinguish evidence from inference. Mark uncertain root causes, fixes, and verification as pending.
- Maintain these sections during multi-turn refinement:

```md
## 已确认
## 待确认
## 下一轮检索建议
```

## Filtering and Privacy

The scripts filter system prompts, developer prompts, encrypted reasoning, token counts, task boilerplate, and large tool outputs. They include user-facing messages, assistant replies, command summaries, errors, verification signals, cwd, timestamps, titles, and thread ids. Secret-like values are replaced with `[REDACTED_SECRET]`.

Do not copy results into Obsidian or any external project unless the user explicitly asks.
