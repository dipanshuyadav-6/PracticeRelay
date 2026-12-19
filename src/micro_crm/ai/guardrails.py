"""Deterministic checks applied to model output before the owner sees it."""

import re

MONTHS = {
    m: i + 1
    for i, m in enumerate(
        ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
    )
}
_MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
DATE_MD = re.compile(rf"\b{_MONTH}\s+(\d{{1,2}})(?:st|nd|rd|th)?\b", re.I)
DATE_DM = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH}", re.I)
MONEY = re.compile(r"(\$\s?\d|\b\d[\d,.]*\s?(dollars|usd)\b)", re.I)
PERCENT = re.compile(r"\b\d+(\.\d+)?\s?%")
PROMISE = re.compile(
    r"\b(guarantee\w*|promise\w*|definitely|we will have you|"
    r"will (be )?(live|ready|completed|done|set up|finished) by)\b",
    re.I,
)
CAPABILITY = re.compile(
    r"\b(we|it|our (system|product|platform))\s+(fully\s+)?"
    r"(integrate|integrates|supports?)\b",
    re.I,
)


def _dates(text: str) -> set[tuple[int, int]]:
    found = {(MONTHS[m.group(1)[:3].lower()], int(m.group(2))) for m in DATE_MD.finditer(text)}
    found |= {(MONTHS[m.group(2)[:3].lower()], int(m.group(1))) for m in DATE_DM.finditer(text)}
    return found


def fabrication_problems(text: str, history: str) -> list[str]:
    """Things in a draft that the history does not support (BR3.4)."""
    problems = []
    for m in MONEY.finditer(text):
        if m.group(0).strip() not in history:
            problems.append(f"price not in history: {m.group(0).strip()}")
    for m in PERCENT.finditer(text):
        if m.group(0) not in history:
            problems.append(f"figure not in history: {m.group(0)}")
    for month, day in sorted(_dates(text) - _dates(history)):
        problems.append(f"date not in history: {day}/{month}")
    if PROMISE.search(text):
        problems.append("makes a promise or commitment")
    if CAPABILITY.search(text):
        problems.append("claims a capability or integration")
    return problems


def valid_ids(ids: list[str], allowed: set[str]) -> list[str]:
    """Keep only citations that exist on this account, preserving order, no duplicates."""
    out: list[str] = []
    for i in ids:
        if i in allowed and i not in out:
            out.append(i)
    return out
