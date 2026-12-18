"""Fetch GitHub user stats, contributions, repos, languages, and avatar grid."""

import hashlib
import io
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class RepoInfo:
    name: str
    description: str
    language: str
    stars: int
    forks: int
    url: str


@dataclass
class ProfileData:
    username: str
    display_name: str
    tagline: str
    location: str
    followers: int
    following: int
    total_repos: int
    commits: int
    prs: int
    issues: int
    stars: int
    total_contributions: int
    current_streak: int
    longest_streak: int
    calendar_weeks: List[List[Tuple[int, int]]]  # 52 weeks x 7 days: (count, level 0..4)
    languages: List[Tuple[str, float]]
    projects: List[RepoInfo]
    about_entries: List[Tuple[str, str]]  # (short_hash, message)
    stack: List[str]
    links: List[Tuple[str, str]]  # (label, value/url)
    avatar_grid: List[List[int]]  # 28x28 levels 0..4


GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    bio
    location
    websiteUrl
    twitterUsername
    email
    avatarUrl(size: 256)
    followers { totalCount }
    following { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            contributionLevel
            date
          }
        }
      }
    }
    pinnedItems(first: 4, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          description
          stargazerCount
          forkCount
          url
          primaryLanguage { name }
        }
      }
    }
    repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      orderBy: { field: STARGAZERS, direction: DESC }
    ) {
      totalCount
      nodes {
        name
        description
        stargazerCount
        forkCount
        url
        pushedAt
        isPrivate
        primaryLanguage { name }
        repositoryTopics(first: 8) {
          nodes {
            topic { name }
          }
        }
        languages(first: 8, orderBy: { field: SIZE, direction: DESC }) {
          edges {
            size
            node { name }
          }
        }
      }
    }
  }
}
"""

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


def _http_json(
    url: str,
    headers: Dict[str, str],
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_bytes(url: str, headers: Dict[str, str]) -> bytes:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def compute_streaks(weeks: List[List[Tuple[int, int]]]) -> Tuple[int, int]:
    """Return (current_streak, longest_streak) from ordered contribution weeks."""
    days = [count for week in weeks for (count, _) in week]
    if not days:
        return 0, 0

    longest = 0
    run = 0
    for count in days:
        if count > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    # For current streak, allow today (last entry) to still be 0 if yesterday had commits.
    idx = len(days) - 1
    if idx >= 0 and days[idx] == 0:
        idx -= 1
    current = 0
    while idx >= 0 and days[idx] > 0:
        current += 1
        idx -= 1

    return current, longest


def quantize_avatar(avatar_url: str, username: str, size: int = 28) -> List[List[int]]:
    """Download user avatar and quantize it into a 28x28 grid of levels 0..4."""
    try:
        from PIL import Image, ImageEnhance, ImageOps  # type: ignore

        raw = _http_bytes(avatar_url, {"User-Agent": "github-profile-generator"})
        img = Image.open(io.BytesIO(raw)).convert("RGBA")
        # Composite transparent pixels onto dark background so silhouettes stay crisp.
        bg = Image.new("RGBA", img.size, (16, 16, 20, 255))
        composed = Image.alpha_composite(bg, img).convert("L")
        composed = ImageOps.autocontrast(composed, cutoff=2)
        composed = ImageEnhance.Contrast(composed).enhance(1.35)
        small = composed.resize((size, size), Image.Resampling.LANCZOS)

        grid: List[List[int]] = []
        for y in range(size):
            row: List[int] = []
            for x in range(size):
                lum = small.getpixel((x, y))
                if lum < 45:
                    lvl = 0
                elif lum < 100:
                    lvl = 1
                elif lum < 155:
                    lvl = 2
                elif lum < 210:
                    lvl = 3
                else:
                    lvl = 4
                row.append(lvl)
            grid.append(row)
        return grid
    except Exception:
        return fallback_avatar_grid(username, size)


def fallback_avatar_grid(username: str, size: int = 28) -> List[List[int]]:
    """Generate a symmetric pixel identicon grid when avatar download is unavailable."""
    digest = hashlib.sha256(username.encode("utf-8")).digest()
    grid: List[List[int]] = [[0] * size for _ in range(size)]
    half = size // 2
    for y in range(2, size - 2):
        for x in range(2, half):
            byte = digest[(y * half + x) % len(digest)]
            lvl = (byte % 5) if (byte & 1) else 0
            # Soft circular mask
            dx = (x - size / 2 + 0.5) / (size / 2 - 1)
            dy = (y - size / 2 + 0.5) / (size / 2 - 1)
            if dx * dx + dy * dy <= 0.88:
                grid[y][x] = lvl
                grid[y][size - 1 - x] = lvl
    return grid


def _short_hash(seed: str) -> str:
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:7]


def _resolve_about(
    config_about: List[str],
    username: str,
    repos: List[Dict[str, Any]],
    location: str,
) -> List[Tuple[str, str]]:
    if config_about and not (len(config_about) == 1 and config_about[0].lower() == "auto"):
        return [
            (_short_hash(f"{username}-{idx}-{line}"), line)
            for idx, line in enumerate(config_about[:5])
        ]

    entries: List[Tuple[str, str]] = []
    sorted_recent = sorted(
        repos,
        key=lambda r: r.get("pushedAt") or "",
        reverse=True,
    )
    for repo in sorted_recent[:3]:
        name = repo.get("name", "project")
        lang = (repo.get("primaryLanguage") or {}).get("name") or "code"
        desc = (repo.get("description") or "").strip()
        msg = f"shipping {name} ({lang}) — {desc}" if desc else f"building {name} with {lang}"
        entries.append((_short_hash(f"{username}-{name}"), msg))

    if len(entries) < 4:
        entries.append((_short_hash(f"{username}-explore"), "exploring open source, web architecture & automation"))
    if len(entries) < 5:
        loc_suffix = f", {location}" if location else ""
        entries.append((_short_hash(f"{username}-init"), f"init: @{username}{loc_suffix}"))
    return entries[:5]


def _resolve_stack(
    config_stack: List[str],
    languages: List[Tuple[str, float]],
    repos: List[Dict[str, Any]],
) -> List[str]:
    if config_stack and not (len(config_stack) == 1 and str(config_stack[0]).lower() == "auto"):
        return list(config_stack)[:10]

    topic_map = {
        "react": "React",
        "reactjs": "React",
        "nextjs": "Next.js",
        "next": "Next.js",
        "tailwindcss": "Tailwind CSS",
        "tailwind": "Tailwind CSS",
        "vite": "Vite",
        "nodejs": "Node.js",
        "node": "Node.js",
        "typescript": "TypeScript",
        "javascript": "JavaScript",
        "html5": "HTML",
        "css3": "CSS",
        "bootstrap": "Bootstrap",
        "vue": "Vue",
        "angular": "Angular",
        "svelte": "Svelte",
        "sass": "Sass",
        "scss": "SCSS",
        "redux": "Redux",
        "firebase": "Firebase",
        "express": "Express",
        "figma": "Figma",
        "docker": "Docker",
    }

    seen: set[str] = set()
    result: List[str] = []

    def add_item(label: str) -> None:
        key = label.strip().lower()
        if key and key not in seen and len(result) < 10:
            seen.add(key)
            result.append(label.strip())

    for lang_name, _ in languages:
        add_item(lang_name)

    for repo in repos:
        topic_nodes = ((repo.get("repositoryTopics") or {}).get("nodes")) or []
        for node in topic_nodes:
            t_name = (((node or {}).get("topic") or {}).get("name") or "").lower()
            if t_name in topic_map:
                add_item(topic_map[t_name])

    frontend_defaults = [
        "HTML",
        "CSS",
        "JavaScript",
        "TypeScript",
        "React",
        "Next.js",
        "Tailwind CSS",
        "Vite",
        "Node.js",
        "Git",
    ]
    for item in frontend_defaults:
        add_item(item)

    return result[:10]


def _resolve_links(config_links: Dict[str, str], user: Dict[str, Any], username: str) -> List[Tuple[str, str]]:
    resolved: List[Tuple[str, str]] = []
    mapping = [
        ("GitHub", "github", f"github.com/{username}"),
        ("Website", "website", (user.get("websiteUrl") or "").replace("https://", "").replace("http://", "").rstrip("/")),
        ("X / Twitter", "twitter", f"@{user['twitterUsername']}" if user.get("twitterUsername") else ""),
        ("LinkedIn", "linkedin", ""),
        ("Instagram", "instagram", ""),
        ("Email", "email", user.get("email") or ""),
    ]
    for label, key, auto_val in mapping:
        cfg_val = (config_links.get(key) or "").strip()
        if cfg_val.lower() == "auto":
            val = auto_val
        else:
            val = cfg_val
        if val:
            resolved.append((label, val))
    if not resolved:
        resolved.append(("GitHub", f"github.com/{username}"))
    return resolved[:5]


def fetch_profile_data(config: Dict[str, Any]) -> ProfileData:
    """Fetch live profile data via GitHub GraphQL (or REST fallback) and merge config."""
    username = (
        os.environ.get("GITHUB_USERNAME")
        or config.get("username")
        or "gargiyadav711"
    ).strip()
    token = os.environ.get("GITHUB_TOKEN", "").strip()

    user: Dict[str, Any] = {}
    if token:
        try:
            res = _http_json(
                "https://api.github.com/graphql",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "User-Agent": "github-profile-generator",
                },
                payload={"query": GRAPHQL_QUERY, "variables": {"login": username}},
            )
            user = (res.get("data") or {}).get("user") or {}
        except Exception:
            user = {}

    if not user:
        user = _fetch_rest_fallback(username)

    raw_name = config.get("display_name", "auto")
    if not raw_name or str(raw_name).lower() == "auto":
        gh_name = (user.get("name") or "").strip()
        # Use first word for crisp giant pixel block letters if full name is long.
        if gh_name:
            first = gh_name.split()[0]
            display_name = gh_name if len(gh_name) <= 10 else first
        else:
            display_name = username[:10]
    else:
        display_name = str(raw_name)

    raw_tagline = config.get("tagline", "auto")
    if not raw_tagline or str(raw_tagline).lower() == "auto":
        tagline = (user.get("bio") or "").strip() or "Building software, shipping ideas & learning in public"
    else:
        tagline = str(raw_tagline)

    raw_location = config.get("location", "auto")
    if not raw_location or str(raw_location).lower() == "auto":
        location = (user.get("location") or "").strip() or f"github.com/{username}"
    else:
        location = str(raw_location)

    followers = (user.get("followers") or {}).get("totalCount", 0)
    following = (user.get("following") or {}).get("totalCount", 0)

    repos_obj = user.get("repositories") or {}
    repo_nodes: List[Dict[str, Any]] = repos_obj.get("nodes") or []
    total_repos = repos_obj.get("totalCount", len(repo_nodes))
    total_stars = sum(int(r.get("stargazerCount", 0) or 0) for r in repo_nodes)

    contrib = user.get("contributionsCollection") or {}
    commits = int(contrib.get("totalCommitContributions", 0) or 0)
    prs = int(contrib.get("totalPullRequestContributions", 0) or 0)
    issues = int(contrib.get("totalIssueContributions", 0) or 0)

    cal = contrib.get("contributionCalendar") or {}
    total_contributions = int(cal.get("totalContributions", 0) or 0)
    raw_weeks = cal.get("weeks") or []
    calendar_weeks: List[List[Tuple[int, int]]] = []
    for week in raw_weeks[-52:]:
        days: List[Tuple[int, int]] = []
        for day in week.get("contributionDays") or []:
            cnt = int(day.get("contributionCount", 0) or 0)
            lvl = LEVEL_MAP.get(day.get("contributionLevel", "NONE"), 0)
            days.append((cnt, lvl))
        if days:
            calendar_weeks.append(days)

    current_streak, longest_streak = compute_streaks(calendar_weeks)

    # Language breakdown across owned non-fork repositories
    lang_bytes: Dict[str, int] = {}
    for repo in repo_nodes:
        edges = ((repo.get("languages") or {}).get("edges")) or []
        if edges:
            for edge in edges:
                lang_name = ((edge.get("node") or {}).get("name")) or ""
                if lang_name:
                    lang_bytes[lang_name] = lang_bytes.get(lang_name, 0) + int(edge.get("size", 0) or 0)
        else:
            p_lang = ((repo.get("primaryLanguage") or {}).get("name")) or ""
            if p_lang:
                lang_bytes[p_lang] = lang_bytes.get(p_lang, 0) + 1

    total_bytes = sum(lang_bytes.values())
    if total_bytes > 0:
        sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:6]
        languages = [(name, round((size / total_bytes) * 100, 1)) for name, size in sorted_langs]
    else:
        languages = [("JavaScript", 35.0), ("TypeScript", 25.0), ("Python", 25.0), ("HTML/CSS", 15.0)]

    # Featured projects: config list > pinnedItems > top repos
    featured_names = [str(x).lower() for x in (config.get("featured_repos") or [])]
    pinned_nodes = ((user.get("pinnedItems") or {}).get("nodes")) or []
    candidate_nodes: List[Dict[str, Any]] = []
    if featured_names:
        by_name = {str(r.get("name", "")).lower(): r for r in repo_nodes}
        for name in featured_names:
            if name in by_name:
                candidate_nodes.append(by_name[name])
    if not candidate_nodes and pinned_nodes:
        candidate_nodes = [n for n in pinned_nodes if n]
    if not candidate_nodes:
        candidate_nodes = sorted(
            [r for r in repo_nodes if r.get("name", "").lower() != username.lower()],
            key=lambda r: (int(r.get("stargazerCount", 0) or 0), r.get("pushedAt") or ""),
            reverse=True,
        )

    projects: List[RepoInfo] = []
    for r in candidate_nodes[:4]:
        projects.append(
            RepoInfo(
                name=r.get("name") or "project",
                description=(r.get("description") or "No description provided.").strip(),
                language=((r.get("primaryLanguage") or {}).get("name")) or "Markdown",
                stars=int(r.get("stargazerCount", 0) or 0),
                forks=int(r.get("forkCount", 0) or 0),
                url=r.get("url") or f"https://github.com/{username}",
            )
        )

    avatar_url = user.get("avatarUrl") or f"https://github.com/{username}.png?size=200"
    avatar_grid = quantize_avatar(avatar_url, username, size=28)
    about_entries = _resolve_about(config.get("about") or [], username, repo_nodes, location)
    stack = _resolve_stack(config.get("stack") or [], languages, repo_nodes)
    links = _resolve_links(config.get("links") or {}, user, username)

    return ProfileData(
        username=username,
        display_name=display_name,
        tagline=tagline,
        location=location,
        followers=followers,
        following=following,
        total_repos=total_repos,
        commits=commits,
        prs=prs,
        issues=issues,
        stars=total_stars,
        total_contributions=total_contributions,
        current_streak=current_streak,
        longest_streak=longest_streak,
        calendar_weeks=calendar_weeks,
        languages=languages,
        projects=projects,
        about_entries=about_entries,
        stack=stack,
        links=links,
        avatar_grid=avatar_grid,
    )


def _fetch_rest_fallback(username: str) -> Dict[str, Any]:
    """Best-effort REST API fallback when no GraphQL token is set."""
    headers = {"User-Agent": "github-profile-generator", "Accept": "application/vnd.github+json"}
    user_json: Dict[str, Any] = {}
    repos_json: List[Dict[str, Any]] = []
    try:
        user_json = _http_json(f"https://api.github.com/users/{username}", headers)
        repos_raw = _http_json(
            f"https://api.github.com/users/{username}/repos?sort=pushed&per_page=100",
            headers,
        )
        if isinstance(repos_raw, list):
            repos_json = [r for r in repos_raw if not r.get("fork")]
    except (urllib.error.URLError, TimeoutError, ValueError):
        pass

    repo_nodes = [
        {
            "name": r.get("name"),
            "description": r.get("description"),
            "stargazerCount": r.get("stargazers_count", 0),
            "forkCount": r.get("forks_count", 0),
            "url": r.get("html_url"),
            "pushedAt": r.get("pushed_at"),
            "primaryLanguage": {"name": r.get("language")} if r.get("language") else None,
            "languages": {"edges": []},
        }
        for r in repos_json
    ]

    return {
        "login": username,
        "name": user_json.get("name"),
        "bio": user_json.get("bio"),
        "location": user_json.get("location"),
        "websiteUrl": user_json.get("blog"),
        "twitterUsername": user_json.get("twitter_username"),
        "email": user_json.get("email"),
        "avatarUrl": user_json.get("avatar_url") or f"https://github.com/{username}.png?size=200",
        "followers": {"totalCount": user_json.get("followers", 0)},
        "following": {"totalCount": user_json.get("following", 0)},
        "contributionsCollection": {
            "totalCommitContributions": 0,
            "totalPullRequestContributions": 0,
            "totalIssueContributions": 0,
            "contributionCalendar": {"totalContributions": 0, "weeks": []},
        },
        "pinnedItems": {"nodes": []},
        "repositories": {"totalCount": user_json.get("public_repos", len(repo_nodes)), "nodes": repo_nodes},
    }
