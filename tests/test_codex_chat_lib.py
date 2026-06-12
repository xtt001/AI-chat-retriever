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


if __name__ == "__main__":
    unittest.main()
