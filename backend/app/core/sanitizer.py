"""
Security input sanitizer for Phase 15.

Prevents Cross-Site Scripting (XSS), script injections,
dangerous HTML entities, and malicious event handlers from user-submitted text.
"""

import re
from typing import Any, Dict, List, Union


# Regex to match script blocks and their interior contents
_SCRIPT_BLOCK_RE = re.compile(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", re.IGNORECASE | re.DOTALL)

# Regex to match other dangerous HTML container tags and contents
_DANGEROUS_BLOCK_RE = re.compile(
    r"<\s*(iframe|object|embed|applet|style)[^>]*>.*?<\s*/\s*\1\s*>",
    re.IGNORECASE | re.DOTALL
)

# Regex for inline event handlers (e.g. onerror=, onload=, onclick=)
_EVENT_HANDLER_RE = re.compile(
    r"\bon\w+\s*=\s*(?:'[^']*'|\"[^\"]*\"|[^\s>]+)",
    re.IGNORECASE
)

# Regex for javascript: or vbscript: pseudoprotocols
_JS_PROTOCOL_RE = re.compile(r"(javascript|vbscript|data\s*:\s*text\/html)\s*:", re.IGNORECASE)

# Regex for any remaining HTML tag
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def sanitize_text(text: str, strip_all_tags: bool = True) -> str:
    """
    Sanitize a text string by removing dangerous scripts, event handlers,
    protocols, and optionally all HTML tags.
    """
    if not isinstance(text, str):
        return text

    # 1. Strip script tags with content
    cleaned = _SCRIPT_BLOCK_RE.sub("", text)

    # 2. Strip other dangerous blocks with content
    cleaned = _DANGEROUS_BLOCK_RE.sub("", cleaned)

    # 3. Strip event handlers
    cleaned = _EVENT_HANDLER_RE.sub("", cleaned)

    # 4. Strip javascript: URI pseudo-protocols
    cleaned = _JS_PROTOCOL_RE.sub("", cleaned)

    # 5. Optionally strip all HTML tags
    if strip_all_tags:
        cleaned = _HTML_TAG_RE.sub("", cleaned)

    return cleaned.strip()


def sanitize_data(data: Union[Dict, List, str, Any]) -> Any:
    """
    Recursively sanitize dictionaries, lists, or strings.
    """
    if isinstance(data, str):
        return sanitize_text(data)
    elif isinstance(data, dict):
        return {k: sanitize_data(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [sanitize_data(item) for item in data]
    return data
