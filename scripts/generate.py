"""Generate dark and light animated SVG cards for the GitHub profile README."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cards import (
    render_about,
    render_contacts_footer,
    render_hero,
    render_projects,
    render_stack,
    render_stats_langs,
    render_streak,
)
from github_api import fetch_profile_data
from svg_core import get_palette


def main() -> None:
    config_path = ROOT / "profile.config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    theme_name = str(config.get("theme", "crimson")).lower()

    data = fetch_profile_data(config)

    dist_dir = ROOT / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)

    renderers = {
        "hero": render_hero,
        "about": render_about,
        "stack": render_stack,
        "stats-langs": render_stats_langs,
        "streak": render_streak,
        "projects": render_projects,
        "contacts": render_contacts_footer,
    }

    for mode in ("dark", "light"):
        palette = get_palette(theme_name, mode)
        for name, fn in renderers.items():
            svg_content = fn(data, palette)
            out_path = dist_dir / f"{name}-{mode}.svg"
            out_path.write_text(svg_content, encoding="utf-8")

    print(f"Generated {len(renderers) * 2} SVGs in {dist_dir} for @{data.username}.")


if __name__ == "__main__":
    main()
