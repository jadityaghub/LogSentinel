"""Deterministic log message normalization for template extraction."""

import re
from typing import Final

# Order matters: more specific structured tokens (block IDs, IP:port, paths)
# are replaced before generic numeric tokens.
_TOKEN_PATTERNS: Final[tuple[tuple[re.Pattern[str], str], ...]] = (
    (re.compile(r"\bblk_-?\d+\b"), "<BLK>"),
    (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b"), "<IP>"),
    (re.compile(r"(?<!\w)/(?:[\w.\-$]+/)*[\w.\-$]+"), "<PATH>"),
    (re.compile(r"\b0x[0-9a-fA-F]+\b"), "<HEX>"),
    (re.compile(r"\b\d+\b"), "<NUM>"),
)
_WHITESPACE_RE: Final[re.Pattern[str]] = re.compile(r"\s+")


def normalize_message(message: str) -> str:
    """Replace variable runtime tokens (blocks, IPs, paths, numbers) with placeholders."""
    normalized = message
    for pattern, placeholder in _TOKEN_PATTERNS:
        normalized = pattern.sub(placeholder, normalized)
    return _WHITESPACE_RE.sub(" ", normalized).strip()

