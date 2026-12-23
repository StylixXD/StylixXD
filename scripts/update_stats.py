#!/usr/bin/env python3
"""
Auto-updates live GitHub stats, streak, language breakdown, and featured project
star counts for @StylixXD's obsidian-black + ice-blue animated SVG README cards.
Uses only the Python standard library + GitHub GraphQL API.
"""
import html
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GH_USERNAME", "StylixXD")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(REPO_ROOT, "assets")

# Obsidian Black + PFP-matched Ocean / Ice Blue palette
BG_CARD = "#09090b"
BG_INNER = "#101216"
BG_PILL = "#14181e"
BG_ACCENT_SOFT = "#0c1f2c"
BORDER = "#1e2630"
BORDER_SUBTLE = "#171d26"
ACCENT = "#38bdf8"
ACCENT_LIGHT = "#7dd3fc"
ACCENT_PALE = "#bae6fd"
TEXT = "#f8fafc"
TEXT_SEC = "#94a3b8"
TEXT_MUTED = "#64748b"

FONT_SANS = "'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
FONT_MONO = "'JetBrains Mono', 'SF Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

BASE_STYLE = f"""
svg {{ font-family: {FONT_SANS}; }}
.mono {{ font-family: {FONT_MONO}; }}
.up {{ animation: up .75s cubic-bezier(.16,1,.3,1) both; }}
.pop {{ transform-box: fill-box; transform-origin: center; animation: pop .55s cubic-bezier(.34,1.56,.64,1) both; }}
.fade {{ animation: fade .9s ease both; }}
.spin {{ transform-box: fill-box; transform-origin: center; animation: spin 36s linear infinite; }}
.spin-r {{ transform-box: fill-box; transform-origin: center; animation: spin 26s linear infinite reverse; }}
.bob {{ transform-box: fill-box; transform-origin: center; animation: bob 6.5s ease-in-out infinite; }}
.pulse {{ animation: pulse 2.2s ease-in-out infinite; }}
.grow {{ transform-box: fill-box; transform-origin: left center; animation: grow 1.1s cubic-bezier(.16,1,.3,1) both; }}
.wave {{ animation: wave 3.6s linear infinite; }}
@keyframes up {{ from {{ opacity: 0; transform: translateY(12px); }} to {{ opacity: 1; transform: translateY(0); }} }}
@keyframes pop {{ from {{ opacity: 0; transform: scale(.72); }} to {{ opacity: 1; transform: scale(1); }} }}
@keyframes fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
@keyframes spin {{ to {{ transform: rotate(360deg); }} }}
@keyframes bob {{ 0%, 100% {{ transform: translateY(0) rotate(0deg); }} 50% {{ transform: translateY(-7px) rotate(8deg); }} }}
@keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .35; }} }}
@keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
@keyframes wave {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-80px); }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
"""

FEATURED_PROJECTS = [
    (
        "project-styflix.svg",
        "Styflix",
        "Fast, minimal open-source Android & Android TV",
        "media hub built with Kotlin & Jetpack Compose.",
        "Kotlin",
        "#A97BFF",
        0.10,
    ),
    (
        "project-styopify.svg",
        "Styopify-Desktop",
        "Local-first desktop music player with SQLite,",
        "dual-deck Web Audio DSP & word-synced lyrics.",
        "TypeScript",
        "#3178c6",
        0.17,
    ),
    (
        "project-portfolio.svg",
        "Portfolio",
        "Personal developer & tool maker portfolio built",
        "with Next.js 15, React 19 & Tailwind CSS v4.",
        "TypeScript",
        "#3178c6",
        0.24,
    ),
    (
        "project-tgbot.svg",
        "tg-bot",
        "High-throughput Telegram bot concurrency engine",
        "with MTProto session multiplexing & backoff.",
        "Python",
        "#3776ab",
        0.31,
    ),
]


def esc(s):
    return html.escape(str(s), quote=True)


def svg_wrap(w, h, body, extra_defs=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">
<defs>
<style>{BASE_STYLE.strip()}</style>
{extra_defs}
</defs>
{body}
</svg>'''


def save(filename, content):
    os.makedirs(ASSETS_DIR, exist_ok=True)
    path = os.path.join(ASSETS_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"updated {filename}")


def fetch_github_data():
    query = """
    query($login: String!) {
      user(login: $login) {
        createdAt
        followers { totalCount }
        repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER) {
          totalCount
          nodes {
            name
            stargazerCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        contributionsCollection {
          totalCommitContributions
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-readme-updater",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    if "errors" in res:
        raise RuntimeError(f"GraphQL errors: {res['errors']}")
    return res["data"]["user"]


def fmt_date(iso_date):
    if not iso_date:
        return ""
    dt = datetime.strptime(iso_date, "%Y-%m-%d")
    return dt.strftime("%b %-d")


def fmt_range(start, end, include_year=False):
    if not start or not end:
        return "No activity yet"
    s = fmt_date(start)
    e = fmt_date(end)
    if start == end:
        return f"{s}, {start[:4]}" if include_year else s
    if include_year:
        return f"{s} – {e}, {end[:4]}"
    return f"{s} – {e}"


def compute_streaks(calendar):
    days = []
    for w in calendar["weeks"]:
        days.extend(w["contributionDays"])
    days.sort(key=lambda d: d["date"])

    longest = 0
    cur = 0
    longest_start = longest_end = ""
    run_start = ""
    for d in days:
        if d["contributionCount"] > 0:
            if cur == 0:
                run_start = d["date"]
            cur += 1
            if cur > longest:
                longest = cur
                longest_start, longest_end = run_start, d["date"]
        else:
            cur = 0

    curr_streak = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    curr_end = days[idx]["date"] if idx >= 0 else ""
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        curr_streak += 1
        idx -= 1
    curr_start = days[idx + 1]["date"] if curr_streak > 0 else ""

    return {
        "total": calendar["totalContributions"],
        "curr": curr_streak,
        "curr_range": fmt_range(curr_start, curr_end, include_year=False),
        "longest": longest,
        "longest_range": fmt_range(longest_start, longest_end, include_year=True),
    }


def compute_languages(repo_nodes):
    langs = {}
    for r in repo_nodes:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or ACCENT
            sz = edge["size"]
            langs[name] = (langs.get(name, (0, color))[0] + sz, color)
    total = sum(v[0] for v in langs.values()) or 1
    items = sorted(langs.items(), key=lambda x: -x[1][0])

    # Merge HTML + CSS if both exist
    merged = []
    html_css_bytes = 0
    for name, (sz, col) in items:
        if name in ("HTML", "CSS"):
            html_css_bytes += sz
        else:
            merged.append((name, sz / total * 100.0, col))
    if html_css_bytes > 0:
        merged.append(("HTML / CSS", html_css_bytes / total * 100.0, "#e34c26"))

    merged.sort(key=lambda x: -x[1])
    return merged[:5]


def make_stats(public_repos, total_stars, total_commits, followers, langs):
    kpis = [
        ("PUBLIC REPOS", str(public_repos), "Shipped & open"),
        ("TOTAL STARS", str(total_stars), "Across projects"),
        ("YOUR COMMITS", str(total_commits), "Pushed this year"),
        ("FOLLOWERS", str(followers), "Growing steadily"),
    ]
    kpi_svg = ""
    for i, (label, val, sub) in enumerate(kpis):
        x = 24 + i * 201
        kpi_svg += f'''<g class="up" style="animation-delay:{0.08 + i*0.07:.2f}s">
  <rect x="{x}" y="82" width="189" height="84" rx="18" fill="{BG_INNER}" stroke="{BORDER_SUBTLE}" stroke-width="1"/>
  <text x="{x+18}" y="106" fill="{TEXT_MUTED}" font-size="10.5" font-weight="600" class="mono" letter-spacing="0.06em">{esc(label)}</text>
  <text x="{x+18}" y="139" fill="{TEXT}" font-size="30" font-weight="800" letter-spacing="-0.03em">{esc(val)}</text>
  <text x="{x+18}" y="156" fill="{TEXT_MUTED}" font-size="11">{esc(sub)}</text>
</g>'''

    bar_w = 792
    defs = '<clipPath id="langBar"><rect x="24" y="196" width="792" height="12" rx="6"/></clipPath>'
    bx = 24.0
    bar_svg = ""
    for _, pct, col in langs:
        w = bar_w * (pct / 100.0)
        bar_svg += f'<rect x="{bx:.1f}" y="196" width="{max(w, 2.5):.1f}" height="12" fill="{col}"/>'
        bx += w

    legend_svg = ""
    lx = 24
    for name, pct, col in langs:
        legend_svg += f'''<circle cx="{lx+4}" cy="230" r="4" fill="{col}"/>
<text x="{lx+14}" y="234" fill="{TEXT_SEC}" font-size="12" font-weight="500">{esc(name)} <tspan fill="{TEXT_MUTED}" class="mono">{pct:.1f}%</tspan></text>'''
        lx += 148 if name != "HTML / CSS" else 156

    body = f'''
<rect x="0.75" y="0.75" width="838.5" height="262.5" rx="28" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>
<g class="up">
  <rect x="24" y="22" width="40" height="40" rx="13" fill="{BG_ACCENT_SOFT}" stroke="{ACCENT}" stroke-opacity="0.45" stroke-width="1.2"/>
  <g transform="translate(34 32) scale(0.84)" stroke="{ACCENT_LIGHT}" stroke-width="2.1" fill="none" stroke-linecap="round" stroke-linejoin="round">
    <path d="M18 20V10M12 20V4M6 20v-6"/>
  </g>
  <text x="78" y="48" fill="{TEXT}" font-size="22" font-weight="700" letter-spacing="-0.02em">GitHub activity</text>
  <text x="814" y="46" fill="{TEXT_MUTED}" font-size="12" text-anchor="end" class="mono">// 03</text>
</g>
{kpi_svg}
<text x="24" y="186" fill="{TEXT_MUTED}" font-size="10.5" font-weight="600" class="mono" letter-spacing="0.06em">MOST USED LANGUAGES</text>
<g clip-path="url(#langBar)" class="grow" style="animation-delay:0.35s">
  {bar_svg}
</g>
<g class="fade" style="animation-delay:0.5s">
  {legend_svg}
</g>
'''
    save("stats.svg", svg_wrap(840, 264, body, defs))


def make_streak(streaks, created_at):
    joined_dt = datetime.strptime(created_at[:10], "%Y-%m-%d")
    joined_label = f"{joined_dt.strftime('%b %Y')} – Present"

    body = f'''
<rect x="0.75" y="0.75" width="838.5" height="170.5" rx="28" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>

<!-- Left: Total -->
<g class="up" style="animation-delay:0.1s">
  <text x="150" y="56" fill="{TEXT_MUTED}" font-size="11" font-weight="600" text-anchor="middle" class="mono" letter-spacing="0.08em">YOUR ACTIVITY</text>
  <text x="150" y="102" fill="{TEXT}" font-size="40" font-weight="800" text-anchor="middle" letter-spacing="-0.03em">{esc(streaks["total"])}</text>
  <text x="150" y="128" fill="{TEXT_MUTED}" font-size="12" text-anchor="middle">{esc(joined_label)}</text>
</g>

<line x1="292" y1="36" x2="292" y2="136" stroke="{BORDER}" stroke-width="1"/>

<!-- Center: Current Streak with animated ice-blue ring -->
<g class="pop" style="animation-delay:0.2s">
  <circle cx="420" cy="86" r="56" fill="{BG_ACCENT_SOFT}" fill-opacity="0.65" stroke="{ACCENT}" stroke-opacity="0.25" stroke-width="3"/>
  <g class="spin" style="transform-origin:420px 86px">
    <circle cx="420" cy="86" r="56" fill="none" stroke="{ACCENT}" stroke-width="3" stroke-linecap="round" stroke-dasharray="110 250"/>
  </g>
  <text x="420" y="84" fill="{TEXT}" font-size="38" font-weight="800" text-anchor="middle" letter-spacing="-0.03em">{esc(streaks["curr"])}</text>
  <text x="420" y="104" fill="{ACCENT_PALE}" font-size="10.5" font-weight="700" text-anchor="middle" class="mono" letter-spacing="0.08em">CURRENT STREAK</text>
  <text x="420" y="120" fill="{TEXT_MUTED}" font-size="10.5" text-anchor="middle">{esc(streaks["curr_range"])}</text>
</g>

<line x1="548" y1="36" x2="548" y2="136" stroke="{BORDER}" stroke-width="1"/>

<!-- Right: Longest Streak -->
<g class="up" style="animation-delay:0.3s">
  <text x="690" y="56" fill="{TEXT_MUTED}" font-size="11" font-weight="600" text-anchor="middle" class="mono" letter-spacing="0.08em">LONGEST STREAK</text>
  <text x="690" y="102" fill="{TEXT}" font-size="40" font-weight="800" text-anchor="middle" letter-spacing="-0.03em">{esc(streaks["longest"])}</text>
  <text x="690" y="128" fill="{TEXT_MUTED}" font-size="12" text-anchor="middle">{esc(streaks["longest_range"])}</text>
</g>
'''
    save("streak.svg", svg_wrap(840, 172, body))


def make_project(filename, title, desc1, desc2, lang, lang_color, stars, delay):
    if stars > 0:
        star_pill = f'''<rect x="336" y="22" width="52" height="24" rx="12" fill="{BG_PILL}" stroke="{BORDER}" stroke-width="1"/>
  <text x="362" y="38" fill="{TEXT_SEC}" font-size="11.5" font-weight="600" text-anchor="middle" class="mono">★ {stars}</text>'''
    else:
        star_pill = f'''<rect x="326" y="22" width="62" height="24" rx="12" fill="{BG_ACCENT_SOFT}" stroke="{ACCENT}" stroke-opacity="0.4" stroke-width="1"/>
  <text x="357" y="38" fill="{ACCENT_PALE}" font-size="10.5" font-weight="600" text-anchor="middle" class="mono">ACTIVE</text>'''

    body = f'''
<rect x="0.75" y="0.75" width="410.5" height="184.5" rx="24" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>
<rect x="24" y="22" width="38" height="38" rx="12" fill="{BG_INNER}" stroke="{BORDER}" stroke-width="1"/>
<g transform="translate(34 32) scale(0.75)" stroke="{ACCENT_LIGHT}" stroke-width="2.1" fill="none" stroke-linecap="round" stroke-linejoin="round">
  <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
</g>
{star_pill}
<g class="up" style="animation-delay:{delay:.2f}s">
  <text x="24" y="92" fill="{TEXT}" font-size="19" font-weight="700" letter-spacing="-0.02em">{esc(title)}</text>
  <text x="24" y="116" fill="{TEXT_SEC}" font-size="13">{esc(desc1)}</text>
  <text x="24" y="135" fill="{TEXT_SEC}" font-size="13">{esc(desc2)}</text>
</g>
<line x1="24" y1="150" x2="388" y2="150" stroke="{BORDER_SUBTLE}" stroke-width="1"/>
<circle cx="30" cy="166" r="4.5" fill="{lang_color}"/>
<text x="41" y="170" fill="{TEXT_SEC}" font-size="12" font-weight="500">{esc(lang)}</text>
<text x="388" y="170" fill="{ACCENT_LIGHT}" font-size="11.5" font-weight="600" text-anchor="end" class="mono">VIEW REPO ↗</text>
'''
    save(filename, svg_wrap(412, 186, body))


def main():
    if not TOKEN:
        print("Error: GITHUB_TOKEN or GH_TOKEN is required", file=sys.stderr)
        sys.exit(1)

    user = fetch_github_data()
    repo_nodes = user["repositories"]["nodes"]
    public_repos = user["repositories"]["totalCount"]
    total_stars = sum(r["stargazerCount"] for r in repo_nodes)
    followers = user["followers"]["totalCount"]
    stars_by_name = {r["name"]: r["stargazerCount"] for r in repo_nodes}

    total_commits = user["contributionsCollection"]["totalCommitContributions"]
    streaks = compute_streaks(user["contributionsCollection"]["contributionCalendar"])
    langs = compute_languages(repo_nodes)

    make_stats(public_repos, total_stars, total_commits, followers, langs)
    make_streak(streaks, user["createdAt"])
    for fname, title, d1, d2, lang, col, delay in FEATURED_PROJECTS:
        make_project(fname, title, d1, d2, lang, col, stars_by_name.get(title, 0), delay)

    print(
        f"Done! repos={public_repos} stars={total_stars} "
        f"contribs={streaks['total']} streak={streaks['curr']} followers={followers}"
    )


if __name__ == "__main__":
    main()
