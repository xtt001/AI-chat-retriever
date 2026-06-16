import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import codex_chat_lib as chat


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def append_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


class CodexChatLibTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        write_jsonl(
            self.root / "session_index.jsonl",
            [
                {
                    "id": "thread-act-50hz",
                    "thread_name": "ACT 50Hz 推理速度排查",
                    "updated_at": "2026-06-01T10:30:00Z",
                },
                {
                    "id": "thread-investment",
                    "thread_name": "投资观察 LLM 复盘",
                    "updated_at": "2026-06-02T10:30:00Z",
                },
                {
                    "id": "thread-act-only",
                    "thread_name": "讲解 ACT 论文",
                    "updated_at": "2026-06-03T10:30:00Z",
                },
            ],
        )
        write_jsonl(
            self.root / "sessions/2026/06/01/rollout-thread-act-50hz.jsonl",
            [
                {
                    "timestamp": "2026-06-01T09:00:00Z",
                    "type": "session_meta",
                    "payload": {
                        "id": "thread-act-50hz",
                        "timestamp": "2026-06-01T09:00:00Z",
                        "cwd": "/Users/xuntang/智能挖机/excavator_testbed",
                        "base_instructions": {"text": "base_instructions ACT 50Hz must stay hidden"},
                    },
                },
                {
                    "timestamp": "2026-06-01T09:01:00Z",
                    "type": "response_item",
                    "payload": {
                        "type": "message",
                        "role": "developer",
                        "content": [{"type": "text", "text": "developer prompt ACT 50Hz must stay hidden"}],
                    },
                },
                {
                    "timestamp": "2026-06-01T09:02:00Z",
                    "type": "response_item",
                    "payload": {
                        "type": "reasoning",
                        "encrypted_content": "ACT 50Hz encrypted reasoning must stay hidden",
                    },
                },
                {
                    "timestamp": "2026-06-01T09:03:00Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {"total": 1234},
                    },
                },
                {
                    "timestamp": "2026-06-01T09:04:00Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "user_message",
                        "message": "帮我找 ACT 50Hz 推理延迟，api_key=sk-testsecret12345678901234567890",
                    },
                },
                {
                    "timestamp": "2026-06-01T09:05:00Z",
                    "type": "response_item",
                    "payload": {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "text", "text": "现象是 50Hz 达不到，先检查日志。"}],
                    },
                },
                {
                    "timestamp": "2026-06-01T09:06:00Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "exec_command_end",
                        "command": ["bash", "-lc", "pytest tests/test_act.py"],
                        "cwd": "/Users/xuntang/智能挖机/excavator_testbed",
                        "exit_code": 1,
                        "aggregated_output": "FAILED test_act_latency: expected 20ms got 38ms\n" + "noise\n" * 500,
                    },
                },
                {
                    "timestamp": "2026-06-01T09:07:00Z",
                    "type": "response_item",
                    "payload": {
                        "type": "function_call_output",
                        "call_id": "call_1",
                        "output": "large raw tool output ACT 50Hz should not appear",
                    },
                },
                {
                    "timestamp": "2026-06-01T09:08:00Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "user_message",
                        "message": "network is back",
                    },
                },
                {
                    "timestamp": "2026-06-01T09:09:00Z",
                    "type": "response_item",
                    "payload": {
                        "type": "message",
                        "role": "assistant",
                        "content": [
                            {
                                "type": "text",
                                "text": "根因是推理阻塞，修复是拆分模型调用，验证结果是 pytest 通过。",
                            }
                        ],
                    },
                },
            ],
        )
        write_jsonl(
            self.root / "archived_sessions/rollout-thread-investment.jsonl",
            [
                {
                    "timestamp": "2026-06-02T09:00:00Z",
                    "type": "session_meta",
                    "payload": {
                        "id": "thread-investment",
                        "timestamp": "2026-06-02T09:00:00Z",
                        "cwd": "/Users/xuntang/investment-observer",
                    },
                },
                {
                    "timestamp": "2026-06-02T09:01:00Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "user_message",
                        "message": "投资观察 LLM 复盘今天为什么使用 preserved snapshot",
                    },
                },
            ],
        )
        write_jsonl(
            self.root / "sessions/2026/06/03/rollout-thread-act-only.jsonl",
            [
                {
                    "timestamp": "2026-06-03T09:00:00Z",
                    "type": "session_meta",
                    "payload": {
                        "id": "thread-act-only",
                        "timestamp": "2026-06-03T09:00:00Z",
                        "cwd": "/Users/xuntang/Documents/Obsidian/PersonalKnowledgeVault",
                    },
                },
                {
                    "timestamp": "2026-06-03T09:01:00Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "user_message",
                        "message": "请系统讲解 ACT、action chunking 和 temporal ensembling",
                    },
                },
            ],
        )

    def tearDown(self):
        self.tempdir.cleanup()

    def test_search_only_uses_codex_sources_and_redacts_secrets(self):
        results = chat.search_sessions("ACT 50Hz", root=self.root, max_results=5)

        self.assertEqual([result.thread_id for result in results], ["thread-act-50hz"])
        joined = "\n".join(snippet.text for snippet in results[0].snippets)
        self.assertIn("[REDACTED_SECRET]", joined)
        self.assertNotIn("sk-testsecret", joined)
        self.assertTrue(str(results[0].path).startswith(str(self.root.resolve())))

    def test_render_excerpt_filters_noise_and_summarizes_tool_output(self):
        result = chat.search_sessions("ACT 50Hz", root=self.root, max_results=1)[0]
        excerpt = chat.render_thread_excerpt(result.path, root=self.root, max_chars=5000)

        self.assertIn("帮我找 ACT 50Hz", excerpt)
        self.assertIn("pytest tests/test_act.py", excerpt)
        self.assertIn("FAILED test_act_latency", excerpt)
        self.assertNotIn("base_instructions", excerpt)
        self.assertNotIn("developer prompt", excerpt)
        self.assertNotIn("encrypted reasoning", excerpt)
        self.assertNotIn("large raw tool output", excerpt)
        self.assertLess(len(excerpt), 5000)

    def test_problem_evidence_pack_has_reconstruction_sections_and_sources(self):
        pack = chat.build_problem_evidence_pack("ACT 50Hz", root=self.root, max_results=3)

        self.assertIn("## 问题全过程还原", pack)
        self.assertIn("- 问题边界：ACT 50Hz", pack)
        self.assertIn("- 证据来源：", pack)
        self.assertIn("thread-act-50hz", pack)
        self.assertIn("## 已确认", pack)
        self.assertIn("## 待确认", pack)
        self.assertIn("## 下一轮检索建议", pack)

    def test_problem_evidence_pack_uses_relevant_context_window(self):
        pack = chat.build_problem_evidence_pack("ACT 50Hz", root=self.root, max_results=3)

        self.assertIn("- 根因：根因是推理阻塞", pack)
        self.assertIn("- 修复：根因是推理阻塞", pack)
        self.assertNotIn("network is back", pack)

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

    def test_usage_audit_avoids_color_background_and_negative_skill_false_positives(self):
        write_jsonl(
            self.root / "sessions/2026/06/05/rollout-thread-usage-false-positive.jsonl",
            [
                {
                    "timestamp": "2026-06-05T09:00:00Z",
                    "type": "session_meta",
                    "payload": {
                        "id": "thread-usage-false-positive",
                        "timestamp": "2026-06-05T09:00:00Z",
                        "cwd": "/Users/xuntang/Documents/Obsidian/PersonalKnowledgeVault",
                    },
                },
                {
                    "timestamp": "2026-06-05T09:01:00Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "user_message",
                        "message": "背景颜色纯白即可",
                    },
                },
                {
                    "timestamp": "2026-06-05T09:02:00Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "user_message",
                        "message": "这些都不是用于 vault 项目里的，目前来看 skill 我没有特别大需求意义了",
                    },
                },
                {
                    "timestamp": "2026-06-05T09:03:00Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "user_message",
                        "message": "每次都要先理解我的主线背景，再判断是否写进 AGENTS.md",
                    },
                },
            ],
        )

        report = chat.build_usage_audit_report(
            "AGENTS skill 背景",
            root=self.root,
            selected_targets=["thread-usage-false-positive"],
        )
        agents_section = report.split("### 候选 AGENTS.md 规则", 1)[1].split("### 候选 skill", 1)[0]
        skills_section = report.split("### 候选 skill", 1)[1].split("### 提示词习惯优化", 1)[0]

        self.assertNotIn("背景颜色纯白即可", agents_section)
        self.assertNotIn("没有特别大需求意义", skills_section)
        self.assertIn("每次都要先理解我的主线背景", agents_section)

    def test_retrieval_review_pack_guides_ai_thread_selection(self):
        append_jsonl(
            self.root / "session_index.jsonl",
            [
                {
                    "id": "thread-act-50hz-paper",
                    "thread_name": "ACT 论文和 50Hz 控制频率闲聊",
                    "updated_at": "2026-06-06T10:30:00Z",
                }
            ],
        )
        write_jsonl(
            self.root / "sessions/2026/06/06/rollout-thread-act-50hz-paper.jsonl",
            [
                {
                    "timestamp": "2026-06-06T09:00:00Z",
                    "type": "session_meta",
                    "payload": {
                        "id": "thread-act-50hz-paper",
                        "timestamp": "2026-06-06T09:00:00Z",
                        "cwd": "/Users/xuntang/Documents/Obsidian/PersonalKnowledgeVault",
                    },
                },
                {
                    "timestamp": "2026-06-06T09:01:00Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "user_message",
                        "message": "讲解 ACT 论文，顺便说一下机器人控制频率 50Hz 是什么概念",
                    },
                },
            ],
        )

        pack = chat.build_retrieval_review_pack("ACT 50Hz 推理延迟", root=self.root, max_results=5)

        self.assertIn("## AI 语义筛选候选包", pack)
        self.assertIn("当前 Codex 的判断任务", pack)
        self.assertIn("核心相关 / 背景相关 / 可能相关 / 误召回", pack)
        self.assertIn("不要直接把所有候选都合并", pack)
        self.assertIn("thread-act-50hz", pack)
        self.assertIn("thread-act-50hz-paper", pack)
        self.assertIn("python3 scripts/build_problem_evidence_pack.py", pack)


if __name__ == "__main__":
    unittest.main()
