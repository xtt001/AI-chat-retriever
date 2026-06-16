# Codex Chat Retriever

个人 Codex 插件，用于检索和还原本机 VSCode OpenAI Codex 的本地聊天记录。

第一版只搜索当前电脑上的 Codex 本地记录：

- `~/.codex/session_index.jsonl`
- `~/.codex/sessions/**/*.jsonl`
- `~/.codex/archived_sessions/*.jsonl`

它不会搜索 GitHub Copilot、Web ChatGPT、Obsidian 或其他聊天记录。

## 功能

- A 搜索结果：按关键词找到相关会话、时间、工作目录、thread id 和证据片段。
- B 问题全过程还原：把多个片段整理成证据驱动的问题解决过程草稿。
- C Problem Card：只预留，不会自动生成正式 Problem Card。
- D AI 使用方式优化建议：从过往 Codex 对话中找出可沉淀到 `AGENTS.md` 或 skill 的候选项，只给只读建议，不自动改文件。
- E AI 语义筛选候选包：先给当前 Codex session 一组候选会话和判断标准，由 AI 在对话中筛出真正相关的 thread ids，再进入问题还原。
- 默认过滤系统提示、developer prompt、加密 reasoning、token 统计、大段工具输出。
- 对密钥、token、password 等疑似敏感内容做 `[REDACTED_SECRET]` 脱敏。

## 安装到另一台电脑

这个仓库只迁移插件代码，不迁移聊天记录。另一台电脑安装后，只会分析那台电脑自己的 `~/.codex` 本地记录。

```bash
git clone https://github.com/xtt001/AI-chat-retriever.git ~/plugins/codex-chat-retriever
```

然后在另一台电脑创建或更新 personal marketplace：

```json
{
  "name": "personal",
  "interface": {
    "displayName": "Personal"
  },
  "plugins": [
    {
      "name": "codex-chat-retriever",
      "source": {
        "source": "local",
        "path": "./plugins/codex-chat-retriever"
      },
      "policy": {
        "installation": "AVAILABLE",
        "authentication": "ON_INSTALL"
      },
      "category": "Productivity"
    }
  ]
}
```

文件位置：

```text
~/.agents/plugins/marketplace.json
```

安装或刷新插件：

```bash
codex plugin add codex-chat-retriever@personal
```

安装后请开一个新的 Codex 线程测试插件。

更详细的迁移步骤见 [docs/migration-install.md](docs/migration-install.md)。

## 更新

```bash
cd ~/plugins/codex-chat-retriever
git pull
codex plugin add codex-chat-retriever@personal
```

如果改动了插件 manifest、Skill 或脚本，建议更新版本戳后再重新安装：

```bash
python3 <plugin-creator>/scripts/update_plugin_cachebuster.py ~/plugins/codex-chat-retriever
codex plugin add codex-chat-retriever@personal
```

## 本地验证

```bash
python3 -m unittest tests/test_codex_chat_lib.py -v
python3 -m compileall scripts tests
python3 scripts/search_codex_chats.py "ACT 50Hz" --max-results 5
python3 scripts/build_retrieval_review_pack.py "ACT 50Hz" --max-results 5
python3 scripts/build_usage_audit_report.py "AGENTS skill 反复背景" --max-results 5
```

插件校验需要 plugin-creator 的校验脚本；如果本机 Python 没有 `PyYAML`，可以在临时虚拟环境里安装校验依赖。插件运行本身只依赖 Python 标准库。

## 隐私边界

不要把 `~/.codex/session_index.jsonl`、`~/.codex/sessions` 或 `~/.codex/archived_sessions` 提交到 GitHub。这些文件可能包含私密对话、路径、命令输出或敏感信息。
