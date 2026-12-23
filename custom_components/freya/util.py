"""Utility functions for Freya integration.
Freya 集成通用工具函数。
"""

from __future__ import annotations

import html
import re

_CLEAN_RULES: list[tuple[re.Pattern[str], str]] = [
    # 1. Remove YAML Front Matter.
    # 移除 YAML Front Matter。
    (re.compile(r"\A---\r?\n[\s\S]*?\r?\n---\r?\n?"), ""),

    # 2. Strip code block wrappers and preserve inner text.
    # 移除代码块外壳标记，保留内部文字。
    (re.compile(r"^[ \t]*```[^\r\n]*\r?\n([\s\S]*?)^[ \t]*```[ \t]*$", re.MULTILINE), r"\1"),
    (re.compile(r"```+([^`]+?)```+"), r"\1"),
    (re.compile(r"`([^`\r\n]+)`"), r"\1"),

    # 3. Remove HTML comments, bare URLs, and standard HTML tags.
    # 移除 HTML 注释、裸链接与标准 HTML 标签。
    (re.compile(r"<!--[\s\S]*?-->"), ""),
    (re.compile(r"<(?:https?://|mailto:)[^>\s]+>"), ""),
    (re.compile(r"</?[a-zA-Z][^>]*>"), ""),

    # 4. Remove image syntax and extract link text.
    # 移除图片语法，提取普通链接文字。
    (re.compile(r"!\[([^\]]*)\]\([^)]*\)"), ""),
    (re.compile(r"\[([^\]]*)\]\([^)]*\)"), r"\1"),

    # 5. Remove Markdown footnote definitions and references.
    # 移除 Markdown 脚注定义与引用。
    (re.compile(r"^[ \t]*\[\^[^\]]+\]:.*$\r?\n?", re.MULTILINE), ""),
    (re.compile(r"\[\^[^\]]+\]"), ""),

    # 6. Table formatting: remove header dividers, trim border pipes, and convert column pipes to spaces.
    # 表格处理：删除表头分割线，去除首尾竖线，列分隔符转为空格。
    (re.compile(r"^[ \t]*\|?[ \t:-]+\|[ \t:|-]*$\r?\n?", re.MULTILINE), ""),
    (re.compile(r"^[ \t]*\||\|[ \t]*$", re.MULTILINE), ""),
    (re.compile(r"\|"), " "),

    # 7. Block-level markup: blockquotes, horizontal rules, headings, task checkboxes, and lists.
    # 块级标记：引用、分割线、标题、任务框与列表。
    (re.compile(r"^[ \t]{0,3}(?:>[ \t]*)+", re.MULTILINE), ""),
    (re.compile(r"^[ \t]{0,3}(?:(?:-[ \t]*){3,}|(?:\*[ \t]*){3,}|(?:_[ \t]*){3,})$", re.MULTILINE), ""),
    (re.compile(r"^[ \t]{0,3}#{1,6}[ \t]+(.*?)[ \t]*#*[ \t]*$", re.MULTILINE), r"\1"),
    (re.compile(r"^[ \t]{0,3}#{1,6}[ \t]*$", re.MULTILINE), ""),
    (re.compile(r"^[ \t]*[-*+][ \t]+(?:\[[ xX]\][ \t]+)?", re.MULTILINE), ""),
    (re.compile(r"^[ \t]*\d+\.[ \t]+", re.MULTILINE), ""),

    # 8. Inline emphasis styles: strip markdown formatting from longest to shortest delimiter.
    # 行内强调样式：由长到短剥离，保留文本内容。
    (re.compile(r"\*{3}(?!\s)([^\*\r\n]+?)(?<!\s)\*{3}"), r"\1"),
    (re.compile(r"\*{2}(?!\s)([^\*\r\n]+?)(?<!\s)\*{2}"), r"\1"),
    (re.compile(r"\*(?!\s)([^\*\r\n]+?)(?<!\s)\*"), r"\1"),
    (re.compile(r"\*{2}(?!\s)([^\*\r\n]+?)(?<!\s)\*{2}"), r"\1"),
    (re.compile(r"(?<![a-zA-Z0-9_])_{3}(?!\s)([^_\r\n]+?)(?<!\s)_{3}(?![a-zA-Z0-9_])"), r"\1"),
    (re.compile(r"(?<![a-zA-Z0-9_])_{2}(?!\s)([^_\r\n]+?)(?<!\s)_{2}(?![a-zA-Z0-9_])"), r"\1"),
    (re.compile(r"(?<![a-zA-Z0-9_])_(?!\s)([^_\r\n]+?)(?<!\s)_(?![a-zA-Z0-9_])"), r"\1"),
    (re.compile(r"(?<![a-zA-Z0-9_])_{2}(?!\s)([^_\r\n]+?)(?<!\s)_{2}(?![a-zA-Z0-9_])"), r"\1"),
    (re.compile(r"~~(?!\s)([^~\r\n]+?)(?<!\s)~~"), r"\1"),

    # 9. Strip modern SMP Emoji characters.
    # 移除 SMP 区现代 Emoji 表情。
    (
        re.compile(
            r"[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF"
            r"\U0001F900-\U0001FAFF\U0001F1E6-\U0001F1FF\uFE0F]+"
        ),
        "",
    ),
]

_TRAILING_SPACE_RE = re.compile(r"[ \t]+\r?\n")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")

# LaTeX math delimiter patterns: block ($$...$$, \[...\]) and inline (\(...\), conservative $...$).
# LaTeX 数学公式定界符匹配规则：块级与保守行内形式。
_LATEX_BLOCK_DOLLAR_RE = re.compile(
    r"(?<!\\)\$\$((?:(?!\r?\n[ \t]*\r?\n)[\s\S])+?)(?<!\\)\$\$"
)
_LATEX_BRACKET_RE = re.compile(
    r"(?<!\\)(\\{1,2})\[((?:(?!\r?\n[ \t]*\r?\n)[\s\S])+?)(?<!\\)\1\]"
)
_LATEX_PAREN_RE = re.compile(r"(?<!\\)(\\{1,2})\(([^\r\n]+?)(?<!\\)\1\)")
_LATEX_INLINE_DOLLAR_RE = re.compile(
    r"(?<!\\)(?<!\$)\$(?!\$)(?!\s)([^\$\r\n]+?)(?<!\s)(?<!\\)\$(?!\$)(?![0-9])"
)
_LATEX_HINT_RE = re.compile(r"\\[a-zA-Z%#,;:!]|[\^_]\{?[a-zA-Z0-9\\]")
_LATEX_SENTENCE_PUNCT_RE = re.compile(r"[。！？；]")

# Inner symbol normalization rules applied only within matched LaTeX expressions.
# 仅在已匹配 LaTeX 公式内部执行的符号还原规则。
_LATEX_INNER_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\^\s*(?:\{\s*\\{1,2}circ\s*\}|\\{1,2}circ(?![a-zA-Z]))"), "°"),
    (re.compile(r"\\{1,2}(?:circ|degree)(?![a-zA-Z])"), "°"),
    (
        re.compile(r"\\{1,2}(?:text|mathrm|mathbf|mathit|operatorname|rm|bf)\s*\{([^{}]*)\}"),
        r"\1",
    ),
    (re.compile(r"\\{1,2}frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}"), r"\1/\2"),
    (re.compile(r"\\{1,2}%"), "%"),
    (re.compile(r"\\{1,2}times(?![a-zA-Z])"), "×"),
    (re.compile(r"\\{1,2}div(?![a-zA-Z])"), "÷"),
    (re.compile(r"\\{1,2}pm(?![a-zA-Z])"), "±"),
    (re.compile(r"\\{1,2}approx(?![a-zA-Z])"), "≈"),
    (re.compile(r"\\{1,2}sim(?![a-zA-Z])"), "~"),
    (re.compile(r"\\{1,2}leq?(?![a-zA-Z])"), "≤"),
    (re.compile(r"\\{1,2}geq?(?![a-zA-Z])"), "≥"),
    (re.compile(r"\\{1,2}neq?(?![a-zA-Z])"), "≠"),
    (re.compile(r"\\{1,2}cdot(?![a-zA-Z])"), "·"),
    (re.compile(r"\\{1,2}(?:left|right)(?![a-zA-Z])"), ""),
    (re.compile(r"\\{1,2}[,;:! ]"), " "),
    (re.compile(r"°\s+([CF])(?![a-zA-Z])"), r"°\1"),
]


def _clean_latex_expr(expr: str) -> str:
    """Normalize common LaTeX commands and symbols inside an expression to plain text.
    将单个 LaTeX 公式内部的常见命令与符号还原为可读纯文本。
    """
    result = expr
    for pattern, repl in _LATEX_INNER_RULES:
        result = pattern.sub(repl, result)
    return _MULTI_SPACE_RE.sub(" ", result).strip()


def _replace_inline_dollar(match: re.Match[str]) -> str:
    """Clean inline $...$ only when it exhibits explicit LaTeX syntax features.
    仅清洗具备明确 LaTeX 特征的行内 $...$ 表达式。
    """
    inner = match.group(1)
    if _LATEX_SENTENCE_PUNCT_RE.search(inner) or not _LATEX_HINT_RE.search(inner):
        return match.group(0)
    return _clean_latex_expr(inner)


def _strip_latex_math(text: str) -> str:
    """Strip LaTeX math delimiters and normalize inner expressions.
    剥离文本中的 LaTeX 数学公式定界符并清洗内部表达式。
    """
    cleaned = _LATEX_BLOCK_DOLLAR_RE.sub(lambda m: _clean_latex_expr(m.group(1)), text)
    cleaned = _LATEX_BRACKET_RE.sub(lambda m: _clean_latex_expr(m.group(2)), cleaned)
    cleaned = _LATEX_PAREN_RE.sub(lambda m: _clean_latex_expr(m.group(2)), cleaned)
    cleaned = _LATEX_INLINE_DOLLAR_RE.sub(_replace_inline_dollar, cleaned)
    return cleaned


def clean_plain_text(text: str) -> str:
    """Clean markdown and format control characters to plain text for TTS / NLP.
    清洗文本中的 Markdown 与格式控制符，转为纯文本。
    """
    if not text:
        return ""

    # Strip LaTeX math expressions before general Markdown rules.
    # 在常规 Markdown 规则前清洗 LaTeX 数学公式。
    cleaned = _strip_latex_math(text)
    for pattern, repl in _CLEAN_RULES:
        cleaned = pattern.sub(repl, cleaned)

    # 10. Decode HTML entities to prevent TTS from spelling out escape characters.
    # 还原 HTML 实体，防止 TTS 朗读转义符。
    cleaned = html.unescape(cleaned)

    # 11. Compress redundant line breaks and trailing spaces.
    # 压缩多余连续换行与行尾多余空格。
    cleaned = _TRAILING_SPACE_RE.sub("\n", cleaned)
    cleaned = _MULTI_NEWLINE_RE.sub("\n\n", cleaned)

    return cleaned.strip()
