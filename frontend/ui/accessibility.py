"""Accessibility building blocks (spec, "Accessibility (V1 core)").

These cover only what can be done and tested without screens. Using them does
not make the app accessible by itself: keyboard, screen-reader, focus and zoom
checks need the UI (completion criterion 8, docs/accessibility_check.md).
"""
from __future__ import annotations

import html
from dataclasses import dataclass
from datetime import date
from typing import List, Optional, Tuple

# WCAG 1.4.3 minimum contrast ratios (level AA).
MIN_CONTRAST_NORMAL = 4.5
MIN_CONTRAST_LARGE = 3.0

# Theme colours. .streamlit/config.toml must match (checked by a test).
WHITE = "#FFFFFF"
SURFACE = "#F5F9F6"
SURFACE_ALT = "#EAF5EE"
TEXT = "#182F26"
TEXT_MUTED = "#496358"
PRIMARY = "#137C3B"
WARNING = "#904D00"

# (foreground, background) pairs the UI may use for text of any size.
# A new pair must be added here so that the contrast test covers it.
TEXT_PAIRS: Tuple[Tuple[str, str], ...] = (
    (TEXT, WHITE),
    (TEXT, SURFACE),
    (TEXT, SURFACE_ALT),
    (TEXT_MUTED, WHITE),
    (TEXT_MUTED, SURFACE),
    (TEXT_MUTED, SURFACE_ALT),
    (WHITE, PRIMARY),
    (PRIMARY, WHITE),
    (PRIMARY, SURFACE),
    (WHITE, WARNING),
    (WARNING, WHITE),
)


def _luminance(colour: str) -> float:
    value = colour.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"expected #RRGGBB, got {colour!r}")
    channels = [int(value[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a: str, b: str) -> float:
    """WCAG contrast ratio between two #RRGGBB colours (1 to 21)."""
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def meets_aa(foreground: str, background: str, large_text: bool = False) -> bool:
    minimum = MIN_CONTRAST_LARGE if large_text else MIN_CONTRAST_NORMAL
    return contrast_ratio(foreground, background) >= minimum


def hebrew_html(text: str) -> str:
    """Hebrew text inside the English UI, marked as Hebrew (WCAG 3.1.2).

    The text is escaped, so it is safe to place in custom HTML.
    """
    return f'<span lang="he" dir="rtl">{html.escape(text)}</span>'


@dataclass(frozen=True)
class InaccessiblePart:
    what: str
    alternative: str  # how to get the information or service another way


@dataclass(frozen=True)
class AccessibilityStatement:
    """Content of the accessibility statement (reg. 35E; see the spec).

    The team supplies all the content. Nothing is filled in by default, so the
    app cannot publish claims that nobody checked.
    """

    adjustments: Tuple[str, ...] = ()
    how_to_use: str = ""
    inaccessible: Tuple[InaccessiblePart, ...] = ()
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""  # optional: the team publishes no personal details
    intro: str = ""
    last_checked: Optional[date] = None
    coordinator: str = ""  # only if one has to be appointed

    def missing_fields(self) -> List[str]:
        missing = []
        if not self.adjustments or not all(a.strip() for a in self.adjustments):
            missing.append("adjustments")
        for name in ("how_to_use", "contact_name", "contact_email"):
            if not getattr(self, name).strip():
                missing.append(name)
        if any(not p.what.strip() or not p.alternative.strip() for p in self.inaccessible):
            missing.append("inaccessible")
        if self.last_checked is None:
            missing.append("last_checked")
        return missing


HEADINGS = {
    False: ("What we did", "How to use the app", "What is not accessible yet", "Another way",
            "Report a problem or ask for an adjustment", "Contact", "Email", "Phone", "Accessibility coordinator",
            "Last checked"),
    True: ("מה עשינו", "איך משתמשים באפליקציה", "מה עדיין לא נגיש", "דרך אחרת",
           "דיווח על בעיה או בקשה להתאמה", "לפנייה", "דוא״ל", "טלפון", "רכז או רכזת נגישות", "הבדיקה האחרונה"),
}


def render_statement(s: AccessibilityStatement, hebrew: bool = False) -> str:
    """Markdown for the statement, below the page title. Refuses to render an incomplete one."""
    missing = s.missing_fields()
    if missing:
        raise ValueError(f"accessibility statement is missing: {', '.join(missing)}")
    did, use, gaps, other_way, report, contact, email, phone, coordinator, checked = HEADINGS[hebrew]
    lines = [s.intro, ""] if s.intro.strip() else []
    lines += [f"## {did}", ""] + [f"- {a}" for a in s.adjustments]
    lines += ["", f"## {use}", "", s.how_to_use]
    if s.inaccessible:
        lines += ["", f"## {gaps}", ""]
        lines += [f"- {p.what}. {other_way}: {p.alternative}" for p in s.inaccessible]
    lines += ["", f"## {report}", "", f"- {contact}: {s.contact_name}",
              f"- {email}: [{s.contact_email}](mailto:{s.contact_email})"]
    if s.contact_phone.strip():
        lines.append(f"- {phone}: {s.contact_phone}")
    if s.coordinator.strip():
        lines.append(f"- {coordinator}: {s.coordinator}")
    day = s.last_checked.strftime("%d/%m/%Y") if hebrew else s.last_checked.isoformat()
    lines += ["", f"{checked}: {day}"]
    return "\n".join(lines)
