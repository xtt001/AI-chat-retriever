# 迁移安装说明

这份文档说明如何把 `codex-chat-retriever` 插件迁移到另一台电脑。迁移对象只有插件源码，不包括聊天记录。

## 迁移模型

推荐模型：

```text
GitHub 仓库
  -> 同步插件代码

每台电脑自己的 ~/.codex
  -> 提供本机 VSCode Codex 聊天记录
```

也就是说：

- A 电脑开发并 push 插件代码。
- B 电脑 clone 插件代码并安装插件。
- B 电脑运行插件时，只搜索 B 电脑自己的 `~/.codex` 记录。
- 不要用 Git 同步任何 `~/.codex/sessions` 聊天记录。

## 前置条件

- 另一台电脑已安装 Codex。
- 另一台电脑有可用的 `python3`。
- 另一台电脑上如果要检索历史，需要本机已经产生过 VSCode OpenAI Codex 本地记录。

插件脚本运行只依赖 Python 标准库。

## 1. Clone 插件

建议 clone 到默认 personal plugin 路径：

```bash
mkdir -p ~/plugins
git clone https://github.com/xtt001/AI-chat-retriever.git ~/plugins/codex-chat-retriever
```

如果你 clone 到其他位置，也可以用自定义 marketplace 路径，但默认路径最省心。

## 2. 创建或更新 personal marketplace

默认 personal marketplace 文件：

```text
~/.agents/plugins/marketplace.json
```

如果文件不存在，创建以下内容：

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

如果文件已存在，只需要在 `plugins` 数组里加入这一个插件条目：

```json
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
```

不要把 marketplace 文件提交进这个插件仓库。它属于每台电脑自己的 Codex 安装配置。

## 3. 安装或刷新插件

```bash
codex plugin add codex-chat-retriever@personal
```

然后开一个新的 Codex 线程。新线程会重新加载已安装插件和 Skill。

## 4. 验证插件

在另一台电脑的插件目录里运行：

```bash
cd ~/plugins/codex-chat-retriever
python3 -m unittest tests/test_codex_chat_lib.py -v
python3 -m compileall scripts tests
python3 scripts/search_codex_chats.py "ACT 50Hz" --max-results 5
```

如果这台电脑没有包含 `ACT 50Hz` 的历史记录，搜索结果为空是正常的。可以换成那台电脑真实出现过的关键词。

## 5. 更新插件

开发电脑 push 后，另一台电脑更新：

```bash
cd ~/plugins/codex-chat-retriever
git pull
codex plugin add codex-chat-retriever@personal
```

如果更新涉及 `.codex-plugin/plugin.json`、`skills/` 或 `scripts/`，开发电脑应先刷新 cachebuster 版本戳再 push。这样另一台电脑重新安装时更容易识别新版本。

## 6. 隐私与数据边界

不要同步这些目录到 GitHub：

```text
~/.codex/session_index.jsonl
~/.codex/sessions/
~/.codex/archived_sessions/
```

原因：

- 里面是本机真实聊天记录。
- 可能包含项目路径、命令、工具输出、调试日志。
- 即使脚本输出会脱敏，原始 JSONL 文件仍不适合进入 Git 仓库。

这个插件仓库应该只包含插件源码、Skill、脚本、测试和文档。
