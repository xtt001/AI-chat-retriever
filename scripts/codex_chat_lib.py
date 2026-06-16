#!/usr/bin/env python3
"""Local VSCode Codex chat retrieval helpers.

This module intentionally reads only the local Codex session locations under
``~/.codex``. It does not inspect Copilot, ChatGPT web exports, or vault notes.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence


DEFAULT_CODEX_ROOT = Path.home() / ".codex"
SESSION_INDEX = "session_index.jsonl"
SESSION_GLOB = "sessions/**/*.jsonl"
ARCHIVED_GLOB = "archived_sessions/*.jsonl"

NOISE_PAYLOAD_TYPES = {
    "context_compacted",
    "function_call_output",
    "custom_tool_call_output",
    "reasoning",
    "task_complete",
    "task_started",
    "token_count",
    "turn_aborted",
}

SECRET_KEY_RE = re.compile(
    r"(?i)\b((?:api[_-]?key|access[_-]?token|refresh[_-]?token|auth(?:orization)?|"
    r"password|passwd|secret|client[_-]?secret)\s*[:=]\s*)(['\"]?)([^\s'\",;]+)"
)
SECRET_PATTERNS = [
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{20,}"),
    re.compile(r"\bsk-[A-Za-z0-9][A-Za-z0-9_\-]{16,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{20,}"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}"),
]
URL_CREDENTIAL_RE = re.compile(r"(https?://)([^/\s:@]+):([^@\s/]+)@")
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
TOKEN_RE = re.compile(r"[A-Za-z0-9_./:-]+|[\u4e00-\u9fff]{2,}")
IMPORTANT_OUTPUT_RE = re.compile(
    r"(?i)(error|exception|failed|failure|traceback|warning|passed|pass|success|"
    r"pytest|test|lint|build|验证|失败|错误|通过|成功|根因|修复)"
)


@dataclass
class EvidenceItem:
    timestamp: str
    role: str
    text: str
    source_type: str
    line_no: int


@dataclass
class Snippet:
    timestamp: str
    role: str
    text: str
    line_no: int


@dataclass
class SessionDoc:
    thread_id: str
    title: str
    updated_at: str
    cwd: str
    path: Path
    events: list[EvidenceItem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class SearchResult:
    thread_id: str
    title: str
    updated_at: str
    cwd: str
    path: Path
    score: float
    snippets: list[Snippet]
    warnings: list[str] = field(default_factory=list)


def checked_source_paths(root: Path | str = DEFAULT_CODEX_ROOT) -> list[Path]:
    codex_root = Path(root).expanduser()
    return [
        codex_root / SESSION_INDEX,
        codex_root / "sessions",
        codex_root / "archived_sessions",
    ]


def discover_session_files(root: Path | str = DEFAULT_CODEX_ROOT) -> list[Path]:
    codex_root = Path(root).expanduser()
    paths = list(codex_root.glob(SESSION_GLOB))
    archived_dir = codex_root / "archived_sessions"
    if archived_dir.exists():
        paths.extend(codex_root.glob(ARCHIVED_GLOB))
    return sorted({path.resolve() for path in paths})


def load_index(root: Path | str = DEFAULT_CODEX_ROOT) -> tuple[dict[str, dict[str, str]], list[str]]:
    codex_root = Path(root).expanduser()
    index_path = codex_root / SESSION_INDEX
    warnings: list[str] = []
    index: dict[str, dict[str, str]] = {}
    if not index_path.exists():
        warnings.append(f"missing index: {index_path}")
        return index, warnings

    for line_no, obj in iter_jsonl(index_path, warnings):
        thread_id = str(obj.get("id", "")).strip()
        if not thread_id:
            warnings.append(f"{index_path}:{line_no}: missing thread id")
            continue
        index[thread_id] = {
            "title": str(obj.get("thread_name") or ""),
            "updated_at": str(obj.get("updated_at") or ""),
        }
    return index, warnings


def iter_jsonl(path: Path, warnings: list[str]) -> Iterable[tuple[int, dict[str, Any]]]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line_no, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as exc:
                    warnings.append(f"{path}:{line_no}: JSON parse error: {exc.msg}")
                    continue
                if isinstance(obj, dict):
                    yield line_no, obj
                else:
                    warnings.append(f"{path}:{line_no}: expected JSON object")
    except OSError as exc:
        warnings.append(f"{path}: unable to read: {exc}")


def parse_session_file(
    path: Path | str,
    index: dict[str, dict[str, str]] | None = None,
) -> SessionDoc:
    session_path = Path(path).expanduser().resolve()
    warnings: list[str] = []
    thread_id = ""
    cwd = ""
    first_timestamp = ""
    last_timestamp = ""
    title = ""
    events: list[EvidenceItem] = []

    for line_no, obj in iter_jsonl(session_path, warnings):
        timestamp = str(obj.get("timestamp") or "")
        if timestamp:
            first_timestamp = first_timestamp or timestamp
            last_timestamp = timestamp
        payload = obj.get("payload")
        if not isinstance(payload, dict):
            continue

        if obj.get("type") == "session_meta":
            thread_id = str(payload.get("id") or thread_id)
            cwd = str(payload.get("cwd") or cwd)
            first_timestamp = first_timestamp or str(payload.get("timestamp") or "")
            continue

        payload_type = str(payload.get("type") or "")
        if payload_type == "thread_name_updated":
            title = str(payload.get("thread_name") or title)
            continue

        event = extract_evidence_item(payload, timestamp, line_no)
        if event is not None:
            events.append(event)

    if not thread_id:
        thread_id = session_path.stem
    index_entry = (index or {}).get(thread_id, {})
    title = index_entry.get("title") or title or session_path.stem
    updated_at = index_entry.get("updated_at") or last_timestamp or first_timestamp

    return SessionDoc(
        thread_id=thread_id,
        title=redact_secrets(title),
        updated_at=updated_at,
        cwd=redact_secrets(cwd),
        path=session_path,
        events=events,
        warnings=warnings,
    )


def extract_evidence_item(payload: dict[str, Any], timestamp: str, line_no: int) -> EvidenceItem | None:
    payload_type = str(payload.get("type") or "")
    if payload_type in NOISE_PAYLOAD_TYPES:
        return None

    if payload_type == "user_message":
        return build_item(timestamp, "user", payload.get("message"), payload_type, line_no)

    if payload_type == "agent_message":
        return build_item(timestamp, "assistant", payload.get("message"), payload_type, line_no)

    if payload_type == "error":
        return build_item(timestamp, "error", payload.get("message"), payload_type, line_no)

    if payload_type == "message":
        role = str(payload.get("role") or "")
        if role not in {"assistant", "user"}:
            return None
        return build_item(timestamp, role, text_from_content(payload.get("content")), payload_type, line_no)

    if payload_type == "exec_command_end":
        command = command_to_text(payload.get("command"))
        output = summarize_tool_output(
            "\n".join(
                str(payload.get(key) or "")
                for key in ("stderr", "stdout", "aggregated_output", "formatted_output")
            )
        )
        pieces = [f"命令: {command}"]
        cwd = payload.get("cwd")
        if cwd:
            pieces.append(f"cwd: {cwd}")
        if "exit_code" in payload:
            pieces.append(f"退出码: {payload.get('exit_code')}")
        if output:
            pieces.append(f"输出摘要:\n{output}")
        return build_item(timestamp, "tool", "\n".join(pieces), payload_type, line_no)

    if payload_type == "function_call":
        name = str(payload.get("name") or "tool")
        args = summarize_inline(str(payload.get("arguments") or ""), 700)
        return build_item(timestamp, "tool", f"工具调用: {name} {args}".strip(), payload_type, line_no)

    if payload_type == "custom_tool_call":
        name = str(payload.get("name") or "custom_tool")
        value = summarize_inline(str(payload.get("input") or ""), 700)
        return build_item(timestamp, "tool", f"自定义工具调用: {name} {value}".strip(), payload_type, line_no)

    if payload_type == "patch_apply_end":
        changes = payload.get("changes")
        changed_paths: list[str] = []
        if isinstance(changes, dict):
            changed_paths = sorted(str(path) for path in changes)[:20]
        status = payload.get("status") or ("success" if payload.get("success") else "")
        return build_item(
            timestamp,
            "tool",
            "补丁结果: " + ", ".join(str(value) for value in [status, *changed_paths] if value),
            payload_type,
            line_no,
        )

    if payload_type == "mcp_tool_call_end":
        invocation = payload.get("invocation")
        if isinstance(invocation, dict):
            server = invocation.get("server") or ""
            tool = invocation.get("tool") or ""
            return build_item(timestamp, "tool", f"MCP 工具: {server}/{tool}", payload_type, line_no)

    if payload_type == "web_search_end":
        return build_item(timestamp, "tool", f"网页搜索: {payload.get('query') or ''}", payload_type, line_no)

    if payload_type == "view_image_tool_call":
        return build_item(timestamp, "tool", f"查看图片: {payload.get('path') or ''}", payload_type, line_no)

    if payload_type == "dynamic_tool_call_response":
        tool = payload.get("tool") or ""
        success = payload.get("success")
        return build_item(timestamp, "tool", f"动态工具响应: {tool} success={success}", payload_type, line_no)

    return None


def build_item(
    timestamp: str,
    role: str,
    raw_text: Any,
    source_type: str,
    line_no: int,
) -> EvidenceItem | None:
    text = normalize_text(redact_secrets(str(raw_text or ""))).strip()
    if not text:
        return None
    return EvidenceItem(timestamp=timestamp, role=role, text=text, source_type=source_type, line_no=line_no)


def text_from_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    parts: list[str] = []
    for item in content:
        if isinstance(item, dict) and item.get("type") == "text":
            parts.append(str(item.get("text") or ""))
    return "\n".join(parts)


def command_to_text(command: Any) -> str:
    if isinstance(command, list):
        return " ".join(str(part) for part in command)
    return str(command or "")


def summarize_tool_output(output: str, *, max_chars: int = 1200, max_lines: int = 20) -> str:
    clean = normalize_text(redact_secrets(ANSI_RE.sub("", output))).strip()
    if not clean:
        return ""

    lines = [line.strip() for line in clean.splitlines() if line.strip()]
    important = [line for line in lines if IMPORTANT_OUTPUT_RE.search(line)]
    selected = important[:max_lines] if important else lines[: min(8, max_lines)]
    summary = "\n".join(selected)
    if len(summary) > max_chars:
        summary = summary[: max_chars - 3].rstrip() + "..."
    if len(lines) > len(selected):
        summary += f"\n... ({len(lines) - len(selected)} lines omitted)"
    return summary


def summarize_inline(text: str, max_chars: int = 500) -> str:
    value = normalize_text(redact_secrets(text)).replace("\n", " ").strip()
    if len(value) <= max_chars:
        return value
    return value[: max_chars - 3].rstrip() + "..."


def normalize_text(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")


def redact_secrets(text: str) -> str:
    value = URL_CREDENTIAL_RE.sub(r"\1[REDACTED_SECRET]@", text)
    value = SECRET_KEY_RE.sub(lambda match: f"{match.group(1)}[REDACTED_SECRET]", value)
    for pattern in SECRET_PATTERNS:
        value = pattern.sub("[REDACTED_SECRET]", value)
    return value


def tokenize_query(query: str) -> list[str]:
    tokens = base_query_tokens(query)
    expanded: list[str] = []
    for token in tokens:
        if token not in expanded:
            expanded.append(token)
        if re.fullmatch(r"[\u4e00-\u9fff]{4,}", token):
            for index in range(len(token) - 1):
                bigram = token[index : index + 2]
                if bigram not in expanded:
                    expanded.append(bigram)
    return expanded


def base_query_tokens(query: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(query)]


def score_blob(
    text: str,
    tokens: Sequence[str],
    exact_query: str,
    weight: float,
    matched_tokens: set[str] | None = None,
) -> float:
    lower = text.lower()
    score = 0.0
    if exact_query and exact_query in lower:
        score += weight * 3
    for token in tokens:
        count = lower.count(token)
        if count:
            if matched_tokens is not None:
                matched_tokens.add(token)
            score += weight * min(count, 5)
    return score


def minimum_token_coverage(tokens: Sequence[str]) -> int:
    if len(tokens) <= 1:
        return 1
    return 2


def search_sessions(
    query: str,
    *,
    root: Path | str = DEFAULT_CODEX_ROOT,
    max_results: int = 10,
    from_date: str | None = None,
    to_date: str | None = None,
    cwd_filter: str | None = None,
) -> list[SearchResult]:
    index, index_warnings = load_index(root)
    tokens = tokenize_query(query)
    coverage_tokens = base_query_tokens(query)
    exact_query = query.lower().strip()
    results: list[SearchResult] = []

    for path in discover_session_files(root):
        doc = parse_session_file(path, index)
        doc.warnings.extend(index_warnings)
        if not date_allowed(doc.updated_at, from_date, to_date):
            continue
        if cwd_filter and cwd_filter.lower() not in doc.cwd.lower():
            continue
        if not has_minimum_token_coverage(doc, coverage_tokens):
            continue

        event_scores: list[tuple[float, EvidenceItem]] = []
        matched_tokens: set[str] = set()
        score = 0.0
        score += score_blob(doc.title, tokens, exact_query, 12, matched_tokens)
        score += score_blob(doc.cwd, tokens, exact_query, 4, matched_tokens)
        for event in doc.events:
            weight = {"user": 10, "assistant": 6, "error": 8, "tool": 4}.get(event.role, 3)
            event_score = score_blob(event.text, tokens, exact_query, weight, matched_tokens)
            if event_score:
                event_scores.append((event_score, event))
                score += event_score

        if score <= 0:
            continue

        snippets = [
            Snippet(
                timestamp=event.timestamp,
                role=event.role,
                text=make_snippet(event.text, tokens, exact_query),
                line_no=event.line_no,
            )
            for _, event in sorted(event_scores, key=lambda item: item[0], reverse=True)[:3]
        ]
        if not snippets:
            snippets.append(
                Snippet(
                    timestamp=doc.updated_at,
                    role="meta",
                    text=make_snippet(f"{doc.title}\n{doc.cwd}", tokens, exact_query),
                    line_no=0,
                )
            )
        results.append(
            SearchResult(
                thread_id=doc.thread_id,
                title=doc.title,
                updated_at=doc.updated_at,
                cwd=doc.cwd,
                path=doc.path,
                score=round(score, 2),
                snippets=snippets,
                warnings=doc.warnings,
            )
        )

    results.sort(key=lambda item: (item.score, item.updated_at), reverse=True)
    return results[:max_results]


def has_minimum_token_coverage(doc: SessionDoc, tokens: Sequence[str]) -> bool:
    if not tokens:
        return False
    combined = "\n".join([doc.title, doc.cwd, *(event.text for event in doc.events)]).lower()
    matched = {token for token in tokens if token in combined}
    return len(matched) >= minimum_token_coverage(tokens)


def date_allowed(value: str, from_date: str | None, to_date: str | None) -> bool:
    date_value = (value or "")[:10]
    if from_date and date_value and date_value < from_date:
        return False
    if to_date and date_value and date_value > to_date:
        return False
    return True


def make_snippet(text: str, tokens: Sequence[str], exact_query: str, max_chars: int = 220) -> str:
    clean = " ".join(text.split())
    lower = clean.lower()
    positions = [lower.find(exact_query)] if exact_query else []
    positions.extend(lower.find(token) for token in tokens)
    positions = [position for position in positions if position >= 0]
    if not positions or len(clean) <= max_chars:
        return summarize_inline(clean, max_chars)

    center = min(positions)
    start = max(0, center - max_chars // 3)
    end = min(len(clean), start + max_chars)
    start = max(0, end - max_chars)
    snippet = clean[start:end].strip()
    if start:
        snippet = "..." + snippet
    if end < len(clean):
        snippet += "..."
    return snippet


def resolve_session_target(target: Path | str, root: Path | str = DEFAULT_CODEX_ROOT) -> Path:
    target_path = Path(target).expanduser()
    if target_path.exists():
        return target_path.resolve()

    index, _ = load_index(root)
    for path in discover_session_files(root):
        doc = parse_session_file(path, index)
        if target == doc.thread_id or str(target).lower() in doc.title.lower():
            return doc.path
    raise FileNotFoundError(f"No Codex session matched: {target}")


def render_thread_excerpt(
    target: Path | str,
    *,
    root: Path | str = DEFAULT_CODEX_ROOT,
    max_chars: int = 12000,
    include_terms: Sequence[str] | None = None,
    exclude_terms: Sequence[str] | None = None,
) -> str:
    path = resolve_session_target(target, root)
    index, _ = load_index(root)
    doc = parse_session_file(path, index)
    include = [term.lower() for term in include_terms or [] if term]
    exclude = [term.lower() for term in exclude_terms or [] if term]
    lines = [
        "# 会话摘录",
        "",
        f"- 标题：{doc.title}",
        f"- Thread ID：{doc.thread_id}",
        f"- 时间：{doc.updated_at}",
        f"- 工作目录：{doc.cwd or '未知'}",
        f"- 文件：{doc.path}",
        "",
        "## 片段",
    ]

    for event in doc.events:
        lower = event.text.lower()
        if include and not any(term in lower for term in include):
            continue
        if exclude and any(term in lower for term in exclude):
            continue
        block = f"[{event.timestamp or 'unknown'}] {event.role} L{event.line_no}\n{event.text}"
        if len("\n".join(lines)) + len(block) + 2 > max_chars:
            lines.append("")
            lines.append(f"... 已截断到 {max_chars} 字符，可用 --max-chars 增大。")
            break
        lines.append("")
        lines.append(block)

    if doc.warnings:
        lines.append("")
        lines.append("## 解析警告")
        for warning in doc.warnings[:10]:
            lines.append(f"- {warning}")
    return "\n".join(lines)


def build_problem_evidence_pack(
    query: str,
    *,
    root: Path | str = DEFAULT_CODEX_ROOT,
    selected_targets: Sequence[str] | None = None,
    max_results: int = 5,
    from_date: str | None = None,
    to_date: str | None = None,
    cwd_filter: str | None = None,
) -> str:
    index, _ = load_index(root)
    if selected_targets:
        docs = [parse_session_file(resolve_session_target(target, root), index) for target in selected_targets]
        results = [
            SearchResult(
                thread_id=doc.thread_id,
                title=doc.title,
                updated_at=doc.updated_at,
                cwd=doc.cwd,
                path=doc.path,
                score=0,
                snippets=[],
                warnings=doc.warnings,
            )
            for doc in docs
        ]
    else:
        results = search_sessions(
            query,
            root=root,
            max_results=max_results,
            from_date=from_date,
            to_date=to_date,
            cwd_filter=cwd_filter,
        )
        docs = [parse_session_file(result.path, index) for result in results]

    tokens = tokenize_query(query)
    timeline: list[tuple[str, SessionDoc, EvidenceItem]] = []
    for doc in docs:
        for event in relevant_timeline_events(doc, tokens, query):
            if event.role == "user" and not event_matches(event, tokens, query):
                continue
            if is_low_value_context_event(event):
                continue
            if event_matches(event, tokens, query) or is_problem_context_event(event):
                timeline.append((event.timestamp, doc, event))
    timeline.sort(key=lambda item: item[0])
    timeline = timeline[:18]

    phenomenon = first_matching(timeline, roles={"user", "error"}, tokens=tokens, fallback="待确认，需要用户指出最能代表问题现象的片段。")
    attempts = matching_lines(timeline, r"(?i)(try|attempt|failed|error|排查|尝试|失败|错误|检查|定位)", limit=5)
    root_cause = first_keyword_line(timeline, r"(?i)(root cause|cause|根因|原因)")
    fix = first_keyword_line(timeline, r"(?i)(fix|fixed|修复|解决|改成|调整)")
    verification = first_keyword_line(timeline, r"(?i)(verify|verified|passed|pass|test|验证|通过|成功|pytest)")

    lines = [
        "## 问题全过程还原",
        "",
        f"- 问题边界：{query}",
        f"- 现象：{phenomenon}",
        f"- 关键上下文：{context_summary(results)}",
        "- 排查时间线：",
    ]
    if timeline:
        for timestamp, doc, event in timeline:
            lines.append(
                f"  - {timestamp or doc.updated_at} | {doc.thread_id} | {event.role} | "
                f"{make_snippet(event.text, tokens, query.lower(), 180)}"
            )
    else:
        lines.append("  - 暂无可用证据。")

    lines.extend(
        [
            f"- 尝试过但排除的方向：{attempts or '待确认，当前证据只显示了候选排查动作。'}",
            f"- 根因：{root_cause or '待确认，脚本未从证据中识别到明确根因。'}",
            f"- 修复：{fix or '待确认，脚本未从证据中识别到明确修复动作。'}",
            f"- 验证：{verification or '待确认，脚本未从证据中识别到明确验证结果。'}",
            "- 可复用经验：待确认，建议由用户在确认根因和修复后补一句可迁移结论。",
            "- 仍不确定的点：哪些会话属于同一个问题、根因和最终验证是否已经完整覆盖。",
            "- 证据来源：",
        ]
    )
    for result in results:
        lines.append(
            f"  - {result.thread_id} | {result.title} | {result.updated_at or 'unknown'} | {result.path}"
        )

    lines.extend(
        [
            "",
            "## 已确认",
            "- 已确认搜索范围仅为 VSCode Codex 本地记录。",
            "- 已确认本次输出是证据驱动还原草稿，不自动生成正式 Problem Card。",
            "",
            "## 待确认",
            "- 请确认以上会话是否属于同一个问题。",
            "- 请确认根因、修复、验证是否需要改写或补证据。",
            "",
            "## 下一轮检索建议",
            f"- 继续搜：{query} 根因",
            f"- 继续搜：{query} 验证",
            "- 如果混入了不同问题，可以指定要排除的 thread id。",
        ]
    )
    return "\n".join(lines)


def relevant_timeline_events(
    doc: SessionDoc,
    tokens: Sequence[str],
    query: str,
    *,
    before: int = 1,
    after: int = 3,
) -> list[EvidenceItem]:
    direct_indexes = [
        index
        for index, event in enumerate(doc.events)
        if event_matches(event, tokens, query) or event.role == "error"
    ]
    if not direct_indexes:
        return []

    selected_indexes: set[int] = set()
    for index in direct_indexes:
        start = max(0, index - before)
        end = min(len(doc.events), index + after + 1)
        selected_indexes.update(range(start, end))
    return [doc.events[index] for index in sorted(selected_indexes)]


def is_problem_context_event(event: EvidenceItem) -> bool:
    if event.role == "error":
        return True
    return bool(
        re.search(
            r"(?i)(root cause|cause|fix|fixed|verify|verified|passed|failed|pytest|"
            r"根因|原因|修复|解决|验证|通过|失败|错误|现象|检查|定位|调整)",
            event.text,
        )
    )


def is_low_value_context_event(event: EvidenceItem) -> bool:
    text = event.text.strip().lower()
    return text in {"network is back", "ok", "好的", "继续", "go on"}


def build_usage_audit_report(
    query: str,
    *,
    root: Path | str = DEFAULT_CODEX_ROOT,
    selected_targets: Sequence[str] | None = None,
    max_results: int = 8,
    from_date: str | None = None,
    to_date: str | None = None,
    cwd_filter: str | None = None,
) -> str:
    index, _ = load_index(root)
    if selected_targets:
        docs = [parse_session_file(resolve_session_target(target, root), index) for target in selected_targets]
        results = [
            SearchResult(
                thread_id=doc.thread_id,
                title=doc.title,
                updated_at=doc.updated_at,
                cwd=doc.cwd,
                path=doc.path,
                score=0,
                snippets=[],
                warnings=doc.warnings,
            )
            for doc in docs
        ]
    else:
        results = search_sessions(
            query,
            root=root,
            max_results=max_results,
            from_date=from_date,
            to_date=to_date,
            cwd_filter=cwd_filter,
        )
        docs = [parse_session_file(result.path, index) for result in results]

    evidence = usage_audit_evidence(docs, query)
    lines = [
        "## AI 使用方式优化建议",
        "",
        "搜索范围：仅 VSCode Codex 本地记录；不搜索 Copilot、Web ChatGPT、Obsidian 或其他聊天记录。",
        "输出性质：只读建议；不会修改 AGENTS.md、不会创建或更新 skill 文件。",
        f"查询：{query}",
        "",
        "### 候选 AGENTS.md 规则",
    ]
    lines.extend(format_usage_suggestions(evidence["agents"], "暂未发现足够明确的 AGENTS.md 候选。"))
    lines.extend(["", "### 候选 skill"])
    lines.extend(format_usage_suggestions(evidence["skills"], "暂未发现足够明确的 skill 候选。"))
    lines.extend(["", "### 提示词习惯优化"])
    lines.extend(format_usage_suggestions(evidence["prompt_habits"], "暂未发现明显的提示词习惯候选。"))
    lines.extend(["", "### 暂不建议固化"])
    lines.extend(format_usage_suggestions(evidence["defer"], "没有明显需要标记为暂缓固化的片段。"))
    lines.extend(["", "### 证据来源"])
    if results:
        for result in results:
            lines.append(
                f"- {result.thread_id} | {result.title} | {result.updated_at or 'unknown'} | {result.path}"
            )
    else:
        lines.append("- 未找到匹配会话。建议换用更宽的关键词，或加入项目目录名、反复出现的短语。")
    lines.extend(
        [
            "",
            "### 下一步",
            "- 先人工判断哪些建议真的稳定、可迁移，再决定是否改 AGENTS.md 或新建 skill。",
            "- 对证据不足的条目，建议用更窄关键词或指定 thread id 再跑一次。",
        ]
    )
    return "\n".join(lines)


def build_retrieval_review_pack(
    query: str,
    *,
    root: Path | str = DEFAULT_CODEX_ROOT,
    max_results: int = 8,
    from_date: str | None = None,
    to_date: str | None = None,
    cwd_filter: str | None = None,
) -> str:
    results = search_sessions(
        query,
        root=root,
        max_results=max_results,
        from_date=from_date,
        to_date=to_date,
        cwd_filter=cwd_filter,
    )
    lines = [
        "## AI 语义筛选候选包",
        "",
        "搜索范围：仅 VSCode Codex 本地记录；不搜索 Copilot、Web ChatGPT、Obsidian 或其他聊天记录。",
        f"查询：{query}",
        "",
        "### 当前 Codex 的判断任务",
        "- 先理解用户真正想找的是哪个问题、项目、阶段和决策链。",
        "- 逐个阅读候选会话的标题、cwd、时间和命中片段。",
        "- 将每个候选标为：核心相关 / 背景相关 / 可能相关 / 误召回。",
        "- 不要直接把所有候选都合并；只把核心相关和用户确认的可能相关 thread id 用于后续重建。",
        "- 如果证据不足，先展开候选会话，不要编造根因、修复或结论。",
        "",
        "### 判断标准",
        "- 核心相关：命中用户当前问题的对象、故障/需求、工程上下文和关键约束。",
        "- 背景相关：能解释概念或历史背景，但不是当前问题主线。",
        "- 可能相关：片段不够，需要先展开确认。",
        "- 误召回：只是共享词汇、文件名、普通背景词或历史测试命令。",
        "",
        "### 候选会话",
    ]
    if not results:
        lines.append("- 未找到候选会话。建议换关键词、加 cwd、加错误信息或使用更具体的工程短语。")
    for index, result in enumerate(results, 1):
        lines.extend(
            [
                f"{index}. {result.title}",
                f"- Thread ID：{result.thread_id}",
                f"- 时间：{result.updated_at or '未知'}",
                f"- 工作目录：{result.cwd or '未知'}",
                f"- 机器相关度：{result.score}",
                f"- 文件：{result.path}",
                "- 命中片段：",
            ]
        )
        for snippet in result.snippets:
            lines.append(f"  - {snippet.timestamp or 'unknown'} {snippet.role} L{snippet.line_no}: {snippet.text}")
        lines.extend(
            [
                "- AI 判断：待当前 Codex 标注为核心相关 / 背景相关 / 可能相关 / 误召回",
                "",
            ]
        )

    lines.extend(
        [
            "### 当前 Codex 应输出",
            "- 核心相关 thread ids：",
            "- 背景相关 thread ids：",
            "- 需要展开确认 thread ids：",
            "- 排除 thread ids：",
            "- 判断理由：每个核心相关 thread 用一句话说明为什么符合当前需求。",
            "",
            "### 后续命令模板",
            f"python3 scripts/build_problem_evidence_pack.py {json.dumps(query, ensure_ascii=False)} --threads <核心相关thread-id逗号列表>",
        ]
    )
    return "\n".join(lines).rstrip()


def usage_audit_evidence(docs: Sequence[SessionDoc], query: str) -> dict[str, list[str]]:
    tokens = tokenize_query(query)
    buckets: dict[str, list[str]] = {
        "agents": [],
        "skills": [],
        "prompt_habits": [],
        "defer": [],
    }
    seen: dict[str, set[str]] = {name: set() for name in buckets}

    for doc in docs:
        for event in doc.events:
            if event.role != "user":
                continue
            lower = event.text.lower()
            if tokens and not event_matches(event, tokens, query):
                continue
            for bucket in classify_usage_candidate(event.text):
                candidate = make_usage_candidate(doc, event, tokens, query, bucket)
                if not candidate:
                    continue
                if candidate not in seen[bucket]:
                    buckets[bucket].append(candidate)
                    seen[bucket].add(candidate)

    return buckets


def classify_usage_candidate(text: str) -> list[str]:
    lower = text.lower()
    if is_negative_solidification_request(lower):
        return ["defer"]
    if is_agents_candidate(lower):
        return ["agents"]
    if is_skill_candidate(lower):
        return ["skills"]
    if re.search(r"反复|每次|总是|经常|需要我|纠正|强调|不要|先问|澄清", lower):
        return ["prompt_habits"]
    return ["defer"]


def is_negative_solidification_request(lower: str) -> bool:
    return bool(re.search(r"不需要|不用|暂时不|先不要|没有.{0,8}需求|不是用于|意义不大", lower))


def is_agents_candidate(lower: str) -> bool:
    if re.search(r"背景颜色|背景色|背景图|纯白|深色|浅色", lower):
        return False
    if re.search(r"agents?\.md|agent markdown", lower):
        return True
    durable_context = re.search(r"background|背景|主线|共同认知|默认|偏好|工作习惯", lower)
    repeated_signal = re.search(r"每次|反复|总是|经常|写进|加入|沉淀|固化|不用介绍|先理解", lower)
    return bool(durable_context and repeated_signal)


def is_skill_candidate(lower: str) -> bool:
    workflow_signal = re.search(r"流程|反复做|重复|自动化|先.+再.+最后", lower)
    skill_signal = re.search(r"\bskill\b|技能", lower)
    solidify_signal = re.search(r"做成|创建|新建|固化|沉淀|适合|值得|反复|流程", lower)
    return bool((skill_signal and solidify_signal) or workflow_signal)


def make_usage_candidate(
    doc: SessionDoc,
    event: EvidenceItem,
    tokens: Sequence[str],
    query: str,
    bucket: str,
) -> str:
    snippet = make_snippet(event.text, tokens, query.lower(), 180)
    suggestion = usage_suggestion_label(bucket)
    return (
        f"- 建议：{suggestion}\n"
        f"  - 证据：{doc.thread_id} | {doc.title} | {event.timestamp or doc.updated_at} | L{event.line_no}\n"
        f"  - 片段：{snippet}"
    )


def usage_suggestion_label(bucket: str) -> str:
    if bucket == "agents":
        return "把反复出现的背景、默认偏好或协作规则整理成候选 AGENTS.md 规则。"
    if bucket == "skills":
        return "把反复出现、步骤稳定的工作流整理成候选 skill。"
    if bucket == "prompt_habits":
        return "把常见纠偏点改写成更短、更稳定的提示词习惯。"
    return "先保留为观察项，暂不固化。"


def format_usage_suggestions(items: Sequence[str], empty_message: str) -> list[str]:
    if not items:
        return [f"- {empty_message}"]
    return list(items)


def event_matches(event: EvidenceItem, tokens: Sequence[str], query: str) -> bool:
    lower = event.text.lower()
    exact = query.lower().strip()
    return bool((exact and exact in lower) or any(token in lower for token in tokens))


def first_matching(
    timeline: Sequence[tuple[str, SessionDoc, EvidenceItem]],
    *,
    roles: set[str],
    tokens: Sequence[str],
    fallback: str,
) -> str:
    for _, _, event in timeline:
        if event.role in roles and (not tokens or event_matches(event, tokens, " ".join(tokens))):
            return make_snippet(event.text, tokens, " ".join(tokens), 180)
    return fallback


def matching_lines(timeline: Sequence[tuple[str, SessionDoc, EvidenceItem]], pattern: str, limit: int) -> str:
    regex = re.compile(pattern)
    snippets: list[str] = []
    for _, _, event in timeline:
        if regex.search(event.text):
            snippets.append(make_snippet(event.text, [], "", 140))
        if len(snippets) >= limit:
            break
    return "；".join(snippets)


def first_keyword_line(timeline: Sequence[tuple[str, SessionDoc, EvidenceItem]], pattern: str) -> str:
    regex = re.compile(pattern)
    for _, _, event in timeline:
        if regex.search(event.text):
            return make_snippet(event.text, [], "", 180)
    return ""


def context_summary(results: Sequence[SearchResult]) -> str:
    if not results:
        return "没有找到候选会话。"
    cwd_values = []
    titles = []
    for result in results[:5]:
        if result.cwd and result.cwd not in cwd_values:
            cwd_values.append(result.cwd)
        if result.title and result.title not in titles:
            titles.append(result.title)
    parts = []
    if titles:
        parts.append("标题：" + "；".join(titles[:3]))
    if cwd_values:
        parts.append("工作目录：" + "；".join(cwd_values[:3]))
    return "；".join(parts) if parts else "候选会话缺少标题和工作目录。"


def format_search_results(
    query: str,
    results: Sequence[SearchResult],
    *,
    root: Path | str = DEFAULT_CODEX_ROOT,
    max_results: int = 10,
) -> str:
    paths = checked_source_paths(root)
    lines = [
        "## 相关会话",
        "",
        "搜索范围：仅 VSCode Codex 本地记录；不搜索 Copilot、Web ChatGPT 或其他聊天记录。",
        "检查路径：",
    ]
    for path in paths:
        lines.append(f"- {path}")

    if not any(path.exists() for path in paths):
        lines.append("")
        lines.append("未找到 VSCode Codex 本地记录。")
        return "\n".join(lines)

    if not results:
        lines.extend(
            [
                "",
                f"未找到与 `{query}` 匹配的会话。",
                "建议：减少关键词、尝试英文缩写、加入项目目录名或错误信息。",
            ]
        )
        return "\n".join(lines)

    lines.append("")
    for index, result in enumerate(results[:max_results], 1):
        lines.extend(
            [
                f"{index}. {result.title}",
                f"- 时间：{result.updated_at or '未知'}",
                f"- 工作目录：{result.cwd or '未知'}",
                f"- Thread ID：{result.thread_id}",
                f"- 相关度：{result.score}",
                f"- 文件：{result.path}",
                "- 命中线索：",
            ]
        )
        for snippet in result.snippets:
            lines.append(f"  - {snippet.timestamp or 'unknown'} {snippet.role} L{snippet.line_no}: {snippet.text}")
        lines.append("- 建议动作：展开 / 合并到问题全过程 / 排除")
        lines.append("")

    if len(results) > max_results:
        lines.append(f"还有 {len(results) - max_results} 个匹配未展开。")
    return "\n".join(lines).rstrip()


def search_results_to_dicts(results: Sequence[SearchResult]) -> list[dict[str, Any]]:
    payload = []
    for result in results:
        payload.append(
            {
                "thread_id": result.thread_id,
                "title": result.title,
                "updated_at": result.updated_at,
                "cwd": result.cwd,
                "path": str(result.path),
                "score": result.score,
                "snippets": [
                    {
                        "timestamp": snippet.timestamp,
                        "role": snippet.role,
                        "text": snippet.text,
                        "line_no": snippet.line_no,
                    }
                    for snippet in result.snippets
                ],
                "warnings": result.warnings,
            }
        )
    return payload
