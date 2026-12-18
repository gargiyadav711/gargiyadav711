"""Shared SVG primitives, color themes, and CSS animation helpers."""

import html
from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class Palette:
    mode: str
    bg: str
    card_bg: str
    card_border: str
    inner_bg: str
    inner_border: str
    text_primary: str
    text_secondary: str
    text_muted: str
    accent: str
    accent_soft: str
    badge_bg: str
    badge_text: str
    levels: tuple[str, str, str, str, str]


ACCENT_PRESETS: Dict[str, Dict[str, Dict[str, object]]] = {
    "crimson": {
        "dark": {
            "accent": "#ff2a3c",
            "accent_soft": "#cf1b2c",
            "badge_bg": "#3b0a10",
            "badge_text": "#ff6b78",
            "levels": ("#16161c", "#4a0e14", "#8c1420", "#cf1b2c", "#ff2a3c"),
        },
        "light": {
            "accent": "#e11d48",
            "accent_soft": "#be123c",
            "badge_bg": "#ffe4e6",
            "badge_text": "#be123c",
            "levels": ("#f1f1f4", "#fecdd3", "#fb7185", "#e11d48", "#be123c"),
        },
    },
    "emerald": {
        "dark": {
            "accent": "#22c55e",
            "accent_soft": "#16a34a",
            "badge_bg": "#052e16",
            "badge_text": "#4ade80",
            "levels": ("#16161c", "#0e4429", "#006d32", "#26a641", "#39d353"),
        },
        "light": {
            "accent": "#16a34a",
            "accent_soft": "#15803d",
            "badge_bg": "#dcfce7",
            "badge_text": "#15803d",
            "levels": ("#f1f1f4", "#bbf7d0", "#4ade80", "#22c55e", "#15803d"),
        },
    },
    "cyan": {
        "dark": {
            "accent": "#22d3ee",
            "accent_soft": "#06b6d4",
            "badge_bg": "#083344",
            "badge_text": "#67e8f9",
            "levels": ("#16161c", "#0e3a4a", "#0e7490", "#06b6d4", "#22d3ee"),
        },
        "light": {
            "accent": "#0891b2",
            "accent_soft": "#0e7490",
            "badge_bg": "#cffafe",
            "badge_text": "#0e7490",
            "levels": ("#f1f1f4", "#a5f3fc", "#22d3ee", "#06b6d4", "#0e7490"),
        },
    },
}


def get_palette(theme_name: str, mode: str) -> Palette:
    """Return a dark or light Palette for the configured accent theme."""
    accent_cfg = ACCENT_PRESETS.get(theme_name, ACCENT_PRESETS["crimson"])[mode]
    if mode == "dark":
        return Palette(
            mode="dark",
            bg="#08080a",
            card_bg="#0c0c10",
            card_border="#1e1e26",
            inner_bg="#111117",
            inner_border="#22222c",
            text_primary="#f4f4f5",
            text_secondary="#a1a1aa",
            text_muted="#62626e",
            accent=str(accent_cfg["accent"]),
            accent_soft=str(accent_cfg["accent_soft"]),
            badge_bg=str(accent_cfg["badge_bg"]),
            badge_text=str(accent_cfg["badge_text"]),
            levels=tuple(accent_cfg["levels"]),  # type: ignore[arg-type]
        )
    return Palette(
        mode="light",
        bg="#f8f8fa",
        card_bg="#ffffff",
        card_border="#e4e4e7",
        inner_bg="#fafafa",
        inner_border="#e4e4e7",
        text_primary="#18181b",
        text_secondary="#52525b",
        text_muted="#8e8e98",
        accent=str(accent_cfg["accent"]),
        accent_soft=str(accent_cfg["accent_soft"]),
        badge_bg=str(accent_cfg["badge_bg"]),
        badge_text=str(accent_cfg["badge_text"]),
        levels=tuple(accent_cfg["levels"]),  # type: ignore[arg-type]
    )


MONO_FONT = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"
SANS_FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"

# 30 delay buckets (0.00s..2.32s) within a 12s build -> hold -> clear cycle.
DELAY_BUCKETS = 30
DELAY_STEP = 0.08


def build_animation_css() -> str:
    """Return compact CSS keyframes for build-hold-clear square animations."""
    rules: List[str] = [
        ".sq { opacity: 0; animation: sqCycle 12s ease-in-out infinite; }",
        "@keyframes sqCycle {",
        "  0% { opacity: 0; }",
        "  5% { opacity: 1; }",
        "  74% { opacity: 1; }",
        "  80% { opacity: 0; }",
        "  100% { opacity: 0; }",
        "}",
    ]
    for idx in range(DELAY_BUCKETS):
        delay = idx * DELAY_STEP
        rules.append(f".d{idx} {{ animation-delay: {delay:.2f}s; }}")
    return "\n    ".join(rules)


def delay_class(progress: float) -> str:
    """Map a normalized 0..1 wave progress to one of the discrete delay classes."""
    clamped = max(0.0, min(1.0, progress))
    bucket = min(DELAY_BUCKETS - 1, int(clamped * DELAY_BUCKETS))
    return f"d{bucket}"


def esc(text: object) -> str:
    """Escape text for safe insertion into SVG elements and attributes."""
    return html.escape(str(text), quote=True)


def truncate(text: str, max_len: int) -> str:
    """Truncate text with an ellipsis if it exceeds max_len."""
    clean = " ".join(text.split())
    if len(clean) <= max_len:
        return clean
    return clean[: max(0, max_len - 1)].rstrip() + "…"


def svg_wrap(width: int, height: int, body: str, extra_css: str = "") -> str:
    """Wrap SVG elements in a valid root <svg> element with embedded CSS."""
    css = build_animation_css()
    if extra_css:
        css = f"{css}\n    {extra_css}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img">\n'
        f"  <style>\n    {css}\n  </style>\n"
        f"{body}\n"
        f"</svg>\n"
    )


def card_frame(
    x: int,
    y: int,
    width: int,
    height: int,
    palette: Palette,
    title: str = "",
    command: str = "",
    rx: int = 12,
) -> str:
    """Render a terminal-style bordered card with optional top header bar."""
    parts = [
        f'  <rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{rx}" '
        f'fill="{palette.card_bg}" stroke="{palette.card_border}" stroke-width="1"/>'
    ]
    if title:
        parts.append(
            f'  <rect x="{x + 16}" y="{y + 18}" width="8" height="8" rx="2" fill="{palette.accent}"/>'
        )
        parts.append(
            f'  <text x="{x + 32}" y="{y + 26}" font-family="{MONO_FONT}" font-size="12" '
            f'font-weight="600" fill="{palette.text_secondary}">{esc(title)}</text>'
        )
    if command:
        parts.append(
            f'  <text x="{x + width - 18}" y="{y + 26}" text-anchor="end" font-family="{MONO_FONT}" '
            f'font-size="11" fill="{palette.text_muted}">{esc(command)}</text>'
        )
    if title or command:
        parts.append(
            f'  <line x1="{x + 16}" y1="{y + 38}" x2="{x + width - 16}" y2="{y + 38}" '
            f'stroke="{palette.card_border}" stroke-width="1"/>'
        )
    return "\n".join(parts)
