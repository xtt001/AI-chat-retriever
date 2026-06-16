# Usage Audit Suggestions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a read-only mode that reviews past local Codex chats and suggests which repeated background, workflow requests, or corrections may be worth turning into `AGENTS.md` rules or skills.

**Architecture:** Reuse the existing local Codex parsing and search helpers in `scripts/codex_chat_lib.py`. Add one report builder that scans matching sessions, groups repeated user-facing patterns into recommendation sections, and cites thread evidence. Add a thin CLI wrapper and update plugin docs/skill instructions.

**Tech Stack:** Python standard library, existing `unittest` tests, existing Codex plugin skill/docs layout.

---

### Task 1: Library Report Builder

**Files:**
- Modify: `tests/test_codex_chat_lib.py`
- Modify: `scripts/codex_chat_lib.py`

- [x] **Step 1: Write the failing test**

```python
def test_usage_audit_suggests_agents_and_skills_without_writing_files(self):
    write_jsonl(
        self.root / "sessions/2026/06/04/rollout-thread-background.jsonl",
        [
            {
                "timestamp": "2026-06-04T09:00:00Z",
                "type": "session_meta",
                "payload": {
                    "id": "thread-background",
                    "timestamp": "2026-06-04T09:00:00Z",
                    "cwd": "/Users/xuntang/plugins/codex-chat-retriever",
                },
            },
            {
                "timestamp": "2026-06-04T09:01:00Z",
                "type": "event_msg",
                "payload": {
                    "type": "user_message",
                    "message": "每次都要说明我的主线是智能挖机和具身智能，帮我判断是否可以写进 AGENTS.md",
                },
            },
            {
                "timestamp": "2026-06-04T09:02:00Z",
                "type": "event_msg",
                "payload": {
                    "type": "user_message",
                    "message": "这个流程我反复做：先检索聊天记录，再总结证据链，最后给优化建议，是否适合做成 skill",
                },
            },
        ],
    )

    report = chat.build_usage_audit_report("智能挖机 skill AGENTS", root=self.root, max_results=5)

    self.assertIn("## AI 使用方式优化建议", report)
    self.assertIn("### 候选 AGENTS.md 规则", report)
    self.assertIn("### 候选 skill", report)
    self.assertIn("thread-background", report)
    self.assertIn("只读建议", report)
    self.assertNotIn("已写入", report)
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest tests.test_codex_chat_lib.CodexChatLibTest.test_usage_audit_suggests_agents_and_skills_without_writing_files -v`

Expected: FAIL with `AttributeError: module 'codex_chat_lib' has no attribute 'build_usage_audit_report'`.

- [x] **Step 3: Write minimal implementation**

Add `build_usage_audit_report()` and focused helpers to `scripts/codex_chat_lib.py`. The function should search sessions with existing filters, inspect user messages, create Markdown sections for `AGENTS.md`, skill, prompt habit, and not-yet-worth-solidifying candidates, and cite thread ids.

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest tests.test_codex_chat_lib.CodexChatLibTest.test_usage_audit_suggests_agents_and_skills_without_writing_files -v`

Expected: PASS.

### Task 2: CLI Entry Point

**Files:**
- Create: `scripts/build_usage_audit_report.py`

- [x] **Step 1: Write the failing command expectation**

Run: `python3 scripts/build_usage_audit_report.py "智能挖机 skill AGENTS" --root /tmp/nonexistent-codex-root`

Expected before implementation: command fails because the script file does not exist.

- [x] **Step 2: Implement CLI**

Create `scripts/build_usage_audit_report.py` with argparse options matching the problem evidence pack style: query, `--from-date`, `--to-date`, `--cwd`, `--max-results`, hidden `--root`, and `--json`.

- [x] **Step 3: Run compile check**

Run: `python3 -m compileall scripts tests`

Expected: all files compile.

### Task 3: Plugin Instructions And Docs

**Files:**
- Modify: `skills/codex-chat-retriever/SKILL.md`
- Modify: `README.md`
- Modify: `scripts/README.md`
- Modify: `.codex-plugin/plugin.json`

- [x] **Step 1: Update user-facing instructions**

Document that the feature is read-only: it suggests `AGENTS.md` or skill candidates but does not modify files unless the user explicitly asks in a later step.

- [x] **Step 2: Run full verification**

Run:

```bash
python3 -m unittest tests/test_codex_chat_lib.py -v
python3 -m compileall scripts tests
python3 scripts/build_usage_audit_report.py "AGENTS skill" --root "$PWD/.missing-codex-root" --max-results 2
```

Expected: unit tests pass, compile succeeds, and the CLI prints a no-results read-only report rather than crashing.
