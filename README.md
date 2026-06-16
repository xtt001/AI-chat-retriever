# Codex Chat Retriever

个人 Codex 插件，用于在当前电脑上检索、筛选和还原 VSCode/OpenAI Codex 的本地聊天记录。

这个插件的日常入口是 Codex 对话，不是命令行。安装后，你可以在新的 Codex session 里直接说：

```text
帮我找之前 ACT 50Hz 推理延迟那个问题的全过程
```

Codex 会先调用插件检索候选会话，再在当前 session 里判断哪些 thread 真正相关，必要时展开候选，最后只用筛选后的证据还原问题过程。

## 数据范围

当前只读取本机 Codex 记录：

- `~/.codex/session_index.jsonl`
- `~/.codex/sessions/**/*.jsonl`
- `~/.codex/archived_sessions/*.jsonl`

它不会搜索 GitHub Copilot、Web ChatGPT、Obsidian、浏览器历史或其他聊天记录。这个仓库只迁移插件代码，不迁移任何聊天记录。

## 能做什么

- 搜索本机 Codex 历史会话，返回标题、时间、工作目录、thread id 和证据片段。
- 生成 AI 语义筛选候选包，让当前 Codex session 先判断候选是核心相关、背景相关、可能相关还是误召回。
- 基于筛选后的 thread ids 还原问题全过程，包括现象、排查时间线、根因、修复、验证和证据来源。
- 分析过往 Codex 使用方式，给出可沉淀到 `AGENTS.md` 或 skill 的只读建议。
- 过滤系统提示、developer prompt、加密 reasoning、token 统计和大段工具输出。
- 对疑似密钥、token、password 等敏感内容做 `[REDACTED_SECRET]` 脱敏。

Problem Card 生成目前只预留，不会自动创建正式 Problem Card。

## 推荐用法

在 Codex 里自然描述你的需求即可：

```text
帮我找之前解决 ACT 50Hz 推理速度问题的全过程
```

```text
从我过去的 Codex 聊天里看看，有哪些背景或流程值得写进 AGENTS.md 或做成 skill
```

```text
展开这个 thread 的关键证据
```

对于宽泛问题，插件会采用两段式流程：

```text
候选检索 -> 当前 Codex 语义筛选 -> 精确 thread 证据重建
```

这一步里的 AI 判断发生在当前 Codex session 中。脚本本身不会直接调用 OpenAI API，也不会把原始聊天记录上传到额外服务。

## 安装到另一台电脑

先 clone 插件代码：

```bash
mkdir -p ~/plugins
git clone https://github.com/xtt001/AI-chat-retriever.git ~/plugins/codex-chat-retriever
```

然后创建或更新 personal marketplace：

```text
~/.agents/plugins/marketplace.json
```

如果文件不存在，可以创建以下内容：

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

安装或刷新插件：

```bash
codex plugin add codex-chat-retriever@personal
```

安装后请开一个新的 Codex 线程，让新 session 重新加载插件和 skill。

更详细的迁移步骤见 [docs/migration-install.md](docs/migration-install.md)。

## 更新

```bash
cd ~/plugins/codex-chat-retriever
git pull
codex plugin add codex-chat-retriever@personal
```

如果更新涉及 `.codex-plugin/plugin.json`、`skills/` 或 `scripts/`，建议先更新插件版本戳，再重新安装：

```bash
python3 <plugin-creator>/scripts/update_plugin_cachebuster.py ~/plugins/codex-chat-retriever
codex plugin add codex-chat-retriever@personal
```

## 隐私边界

不要把这些本机聊天记录提交到 GitHub：

```text
~/.codex/session_index.jsonl
~/.codex/sessions/
~/.codex/archived_sessions/
```

这些文件可能包含私密对话、项目路径、命令输出、调试日志或敏感信息。插件仓库应该只包含插件源码、Skill、脚本、测试和文档。

## 开发者验证

下面这些命令用于维护或开发插件。日常使用者不需要手动运行它们。

```bash
python3 -m unittest tests/test_codex_chat_lib.py -v
python3 -m compileall scripts tests
python3 scripts/evaluate_retrieval_quality.py
python3 scripts/search_codex_chats.py "ACT 50Hz" --max-results 5
python3 scripts/build_retrieval_review_pack.py "ACT 50Hz" --max-results 5
python3 scripts/build_usage_audit_report.py "AGENTS skill 反复背景" --max-results 5
```

插件脚本运行只依赖 Python 标准库。插件校验可能需要 plugin-creator 的校验脚本；如果本机 Python 缺少 `PyYAML`，可以在临时虚拟环境里安装校验依赖。
