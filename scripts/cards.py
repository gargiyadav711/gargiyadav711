"""Render each animated contribution-square GitHub profile SVG card."""

from typing import Dict, List, Tuple

from github_api import ProfileData, RepoInfo
from pixel_font import text_to_grid
from svg_core import (
    MONO_FONT,
    SANS_FONT,
    Palette,
    card_frame,
    delay_class,
    esc,
    svg_wrap,
    truncate,
)

TECH_BADGES: Dict[str, Tuple[str, int]] = {
    "javascript": ("JS", 4),
    "typescript": ("TS", 4),
    "react": ("RE", 3),
    "next.js": ("NX", 3),
    "node.js": ("ND", 3),
    "python": ("PY", 4),
    "tailwind css": ("TW", 2),
    "tailwindcss": ("TW", 2),
    "git": ("GT", 3),
    "docker": ("DK", 2),
    "vite": ("VT", 4),
    "html": ("H5", 3),
    "css": ("C3", 2),
    "figma": ("FG", 4),
    "redux": ("RX", 3),
    "sass": ("SC", 3),
    "scss": ("SC", 3),
    "bootstrap": ("BS", 3),
    "vue": ("VU", 3),
    "angular": ("NG", 4),
    "svelte": ("SV", 4),
    "webpack": ("WP", 2),
    "firebase": ("FB", 3),
    "express": ("EX", 2),
    "c": ("C", 2),
    "java": ("JV", 3),
    "c++": ("C+", 4),
    "go": ("GO", 3),
    "rust": ("RS", 4),
    "sql": ("SQ", 2),
    "mongodb": ("MG", 2),
    "postgresql": ("PG", 3),
    "linux": ("LX", 2),
}


def _wrap_lines(text: str, max_chars: int, max_lines: int = 2) -> List[str]:
    words = text.split()
    if not words:
        return []
    lines: List[str] = []
    cur = words[0]
    for w in words[1:]:
        if len(cur) + 1 + len(w) <= max_chars:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
            if len(lines) == max_lines:
                break
    if len(lines) < max_lines:
        lines.append(cur)
    elif len(lines) == max_lines and cur and not lines[-1].endswith(cur):
        lines[-1] = truncate(lines[-1] + " " + cur, max_chars)
    return [truncate(line, max_chars) for line in lines[:max_lines]]


def render_hero(data: ProfileData, palette: Palette) -> str:
    """Render the hero card with contribution-square avatar and pixel block name."""
    w, h = 880, 260
    parts: List[str] = [card_frame(0, 0, w, h, palette)]

    # Left avatar frame (28x28 grid inside 216x216 box)
    frame_x, frame_y, frame_size = 24, 22, 216
    parts.append(
        f'  <rect x="{frame_x}" y="{frame_y}" width="{frame_size}" height="{frame_size}" '
        f'rx="10" fill="{palette.inner_bg}" stroke="{palette.inner_border}" stroke-width="1"/>'
    )
    grid = data.avatar_grid
    rows = len(grid)
    cols = len(grid[0]) if rows else 28
    pitch = 7.2
    sq = 5.6
    grid_w = cols * pitch - (pitch - sq)
    start_x = frame_x + (frame_size - grid_w) / 2
    start_y = frame_y + (frame_size - grid_w) / 2

    for r in range(rows):
        for c in range(cols):
            px = start_x + c * pitch
            py = start_y + r * pitch
            lvl = grid[r][c]
            parts.append(
                f'  <rect x="{px:.1f}" y="{py:.1f}" width="{sq:.1f}" height="{sq:.1f}" '
                f'rx="1.3" fill="{palette.levels[0]}"/>'
            )
            if lvl > 0:
                d_cls = delay_class((r + c) / max(1, rows + cols - 2))
                parts.append(
                    f'  <rect class="sq {d_cls}" x="{px:.1f}" y="{py:.1f}" width="{sq:.1f}" '
                    f'height="{sq:.1f}" rx="1.3" fill="{palette.levels[lvl]}"/>'
                )

    # Right side: Pixel block display name
    name_grid = text_to_grid(data.display_name)
    n_rows = len(name_grid)
    n_cols = len(name_grid[0])
    right_x = 274
    max_name_w = 576
    n_pitch = min(14.0, max_name_w / max(1, n_cols))
    n_sq = max(4.0, n_pitch * 0.78)
    n_rx = max(1.0, n_sq * 0.2)
    name_y = 38.0

    for r in range(n_rows):
        for c in range(n_cols):
            if name_grid[r][c]:
                px = right_x + c * n_pitch
                py = name_y + r * n_pitch
                lvl = 4 if (r + c) % 3 != 0 else 3
                d_cls = delay_class(c / max(1, n_cols - 1))
                parts.append(
                    f'  <rect x="{px:.1f}" y="{py:.1f}" width="{n_sq:.1f}" height="{n_sq:.1f}" '
                    f'rx="{n_rx:.1f}" fill="{palette.levels[0]}"/>'
                )
                parts.append(
                    f'  <rect class="sq {d_cls}" x="{px:.1f}" y="{py:.1f}" width="{n_sq:.1f}" '
                    f'height="{n_sq:.1f}" rx="{n_rx:.1f}" fill="{palette.levels[lvl]}"/>'
                )

    # Tagline & handle
    tag_y = name_y + n_rows * n_pitch + 24
    parts.append(
        f'  <text x="{right_x}" y="{tag_y:.1f}" font-family="{MONO_FONT}" font-size="13" '
        f'font-weight="600" fill="{palette.accent}">@{esc(data.username)}</text>'
    )

    lines = _wrap_lines(data.tagline, max_chars=60, max_lines=2)
    for idx, line in enumerate(lines):
        ly = tag_y + 24 + idx * 20
        parts.append(
            f'  <text x="{right_x}" y="{ly:.1f}" font-family="{SANS_FONT}" font-size="14" '
            f'fill="{palette.text_primary}">{esc(line)}</text>'
        )

    # Footer meta row inside hero
    meta_y = 224
    parts.append(
        f'  <circle cx="{right_x + 5}" cy="{meta_y - 4}" r="3.5" fill="{palette.accent}"/>'
    )
    parts.append(
        f'  <text x="{right_x + 15}" y="{meta_y}" font-family="{MONO_FONT}" font-size="12" '
        f'fill="{palette.text_secondary}">{esc(truncate(data.location, 36))}</text>'
    )

    summary = f"{data.followers} followers · {data.following} following · {data.total_repos} repos"
    parts.append(
        f'  <text x="854" y="{meta_y}" text-anchor="end" font-family="{MONO_FONT}" font-size="11" '
        f'fill="{palette.text_muted}">{esc(summary)}</text>'
    )

    return svg_wrap(w, h, "\n".join(parts))


def render_about(data: ProfileData, palette: Palette) -> str:
    """Render the git log --graph bio timeline card."""
    w, h = 880, 224
    parts: List[str] = [card_frame(0, 0, w, h, palette, title="about", command="git log --graph")]

    entries = data.about_entries[:5]
    if not entries:
        entries = [("init001", f"init: @{data.username}")]

    line_x = 36
    top_y = 66
    step_y = 32
    end_y = top_y + (len(entries) - 1) * step_y

    parts.append(
        f'  <line x1="{line_x}" y1="{top_y}" x2="{line_x}" y2="{end_y}" '
        f'stroke="{palette.accent_soft}" stroke-width="2" stroke-opacity="0.55"/>'
    )

    for idx, (commit_hash, msg) in enumerate(entries):
        cy = top_y + idx * step_y
        d_cls = delay_class(idx / max(1, len(entries) - 1))
        # Ghost node + animated crimson node
        parts.append(
            f'  <rect x="{line_x - 5}" y="{cy - 5}" width="10" height="10" rx="2" '
            f'fill="{palette.levels[0]}" stroke="{palette.card_bg}" stroke-width="1.5"/>'
        )
        parts.append(
            f'  <rect class="sq {d_cls}" x="{line_x - 5}" y="{cy - 5}" width="10" height="10" rx="2" '
            f'fill="{palette.levels[4 if idx == 0 else 3]}"/>'
        )
        parts.append(
            f'  <text x="56" y="{cy + 4}" font-family="{MONO_FONT}" font-size="12" '
            f'fill="{palette.accent}">{esc(commit_hash)}</text>'
        )

        msg_x = 122
        if idx == 0:
            parts.append(
                f'  <rect x="122" y="{cy - 10}" width="92" height="18" rx="4" '
                f'fill="{palette.badge_bg}" stroke="{palette.accent_soft}" stroke-width="0.8"/>'
            )
            parts.append(
                f'  <text x="168" y="{cy + 3}" text-anchor="middle" font-family="{MONO_FONT}" '
                f'font-size="10.5" font-weight="600" fill="{palette.badge_text}">HEAD -&gt; main</text>'
            )
            msg_x = 224
            max_chars = 74
        else:
            max_chars = 88

        parts.append(
            f'  <text x="{msg_x}" y="{cy + 4}" font-family="{MONO_FONT}" font-size="12" '
            f'fill="{palette.text_primary}">{esc(truncate(msg, max_chars))}</text>'
        )

    return svg_wrap(w, h, "\n".join(parts))


def render_stack(data: ProfileData, palette: Palette) -> str:
    """Render the tech stack card with square tiles."""
    w, h = 880, 148
    items = data.stack[:10]
    parts: List[str] = [
        card_frame(0, 0, w, h, palette, title="stack", command=f"ls ./stack | wc -l  {len(items)}")
    ]

    if not items:
        return svg_wrap(w, h, "\n".join(parts))

    tile_w, tile_h = 74, 74
    gap = 10
    total_w = len(items) * tile_w + (len(items) - 1) * gap
    start_x = (w - total_w) / 2
    tile_y = 54

    for idx, name in enumerate(items):
        tx = start_x + idx * (tile_w + gap)
        key = name.strip().lower()
        code, lvl = TECH_BADGES.get(key, (name[:2].upper(), 3))
        d_cls = delay_class(idx / max(1, len(items) - 1))

        parts.append(
            f'  <rect x="{tx:.1f}" y="{tile_y}" width="{tile_w}" height="{tile_h}" rx="8" '
            f'fill="{palette.inner_bg}" stroke="{palette.inner_border}" stroke-width="1"/>'
        )
        # Mini contribution-square emblem
        bx, by = tx + 22, tile_y + 13
        parts.append(
            f'  <rect x="{bx:.1f}" y="{by:.1f}" width="30" height="30" rx="6" fill="{palette.levels[0]}"/>'
        )
        parts.append(
            f'  <rect class="sq {d_cls}" x="{bx:.1f}" y="{by:.1f}" width="30" height="30" rx="6" '
            f'fill="{palette.levels[lvl]}"/>'
        )
        parts.append(
            f'  <text x="{tx + tile_w / 2:.1f}" y="{by + 19.5:.1f}" text-anchor="middle" '
            f'font-family="{MONO_FONT}" font-size="12" font-weight="700" '
            f'fill="{palette.text_primary}">{esc(code)}</text>'
        )
        parts.append(
            f'  <text x="{tx + tile_w / 2:.1f}" y="{tile_y + 62}" text-anchor="middle" '
            f'font-family="{MONO_FONT}" font-size="10" fill="{palette.text_secondary}">'
            f'{esc(truncate(name, 10))}</text>'
        )

    return svg_wrap(w, h, "\n".join(parts))


def render_stats_langs(data: ProfileData, palette: Palette) -> str:
    """Render side-by-side stats bar-squares and languages waffle-squares cards."""
    w, h = 880, 252
    card_w = 432
    parts: List[str] = [
        card_frame(0, 0, card_w, h, palette, title="stats", command="gh api graphql"),
        card_frame(448, 0, card_w, h, palette, title="languages", command=f"top {len(data.languages)}"),
    ]

    # Left card: vertical square-stack bars
    metrics = [
        ("COMMITS", data.commits),
        ("PRS", data.prs),
        ("ISSUES", data.issues),
        ("STARS", data.stars),
        ("REPOS", data.total_repos),
    ]
    max_val = max((v for _, v in metrics), default=1) or 1
    rows = 10
    cols_per_bar = 3
    sq = 9
    gap = 2
    step = sq + gap
    bar_w = cols_per_bar * step - gap
    col_spacing = 74
    bars_start_x = 34
    base_y = 204

    for m_idx, (label, val) in enumerate(metrics):
        bx = bars_start_x + m_idx * col_spacing
        filled_rows = 0 if val <= 0 else max(1, round((val / max_val) * rows))
        # Value label above bar
        top_label_y = base_y - rows * step - 10
        parts.append(
            f'  <text x="{bx + bar_w / 2:.1f}" y="{top_label_y}" text-anchor="middle" '
            f'font-family="{MONO_FONT}" font-size="12" font-weight="700" '
            f'fill="{palette.text_primary}">{val:,}</text>'
        )

        for r in range(rows):
            # r=0 is bottom row, r=rows-1 is top row
            sy = base_y - (r + 1) * step
            for c in range(cols_per_bar):
                sx = bx + c * step
                parts.append(
                    f'  <rect x="{sx}" y="{sy}" width="{sq}" height="{sq}" rx="2" '
                    f'fill="{palette.levels[0]}"/>'
                )
                if r < filled_rows:
                    ratio = r / max(1, rows - 1)
                    lvl = 2 if ratio < 0.35 else (3 if ratio < 0.72 else 4)
                    d_cls = delay_class((m_idx * 0.12) + (r / rows) * 0.5)
                    parts.append(
                        f'  <rect class="sq {d_cls}" x="{sx}" y="{sy}" width="{sq}" height="{sq}" '
                        f'rx="2" fill="{palette.levels[lvl]}"/>'
                    )

        parts.append(
            f'  <text x="{bx + bar_w / 2:.1f}" y="{base_y + 20}" text-anchor="middle" '
            f'font-family="{MONO_FONT}" font-size="10" fill="{palette.text_muted}">{esc(label)}</text>'
        )

    # Right card: contribution-square waffle grid + legend
    langs = data.languages[:6]
    w_cols, w_rows = 24, 6
    total_cells = w_cols * w_rows
    w_sq, w_gap = 13, 3
    w_step = w_sq + w_gap
    grid_start_x = 448 + (card_w - (w_cols * w_step - w_gap)) / 2
    grid_start_y = 56

    lang_colors = [
        palette.levels[4],
        palette.levels[3],
        palette.levels[2],
        palette.levels[1],
        palette.text_secondary,
        palette.text_muted,
    ]

    # Allocate total_cells across languages
    cell_colors: List[str] = []
    total_pct = sum(pct for _, pct in langs) or 100.0
    for idx, (_, pct) in enumerate(langs):
        count = max(1, round((pct / total_pct) * total_cells))
        cell_colors.extend([lang_colors[idx % len(lang_colors)]] * count)
    cell_colors = cell_colors[:total_cells]
    while len(cell_colors) < total_cells:
        cell_colors.append(palette.levels[0])

    for i in range(total_cells):
        col = i // w_rows
        row = i % w_rows
        sx = grid_start_x + col * w_step
        sy = grid_start_y + row * w_step
        parts.append(
            f'  <rect x="{sx:.1f}" y="{sy:.1f}" width="{w_sq}" height="{w_sq}" rx="2.5" '
            f'fill="{palette.levels[0]}"/>'
        )
        color = cell_colors[i]
        if color != palette.levels[0]:
            d_cls = delay_class(col / max(1, w_cols - 1))
            parts.append(
                f'  <rect class="sq {d_cls}" x="{sx:.1f}" y="{sy:.1f}" width="{w_sq}" height="{w_sq}" '
                f'rx="2.5" fill="{color}"/>'
            )

    # 2-column legend
    legend_y = 172
    for idx, (lang_name, pct) in enumerate(langs):
        col_idx = idx % 2
        row_idx = idx // 2
        lx = 472 + col_idx * 196
        ly = legend_y + row_idx * 22
        swatch = lang_colors[idx % len(lang_colors)]
        parts.append(
            f'  <rect x="{lx}" y="{ly - 9}" width="10" height="10" rx="2" fill="{swatch}"/>'
        )
        parts.append(
            f'  <text x="{lx + 16}" y="{ly}" font-family="{MONO_FONT}" font-size="11.5" '
            f'fill="{palette.text_primary}">{esc(truncate(lang_name, 14))}</text>'
        )
        parts.append(
            f'  <text x="{lx + 178}" y="{ly}" text-anchor="end" font-family="{MONO_FONT}" '
            f'font-size="11" fill="{palette.text_muted}">{pct:.1f}%</text>'
        )

    return svg_wrap(w, h, "\n".join(parts))


def render_streak(data: ProfileData, palette: Palette) -> str:
    """Render the 52-week contribution heatmap and streak summary."""
    w, h = 880, 200
    parts: List[str] = [
        card_frame(
            0,
            0,
            w,
            h,
            palette,
            title="streak",
            command=f"{data.total_contributions:,} contributions in the last year",
        )
    ]

    weeks = data.calendar_weeks[-52:]
    # Pad on the left if fewer than 52 weeks
    while len(weeks) < 52:
        weeks.insert(0, [(0, 0)] * 7)

    sq, gap = 9, 3
    step = sq + gap
    start_x = 24
    start_y = 64

    for c_idx, week in enumerate(weeks):
        d_cls = delay_class(c_idx / 51.0)
        for r_idx in range(7):
            lvl = week[r_idx][1] if r_idx < len(week) else 0
            sx = start_x + c_idx * step
            sy = start_y + r_idx * step
            parts.append(
                f'  <rect x="{sx}" y="{sy}" width="{sq}" height="{sq}" rx="2" '
                f'fill="{palette.levels[0]}"/>'
            )
            if lvl > 0:
                parts.append(
                    f'  <rect class="sq {d_cls}" x="{sx}" y="{sy}" width="{sq}" height="{sq}" '
                    f'rx="2" fill="{palette.levels[lvl]}"/>'
                )

    # Vertical divider & streak summary
    div_x = 666
    parts.append(
        f'  <line x1="{div_x}" y1="54" x2="{div_x}" y2="180" '
        f'stroke="{palette.card_border}" stroke-width="1"/>'
    )

    stats_x = 686
    summary_items = [
        ("CURRENT STREAK", f"{data.current_streak} days", palette.accent),
        ("LONGEST STREAK", f"{data.longest_streak} days", palette.text_primary),
        ("TOTAL YEAR", f"{data.total_contributions:,}", palette.text_primary),
    ]
    for idx, (label, val, color) in enumerate(summary_items):
        sy = 72 + idx * 42
        parts.append(
            f'  <text x="{stats_x}" y="{sy}" font-family="{MONO_FONT}" font-size="10" '
            f'fill="{palette.text_muted}">{label}</text>'
        )
        parts.append(
            f'  <text x="{stats_x}" y="{sy + 19}" font-family="{MONO_FONT}" font-size="16" '
            f'font-weight="700" fill="{color}">{esc(val)}</text>'
        )

    return svg_wrap(w, h, "\n".join(parts))


def render_projects(data: ProfileData, palette: Palette) -> str:
    """Render the 2x2 featured projects card."""
    w, h = 880, 248
    parts: List[str] = [
        card_frame(0, 0, w, h, palette, title="projects", command="gh repo list --limit 4")
    ]

    projects: List[RepoInfo] = list(data.projects[:4])
    if not projects:
        parts.append(
            f'  <text x="440" y="138" text-anchor="middle" font-family="{MONO_FONT}" font-size="13" '
            f'fill="{palette.text_muted}">No public repositories found yet — push your first project!</text>'
        )
        return svg_wrap(w, h, "\n".join(parts))

    box_w, box_h = 408, 80
    gap_x, gap_y = 16, 12
    start_x, start_y = 24, 54

    for idx, repo in enumerate(projects):
        col = idx % 2
        row = idx // 2
        rx = start_x + col * (box_w + gap_x)
        ry = start_y + row * (box_h + gap_y)
        d_cls = delay_class(idx / 3.0)

        parts.append(
            f'  <rect x="{rx}" y="{ry}" width="{box_w}" height="{box_h}" rx="8" '
            f'fill="{palette.inner_bg}" stroke="{palette.inner_border}" stroke-width="1"/>'
        )
        parts.append(
            f'  <rect class="sq {d_cls}" x="{rx + 14}" y="{ry + 15}" width="10" height="10" rx="2" '
            f'fill="{palette.accent}"/>'
        )
        parts.append(
            f'  <text x="{rx + 32}" y="{ry + 24}" font-family="{MONO_FONT}" font-size="13" '
            f'font-weight="700" fill="{palette.text_primary}">{esc(truncate(repo.name, 34))}</text>'
        )
        parts.append(
            f'  <text x="{rx + 14}" y="{ry + 45}" font-family="{SANS_FONT}" font-size="12" '
            f'fill="{palette.text_secondary}">{esc(truncate(repo.description, 54))}</text>'
        )
        parts.append(
            f'  <rect x="{rx + 14}" y="{ry + 59}" width="8" height="8" rx="2" fill="{palette.accent_soft}"/>'
        )
        parts.append(
            f'  <text x="{rx + 28}" y="{ry + 67}" font-family="{MONO_FONT}" font-size="11" '
            f'fill="{palette.text_muted}">{esc(repo.language)}</text>'
        )
        meta = f"★ {repo.stars}   forks {repo.forks}"
        parts.append(
            f'  <text x="{rx + box_w - 14}" y="{ry + 67}" text-anchor="end" font-family="{MONO_FONT}" '
            f'font-size="11" fill="{palette.text_muted}">{esc(meta)}</text>'
        )

    return svg_wrap(w, h, "\n".join(parts))


def render_contacts_footer(data: ProfileData, palette: Palette) -> str:
    """Render contacts card plus the git push origin main status bar."""
    w, h = 880, 194
    parts: List[str] = [
        card_frame(0, 0, w, 134, palette, title="contacts", command="cat ~/.links | xargs")
    ]

    links = data.links[:5]
    if links:
        tile_w = min(158, int((832 - (len(links) - 1) * 12) / len(links)))
        tile_h = 62
        gap = 12
        total_w = len(links) * tile_w + (len(links) - 1) * gap
        start_x = (w - total_w) / 2
        ty = 54
        for idx, (label, val) in enumerate(links):
            tx = start_x + idx * (tile_w + gap)
            d_cls = delay_class(idx / max(1, len(links) - 1))
            parts.append(
                f'  <rect x="{tx:.1f}" y="{ty}" width="{tile_w}" height="{tile_h}" rx="8" '
                f'fill="{palette.inner_bg}" stroke="{palette.inner_border}" stroke-width="1"/>'
            )
            parts.append(
                f'  <rect class="sq {d_cls}" x="{tx + 12:.1f}" y="{ty + 14}" width="8" height="8" rx="2" '
                f'fill="{palette.accent}"/>'
            )
            parts.append(
                f'  <text x="{tx + 26:.1f}" y="{ty + 22}" font-family="{MONO_FONT}" font-size="11.5" '
                f'font-weight="700" fill="{palette.text_primary}">{esc(label)}</text>'
            )
            parts.append(
                f'  <text x="{tx + 12:.1f}" y="{ty + 44}" font-family="{MONO_FONT}" font-size="10.5" '
                f'fill="{palette.text_muted}">{esc(truncate(val, max(12, tile_w // 8)))}</text>'
            )

    # Bottom git push status bar
    bar_y = 146
    parts.append(
        f'  <rect x="0" y="{bar_y}" width="{w}" height="48" rx="10" '
        f'fill="{palette.card_bg}" stroke="{palette.card_border}" stroke-width="1"/>'
    )
    parts.append(
        f'  <text x="20" y="{bar_y + 28}" font-family="{MONO_FONT}" font-size="12" '
        f'font-weight="700" fill="{palette.accent}">&gt;</text>'
    )
    parts.append(
        f'  <text x="34" y="{bar_y + 28}" font-family="{MONO_FONT}" font-size="12" '
        f'fill="{palette.text_primary}">git push origin main</text>'
    )

    # Animated square progress bar
    prog_x = 460
    for i in range(18):
        sx = prog_x + i * 11
        lvl = 1 + (i * 3) // 18
        if i == 17:
            lvl = 4
        d_cls = delay_class(i / 17.0)
        parts.append(
            f'  <rect x="{sx}" y="{bar_y + 20}" width="8" height="8" rx="2" fill="{palette.levels[0]}"/>'
        )
        parts.append(
            f'  <rect class="sq {d_cls}" x="{sx}" y="{bar_y + 20}" width="8" height="8" rx="2" '
            f'fill="{palette.levels[lvl]}"/>'
        )

    parts.append(
        f'  <text x="860" y="{bar_y + 28}" text-anchor="end" font-family="{MONO_FONT}" font-size="11" '
        f'fill="{palette.text_muted}">Writing objects: 100%, done.</text>'
    )

    return svg_wrap(w, h, "\n".join(parts))
