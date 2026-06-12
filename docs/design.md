---
type: plugin-design
status: draft
created: 2026-06-11
plugin: codex-chat-retriever
---

## Goal

Create a personal Codex plugin named `codex-chat-retriever` that helps retrieve and reconstruct past VSCode OpenAI Codex problem-solving conversations.

The plugin should let the user ask naturally, for example: "帮我找之前解决 ACT 50Hz 推理速度问题的全过程." Before searching, it confirms that the search scope is VSCode Codex local records. After confirmation, it finds relevant sessions and reconstructs the debugging or implementation arc across one or more conversations.

The plugin is for retrieval and learning sedimentation. It should not blindly archive transcripts, write Obsidian notes, or create formal Problem Cards unless the user explicitly asks for that later.

## First-Version Scope

The first version searches only VSCode OpenAI Codex local records:

- `~/.codex/session_index.jsonl`
- `~/.codex/sessions/**/*.jsonl`
- `~/.codex/archived_sessions/*.jsonl`, if present

It does not search these sources in version one:

- VSCode GitHub Copilot Chat records under `Code/User/workspaceStorage/*/chatSessions`
- Web ChatGPT history
- Other AI chat tools
- Obsidian notes, unless a later user request explicitly asks to compare chat evidence with vault notes

The first version uses a Skill plus local scripts. It does not implement an MCP server yet. MCP can be considered later if the workflow becomes high-frequency and the output contracts stabilize.

## User Interaction

The plugin is invoked through natural language. The user should not need to remember command-line flags.

Before formal search, the Skill must confirm the source:

```text
我将搜索 VSCode Codex 本地记录 ~/.codex/sessions，不搜索 Copilot 或其他聊天记录。可以开始吗？
```

After confirmation, the plugin runs the search and returns two levels of output:

- A: search results, including relevant sessions and evidence snippets.
- B: a problem reconstruction draft that can be refined over multiple rounds.

The user may correct, narrow, split, merge, or extend the reconstruction. The Skill should keep working conversationally rather than treating the first reconstruction as final.

## Output Modes

### A. Search Results

The search result output should be compact by default. It should list the top matches first and avoid dumping long transcript text.

Recommended shape:

```md
## 相关会话

1. <标题>
- 时间：
- 工作目录：
- Thread ID：
- 相关度：
- 命中线索：
- 建议动作：展开 / 合并到问题全过程 / 排除
```

If there are many matches, show the top 5 to 10 and report how many additional matches were not expanded.

### B. Problem Reconstruction

The reconstruction is evidence-driven, not a formal Problem Card.

Recommended shape:

```md
## 问题全过程还原

- 问题边界：
- 现象：
- 关键上下文：
- 排查时间线：
- 尝试过但排除的方向：
- 根因：
- 修复：
- 验证：
- 可复用经验：
- 仍不确定的点：
- 证据来源：
```

The `证据来源` section should include thread id, title, timestamp, and enough location information to revisit the source. It should not copy large raw chat blocks.

### C. Future Problem Card Drafting

Formal Problem Card generation is not part of the default first-version flow.

The first version may mark a reconstruction as `draft-ready` when the user has confirmed the content, but it should not assume a final Problem Card format. Later versions can call or reuse a dedicated Problem Card skill once the user's preferred card structure stabilizes.

## Multi-Turn Sedimentation

The reconstruction process should support multiple rounds. After an initial search and reconstruction, the Skill should maintain three working sections:

```md
## 已确认
## 待确认
## 下一轮检索建议
```

The user can say things like:

- "这个不是同一个问题"
- "漏了真机部署那次"
- "根因不是这里"
- "继续搜 50Hz 和推理延迟"
- "把这两个问题拆开"

The Skill should then run additional searches, exclude false positives, merge related sessions, or split mixed issues into separate reconstructions.

## Plugin Structure

Recommended scaffold:

```text
~/plugins/codex-chat-retriever/
  .codex-plugin/plugin.json
  skills/codex-chat-retriever/SKILL.md
  scripts/search_codex_chats.py
  scripts/render_thread_excerpt.py
  scripts/build_problem_evidence_pack.py
  scripts/README.md
```

## Script Responsibilities

### `search_codex_chats.py`

Searches the Codex session index and session files.

Inputs should support:

- Natural language query or keyword string
- Optional date range
- Optional working directory filter
- Optional maximum result count

Outputs should include:

- Thread id
- Thread title from `session_index.jsonl`, if available
- Session file path
- Timestamp
- Working directory
- Match score
- Short evidence snippets

### `render_thread_excerpt.py`

Renders one session into a readable excerpt.

Inputs should support:

- Thread id or session jsonl path
- Optional maximum characters
- Optional include or exclude filters

It should remove system noise and preserve useful debugging evidence.

### `build_problem_evidence_pack.py`

Builds a compact evidence pack for one problem across multiple sessions.

Inputs should support:

- Query
- Selected thread ids or paths
- Optional date range
- Optional working directory filter

Outputs should include:

- Candidate problem boundary
- Relevant user messages
- Relevant assistant messages
- Commands and tool summaries
- Errors and verification signals
- Source references for each evidence item

## Filtering Rules

Default exclusions:

- `base_instructions`
- `developer` and system-level prompts
- Encrypted reasoning
- Token count events
- Task start or completion events unless they contain user-visible context
- Large raw tool outputs
- Secret-like values such as API keys, tokens, passwords, and secret fields

Secret-like values should be replaced with `[REDACTED_SECRET]`.

Default inclusions:

- User requests
- Assistant user-facing replies
- File paths
- Command names and short command summaries
- Error messages
- Test, lint, run, or verification results
- Working directory
- Timestamp
- Thread title and id

## Ranking and Search Strategy

The first version can use deterministic local search rather than embeddings.

Recommended ranking signals:

- Query token matches in thread title
- Query token matches in user messages
- Query token matches in assistant messages
- Matches in working directory path
- Matches in command names, file paths, or error text
- Recency as a weak tiebreaker

The scripts should make false positives easy to exclude in the conversation. Perfect semantic recall is not required for version one.

## Error Handling

If the Codex session directory is missing, report that no VSCode Codex local records were found and show the checked paths.

If the index exists but a thread file is missing, still show index metadata and mark the session body as unavailable.

If a jsonl line fails to parse, skip that line and report a warning count rather than failing the whole search.

If search results are empty, propose narrower or broader follow-up keywords based on the user's wording.

## Validation Plan

Use real local records to verify:

1. A known topic such as `ACT 50Hz` or `投资观察 LLM 复盘` returns plausible sessions.
2. Thread rendering does not include base instructions, developer prompts, encrypted reasoning, or huge unrelated tool output.
3. Cross-session reconstruction produces both A search results and B problem reconstruction with clear evidence versus inference.
4. Secret-like values are redacted.
5. The plugin validates with the plugin creator validation script after scaffolding.

## Open Decisions

- Final Problem Card format is intentionally left open.
- Whether to add GitHub Copilot Chat as a second source is deferred.
- Whether to upgrade to an MCP server is deferred until the Skill plus scripts version proves useful.
- Whether to write outputs directly into Obsidian is deferred and should require explicit user confirmation.
