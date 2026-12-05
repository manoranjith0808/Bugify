"""Normalize reports and detect component and required reproduction fields."""

import re

from app.db import components


def clean_report(text: str) -> str:
    """Strip control characters, HTML, and repeated whitespace."""

    text = re.sub(r"<[^>]*>", " ", text)
    text = "".join(character for character in text if character.isprintable() or character.isspace())
    return " ".join(text.strip().split())[:4000]


def preprocess(text: str) -> dict:
    """Return a normalized report, component guess, keywords, and missing fields."""

    clean_text = clean_report(text)
    lower = clean_text.lower()
    component_guess = "Dashboard/UI"
    matched_keywords: list[str] = []

    best_count = 0
    for component in components().find({}):
        matches = [keyword for keyword in component.get("keywords", []) if keyword.lower() in lower]
        if len(matches) > best_count:
            best_count = len(matches)
            component_guess = component["name"]
            matched_keywords = matches

    fields_present: dict[str, bool] = {
        "steps": any(marker in lower for marker in ("step", "first", "then", "click", "navigate")),
        "expected": any(marker in lower for marker in ("expected", "should", "instead of")),
        "actual": any(marker in lower for marker in ("fails", "failed", "error", "broken", "does not", "won't")),
        "environment": any(marker in lower for marker in ("browser", "chrome", "firefox", "safari", "windows", "mac", "android", "ios", "device")),
        "error_logs": any(marker in lower for marker in ("error", "exception", "stack", "status code", "500", "404")),
    }
    missing_fields = [name for name, present in fields_present.items() if not present]
    return {
        "clean_text": clean_text,
        "component_guess": component_guess,
        "keywords": matched_keywords,
        "fields_present": fields_present,
        "missing_fields": missing_fields,
    }
