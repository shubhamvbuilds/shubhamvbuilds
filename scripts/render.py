#!/usr/bin/env python3
"""Render the blueprint-style profile cards in ./cards from live GitHub data.

Standard library only. Needs a token in GITHUB_TOKEN (or GH_TOKEN) for the
GraphQL contribution calendar; the GitHub Action passes its own.

    GITHUB_TOKEN=$(gh auth token) python3 scripts/render.py
"""

import datetime as dt
import json
import math
import os
import random
import urllib.request
from html import escape
from pathlib import Path

USER = "shubhamvbuilds"
NAME = "SHUBHAM VERMA"
TAGLINE = "Full-stack engineer · builds AI products · India"
MOTTO = "just working, learning, experimenting, and building"
FEATURED = [
    "swasthyadarpan-ai",
    "dev-username-checker",
    "imagealchemy-ai",
    "flowboard",
    "lingoloom",
    "summify-ai",
]
BOM = [
    ("LANGUAGES", "TypeScript · Python · JavaScript · C++", False),
    ("FRONTEND", "Next.js · React · Tailwind CSS · Redux · Astro", False),
    ("BACKEND", "Node.js · Express · MongoDB · PostgreSQL", False),
    ("AI / MODELS", "OpenAI · Claude · Gemini · Ollama · Hugging Face · Replicate", True),
    ("AI / FRAMEWORKS", "Vercel AI SDK · LangChain · Pinecone", True),
    ("AI / DEV TOOLS", "Claude Code · Cursor · GitHub Copilot", True),
    ("INFRA", "Cloudflare Workers · Vercel · Docker · GitHub Actions", False),
]

# (key, label, handle shown on the card); URLs live in README.md
CONTACTS = [
    ("site", "WEBSITE", "shubham-codes.vercel.app"),
    ("linkedin", "LINKEDIN", "a-shubham-verma"),
    ("x", "X", "@shubhamvbuilds"),
    ("youtube", "YOUTUBE", "@shubhamvbuilds"),
    ("instagram", "INSTAGRAM", "@shubhamvbuilds"),
]

OUT = Path(__file__).resolve().parent.parent / "cards"

# Blueprint palette
BG = "#0f4c8a"
BG_DEEP = "#0b3d70"
INK = "#e6f0ff"
INK_DIM = "#9fbde0"
GRID_MINOR = "#ffffff12"
GRID_MAJOR = "#ffffff24"
AMBER = "#ffc857"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

BASE_CSS = f"""
text{{font-family:{MONO};fill:{INK}}}
.dim{{fill:{INK_DIM}}}
.amber{{fill:{AMBER}}}
.fade{{animation:fade .8s ease-out both}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""


# ---------------------------------------------------------------- data

def token():
    return os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


def api(url, body=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-card-renderer"}
    if token():
        headers["Authorization"] = f"Bearer {token()}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch():
    q = """query($u:String!){user(login:$u){
      contributionsCollection{contributionCalendar{totalContributions
        weeks{contributionDays{date contributionCount}}}}}}"""
    cal = api("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}})
    cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    user = api(f"https://api.github.com/users/{USER}")
    repos, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    return cal, user, repos


# ---------------------------------------------------------------- helpers

def svg(w, h, body, css="", label=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
        f"<style>{BASE_CSS}{css}</style>{body}</svg>\n"
    )


def paper(w, h, pid):
    """Blueprint sheet: fill, grid, inset border with corner ticks."""
    return f"""
<defs>
 <pattern id="g{pid}" width="10" height="10" patternUnits="userSpaceOnUse">
  <path d="M10 0H0V10" fill="none" stroke="{GRID_MINOR}" stroke-width="1"/></pattern>
 <pattern id="G{pid}" width="50" height="50" patternUnits="userSpaceOnUse">
  <rect width="50" height="50" fill="url(#g{pid})"/>
  <path d="M50 0H0V50" fill="none" stroke="{GRID_MAJOR}" stroke-width="1"/></pattern>
 <radialGradient id="v{pid}" cx="50%" cy="40%" r="75%">
  <stop offset="0" stop-color="{BG}"/><stop offset="1" stop-color="{BG_DEEP}"/></radialGradient>
</defs>
<rect width="{w}" height="{h}" rx="10" fill="url(#v{pid})"/>
<rect width="{w}" height="{h}" rx="10" fill="url(#G{pid})"/>
<rect x="8" y="8" width="{w-16}" height="{h-16}" rx="4" fill="none" stroke="{INK}" stroke-opacity=".55"
 stroke-width="1" stroke-dasharray="{2*(w+h)}" stroke-dashoffset="{2*(w+h)}" style="animation:draw 1.6s ease-out forwards"/>
"""


def wrap(text, width, max_lines):
    words, lines, cur = (text or "").split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= width:
            cur = f"{cur} {w}".strip()
        else:
            lines.append(cur)
            cur = w
            if len(lines) == max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if len(lines) == max_lines and len(" ".join(lines)) < len(text or ""):
        lines[-1] = lines[-1][: width - 1].rstrip() + "…"
    return lines


def ago(iso, today):
    d = (today - dt.date.fromisoformat(iso[:10])).days
    if d <= 0:
        return "today"
    if d < 30:
        return f"{d}d ago"
    if d < 365:
        return f"{d // 30}mo ago"
    return f"{d // 365}y ago"


# ---------------------------------------------------------------- cards

def hero(today, total):
    w, h = 840, 270
    rows = [
        ("PROJECT", USER),
        ("DRAWN BY", "Shubham Verma"),
        ("LOCATION", "India  IN"),
        ("REVISED", today.isoformat()),
        ("SHEET", "01 / 05"),
    ]
    bx, by, bw, rh = 590, 108, 222, 26
    block = f'<g class="fade" style="animation-delay:.9s">'
    block += f'<rect x="{bx}" y="{by}" width="{bw}" height="{rh*len(rows)}" fill="{BG_DEEP}" fill-opacity=".55" stroke="{INK}" stroke-opacity=".7"/>'
    block += f'<line x1="{bx+78}" y1="{by}" x2="{bx+78}" y2="{by+rh*len(rows)}" stroke="{INK}" stroke-opacity=".4"/>'
    for i, (k, v) in enumerate(rows):
        y = by + rh * i
        if i:
            block += f'<line x1="{bx}" y1="{y}" x2="{bx+bw}" y2="{y}" stroke="{INK}" stroke-opacity=".4"/>'
        block += f'<text x="{bx+8}" y="{y+17}" font-size="9.5" class="dim" letter-spacing="1">{k}</text>'
        block += f'<text x="{bx+88}" y="{y+17}" font-size="11.5">{escape(v)}</text>'
    block += "</g>"

    body = paper(w, h, "h") + f"""
<text x="34" y="44" font-size="11" class="dim fade" letter-spacing="3" style="animation-delay:.3s">FIG. 01 — ELEVATION OF A BUILDER</text>
<line x1="28" y1="112" x2="560" y2="112" stroke="{AMBER}" stroke-opacity=".5" stroke-dasharray="4 6" class="fade" style="animation-delay:.2s"/>
<text x="30" y="104" font-size="54" font-weight="700" letter-spacing="2" class="name">{NAME}</text>
<text x="34" y="142" font-size="15" class="fade" style="animation-delay:1.4s">{escape(TAGLINE)}</text>
<g class="fade" style="animation-delay:1.8s">
 <text x="34" y="196" font-size="13"><tspan class="amber">$</tspan> whoami</text>
 <text x="34" y="218" font-size="13" class="dim">&gt; {escape(MOTTO)}<tspan class="caret amber">▍</tspan></text>
</g>
<g stroke="{INK}" stroke-opacity=".6" fill="none" class="fade" style="animation-delay:1.1s">
 <circle cx="772" cy="58" r="20"/><path d="M772 30v56M744 58h56"/>
 <path d="M772 38l5 20h-10z" fill="{AMBER}" stroke="none"/>
</g>
<text x="772" y="27" font-size="9" text-anchor="middle" class="dim fade" style="animation-delay:1.1s">N</text>
<text x="{bx+bw}" y="{by+rh*len(rows)+18}" font-size="9.5" class="dim fade" text-anchor="end" letter-spacing="1" style="animation-delay:1.2s">{total} CONTRIBUTIONS · LAST 12 MO</text>
{block}"""
    css = f"""
.name{{fill:transparent;stroke:{INK};stroke-width:1.1;stroke-dasharray:900;stroke-dashoffset:900;
 animation:draw 2.4s ease-in-out forwards,ink .8s 2s ease-out forwards}}
@keyframes ink{{to{{fill:{INK}}}}}
.caret{{animation:blink 1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}"""
    return svg(w, h, body, css, f"{NAME}. {TAGLINE}. {MOTTO}")


def skyline(cal, today):
    weeks = cal["weeks"]
    counts = [sum(d["contributionCount"] for d in wk["contributionDays"]) for wk in weeks]
    days = [d for wk in weeks for d in wk["contributionDays"]]
    total = cal["totalContributions"]

    streak = best = 0
    for d in days:
        streak = streak + 1 if d["contributionCount"] else 0
        best = max(best, streak)
    top_day = max(days, key=lambda d: d["contributionCount"])
    peak = max(counts) or 1
    peak_i = counts.index(peak)

    w, h = 840, 330
    x0, ground, maxh = 36, 250, 150
    slot = (w - 2 * x0) / len(counts)
    bw = slot * 0.76
    rnd = random.Random(f"{USER}-{weeks[0]['contributionDays'][0]['date']}")

    towers = ""
    for i, c in enumerate(counts):
        x = x0 + i * slot
        delay = 0.4 + i * 0.03
        if c == 0:
            towers += (f'<rect x="{x:.1f}" y="{ground-4}" width="{bw:.1f}" height="4" fill="none" '
                       f'stroke="{INK}" stroke-opacity=".35" stroke-dasharray="2 2"/>')
            continue
        th = 10 + math.sqrt(c / peak) * maxh
        y = ground - th
        g = (f'<g class="rise" style="animation-delay:{delay:.2f}s">'
             f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{th:.1f}" '
             f'fill="{BG_DEEP}" stroke="{INK}" stroke-width=".9"/>')
        if th > 40 and rnd.random() < .5:  # antenna on some towers
            g += f'<line x1="{x+bw/2:.1f}" y1="{y:.1f}" x2="{x+bw/2:.1f}" y2="{y-8:.1f}" stroke="{INK}" stroke-width=".8"/>'
        lit_p = .25 + .6 * (c / peak)
        wy = y + 5
        while wy < ground - 5:
            for wx in (x + 2.2, x + bw - 5.2):
                if rnd.random() < lit_p:
                    flick = f' class="flick" style="animation-delay:{rnd.uniform(2, 9):.1f}s"' if rnd.random() < .12 else ""
                    g += f'<rect x="{wx:.1f}" y="{wy:.1f}" width="3" height="3" fill="{AMBER}"{flick}/>'
            wy += 6.5
        towers += g + "</g>"

    # crane over the current week: still under construction
    cx = x0 + (len(counts) - 1) * slot + bw + 7  # mast stands just right of this week's tower
    top = 66
    crane = f"""<g class="fade" style="animation-delay:2.4s" stroke="{AMBER}" fill="none" stroke-width="1.2">
 <path d="M{cx-4:.1f} {ground} V{top}"/><path d="M{cx+4:.1f} {ground} V{top}"/>
 <path d="M{cx-4:.1f} {ground} {''.join(f'L{cx+(4 if k%2==0 else -4):.1f} {ground-(k+1)*((ground-top)/12):.1f}' for k in range(12))}"/>
 <path d="M{cx-60:.1f} {top} H{cx+16:.1f} M{cx:.1f} {top-14} L{cx-60:.1f} {top} M{cx:.1f} {top-14} L{cx+16:.1f} {top} M{cx:.1f} {top-14} V{top}"/>
 <g class="swing" style="transform-origin:{cx-22:.1f}px {top}px"><path d="M{cx-22:.1f} {top} V{top+16}"/>
 <rect x="{cx-28:.1f}" y="{top+16}" width="12" height="6" fill="{AMBER}" fill-opacity=".7"/></g></g>
<text x="{cx-66:.1f}" y="{top-6}" font-size="9.5" text-anchor="end" class="amber fade" style="animation-delay:2.6s">THIS WEEK · {counts[-1]}</text>"""

    # dimension line on the tallest tower
    px = x0 + peak_i * slot
    ptop = ground - (10 + maxh)
    wk_start = dt.date.fromisoformat(weeks[peak_i]["contributionDays"][0]["date"])
    dl = px - 6
    dim = f"""<g class="fade" style="animation-delay:2s" stroke="{INK}" stroke-width=".8">
 <path d="M{dl:.1f} {ground} V{ptop}" marker-start="url(#ar)" marker-end="url(#ar)"/>
 <path d="M{dl-4:.1f} {ptop} H{px:.1f}" stroke-dasharray="2 2"/></g>
<text x="{dl-6:.1f}" y="{ptop+12}" font-size="10" text-anchor="end" class="fade" style="animation-delay:2.1s">PEAK {peak}</text>
<text x="{dl-6:.1f}" y="{ptop+24}" font-size="9" text-anchor="end" class="dim fade" style="animation-delay:2.1s">wk of {wk_start.strftime('%b %d')}</text>"""

    months, seen = "", set()
    for i, wk in enumerate(weeks):
        d = dt.date.fromisoformat(wk["contributionDays"][0]["date"])
        if d.day <= 7 and d.month not in seen and i > 0:
            seen.add(d.month)
            x = x0 + i * slot
            months += (f'<line x1="{x:.1f}" y1="{ground}" x2="{x:.1f}" y2="{ground+6}" stroke="{INK}" stroke-opacity=".6"/>'
                       f'<text x="{x+2:.1f}" y="{ground+17}" font-size="9" class="dim">{d.strftime("%b").upper()}</text>')

    stats = [
        (f"{total}", "contributions, 12 mo"),
        (f"{best}d", "longest streak"),
        (f"{top_day['contributionCount']}", f"busiest day · {dt.date.fromisoformat(top_day['date']).strftime('%b %d')}"),
        (f"{sum(1 for c in counts if c)}/{len(counts)}", "weeks with a build"),
    ]
    row = "".join(
        f'<text x="{36 + i*200}" y="{h-28}" font-size="16" font-weight="700">{v}'
        f'<tspan font-size="10" font-weight="400" class="dim" dx="8">{escape(k)}</tspan></text>'
        for i, (v, k) in enumerate(stats))

    body = paper(w, h, "s") + f"""
<defs><marker id="ar" viewBox="0 0 6 6" refX="3" refY="3" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
 <path d="M0 0L6 3L0 6z" fill="{INK}"/></marker></defs>
<text x="34" y="40" font-size="11" class="dim" letter-spacing="3">FIG. 02 — ONE TOWER PER WEEK OF COMMITS</text>
<text x="{w-34}" y="40" font-size="9.5" class="dim" text-anchor="end" letter-spacing="1">REFRESHED {today.isoformat()}</text>
<line x1="{x0-8}" y1="{ground}" x2="{w-x0+8}" y2="{ground}" stroke="{INK}" stroke-width="1.4"/>
<path d="M{x0-8} {ground+1} H{w-x0+8}" stroke="{INK}" stroke-opacity=".25" stroke-width="5" stroke-dasharray="1 4"/>
{towers}{dim}{crane}{months}
<g class="fade" style="animation-delay:2.2s">{row}</g>"""
    css = f"""
.rise{{transform-box:fill-box;transform-origin:50% 100%;animation:rise .9s cubic-bezier(.2,.8,.2,1) both}}
@keyframes rise{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
.flick{{animation:flick 6s steps(1) infinite}}
@keyframes flick{{0%,88%{{opacity:1}}90%,96%{{opacity:.15}}}}
.swing{{animation:swing 4s ease-in-out infinite}}
@keyframes swing{{0%,100%{{transform:rotate(3deg)}}50%{{transform:rotate(-3deg)}}}}"""
    return svg(w, h, body, css,
               f"Contribution skyline: {total} contributions in 12 months, one tower per week, longest streak {best} days")


def stats(user, repos, total):
    own = [r for r in repos if not r["fork"]]
    stars = sum(r["stargazers_count"] for r in own)
    langs = {}
    for r in own:
        if r["language"]:
            langs[r["language"]] = langs.get(r["language"], 0) + 1
    top_lang = max(langs, key=langs.get) if langs else "—"
    years = dt.date.today().year - int(user["created_at"][:4])
    tiles = [
        ("SHIPPED", str(len(own)), "original public repos"),
        ("STARS", str(stars), "across own repos"),
        ("MAIN MATERIAL", top_lang, f"in {langs.get(top_lang, 0)} repos"),
        ("ON SITE SINCE", user["created_at"][:4], f"{years} years building"),
    ]
    w, h, tw = 840, 132, 210
    body = paper(w, h, "t")
    for i, (k, v, note) in enumerate(tiles):
        x = i * tw
        if i:
            body += f'<line x1="{x}" y1="24" x2="{x}" y2="{h-24}" stroke="{INK}" stroke-opacity=".3" stroke-dasharray="3 4"/>'
        vw = len(v) * (30 * .6)
        d = .3 + i * .15
        body += f"""<g class="fade" style="animation-delay:{d:.2f}s">
<text x="{x+26}" y="42" font-size="9.5" class="dim" letter-spacing="2">{k}</text>
<text x="{x+26}" y="80" font-size="30" font-weight="700">{escape(v)}</text>
<path d="M{x+26} 90v8M{x+26+vw:.0f} 90v8M{x+26} 94H{x+26+vw:.0f}" stroke="{AMBER}" stroke-width=".9"/>
<text x="{x+26}" y="113" font-size="10" class="dim">{escape(note)}</text></g>"""
    return svg(w, h, body, "", f"{len(own)} repos shipped, {stars} stars, main language {top_lang}")


def title(text, sub):
    w, h = 840, 58
    body = f"""
<text x="34" y="34" font-size="11" class="dim" letter-spacing="3">{escape(text)}</text>
<text x="{w-34}" y="34" font-size="9.5" class="dim" text-anchor="end" letter-spacing="1">{escape(sub)}</text>
<line x1="34" y1="45" x2="{w-34}" y2="45" stroke="#7f9cc0" stroke-dasharray="2 4"/>"""
    css = "text{fill:#7f9cc0}.dim{fill:#7f9cc0}"
    return svg(w, h, body, css, text)


LANG_COLORS = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#3572A5",
               "Astro": "#ff5a03", "CSS": "#663399", "HTML": "#e34c26"}


def repo_card(r, n, today):
    w, h = 280, 168
    pushed_days = (today - dt.date.fromisoformat(r["pushed_at"][:10])).days
    active = pushed_days <= 45
    stamp = "ACTIVE" if active else "SHIPPED"
    color = AMBER if active else INK
    desc = wrap(r["description"] or "Work in progress.", 36, 3)
    lc = LANG_COLORS.get(r["language"] or "", INK_DIM)
    body = paper(w, h, f"r{n}") + f"""
<text x="22" y="34" font-size="9" class="dim" letter-spacing="2">PART P-{n:02d}</text>
<g transform="rotate(-6 {w-52} 30)" class="fade" style="animation-delay:1s">
 <rect x="{w-88}" y="18" width="70" height="22" rx="3" fill="none" stroke="{color}" stroke-width="1.3"/>
 <text x="{w-53}" y="33" font-size="10" font-weight="700" text-anchor="middle" letter-spacing="2" style="fill:{color}">{stamp}</text></g>
<text x="22" y="60" font-size="15" font-weight="700">{escape(r['name'])}</text>
""" + "".join(f'<text x="22" y="{84 + i*15}" font-size="10.5" class="dim">{escape(l)}</text>' for i, l in enumerate(desc)) + f"""
<line x1="22" y1="{h-38}" x2="{w-22}" y2="{h-38}" stroke="{INK}" stroke-opacity=".25"/>
<circle cx="27" cy="{h-21}" r="4.5" fill="{lc}"/>
<text x="38" y="{h-17}" font-size="10">{escape(r['language'] or '—')}</text>
<text x="128" y="{h-17}" font-size="10"><tspan class="amber">★</tspan> {r['stargazers_count']}</text>
<text x="{w-22}" y="{h-17}" font-size="10" class="dim" text-anchor="end">{ago(r['pushed_at'], today)}</text>"""
    return svg(w, h, body, "", f"{r['name']}: {r['description'] or ''}")


def bom():
    w, rh, top = 840, 34, 76
    h = top + rh * len(BOM) + 30
    body = paper(w, h, "b") + f"""
<text x="34" y="40" font-size="11" class="dim" letter-spacing="3">FIG. 04 — BILL OF MATERIALS</text>
<text x="{w-34}" y="40" font-size="9.5" class="dim" text-anchor="end" letter-spacing="1"><tspan class="amber">■</tspan> AI COMPONENTS</text>
<g font-size="9.5" class="dim"><text x="34" y="{top-8}" class="dim" letter-spacing="2">NO.</text>
<text x="86" y="{top-8}" class="dim" letter-spacing="2">ASSEMBLY</text>
<text x="250" y="{top-8}" class="dim" letter-spacing="2">PARTS</text></g>
<line x1="28" y1="{top}" x2="{w-28}" y2="{top}" stroke="{INK}" stroke-opacity=".7"/>"""
    for i, (asm, parts, ai) in enumerate(BOM):
        y = top + rh * i
        d = .4 + i * .12
        cls = ' class="amber"' if ai else ""
        body += f'<g class="row" style="animation-delay:{d:.2f}s">'
        if ai:
            body += f'<rect x="28" y="{y+1}" width="{w-56}" height="{rh-2}" fill="{AMBER}" fill-opacity=".08"/>'
            body += f'<rect x="28" y="{y+1}" width="3" height="{rh-2}" fill="{AMBER}"/>'
        body += (f'<text x="34" y="{y+21}" font-size="11" class="dim">{i+1:02d}</text>'
                 f'<text x="86" y="{y+21}" font-size="11" font-weight="700"{cls}>{escape(asm)}</text>'
                 f'<text x="250" y="{y+21}" font-size="12">{escape(parts)}</text>'
                 f'<line x1="28" y1="{y+rh}" x2="{w-28}" y2="{y+rh}" stroke="{INK}" stroke-opacity=".2"/></g>')
    css = """.row{animation:row .6s ease-out both}
@keyframes row{from{opacity:0;transform:translateX(-12px)}to{opacity:1;transform:none}}"""
    return svg(w, h, body, css, "Bill of materials: " + "; ".join(f"{a}: {p}" for a, p, _ in BOM))


def contact_card(i, key, label, handle):
    """One link tile; five sit side by side at 20% width each."""
    w, h = 168, 92
    handle = handle if len(handle) <= 24 else handle[:23] + "…"
    fs = 10.5 if len(handle) <= 20 else 9.2
    body = paper(w, h, f"c{key}") + f"""
<g class="fade" style="animation-delay:{.3 + i*.12:.2f}s">
<text x="18" y="32" font-size="9" class="dim" letter-spacing="2">C-{i+1:02d} · {label}</text>
<text x="18" y="56" font-size="{fs}" font-weight="700">{escape(handle)}</text>
<path d="M18 66H{w-30}" stroke="{AMBER}" stroke-width=".9" stroke-dasharray="3 3"/>
<text x="{w-18}" y="70" font-size="12" class="amber arrow" text-anchor="end">↗</text></g>"""
    css = """.arrow{animation:nudge 2.4s ease-in-out infinite}
@keyframes nudge{0%,100%{transform:none}50%{transform:translate(2px,-2px)}}"""
    return svg(w, h, body, css, f"{label}: {handle}")


# ---------------------------------------------------------------- main

def main():
    today = dt.date.today()
    cal, user, repos = fetch()
    OUT.mkdir(exist_ok=True)
    by_name = {r["name"]: r for r in repos}
    files = {
        "hero.svg": hero(today, cal["totalContributions"]),
        "skyline.svg": skyline(cal, today),
        "stats.svg": stats(user, repos, cal["totalContributions"]),
        "title-projects.svg": title("FIG. 03 — ON THE DRAFTING TABLE", "SHEET 03 / 05"),
        "bom.svg": bom(),
        "title-contact.svg": title("FIG. 05 — CONTACT POINTS", "SHEET 05 / 05"),
    }
    for i, (key, label, handle) in enumerate(CONTACTS):
        files[f"contact-{key}.svg"] = contact_card(i, key, label, handle)
    for n, name in enumerate(FEATURED, 1):
        if name in by_name:
            files[f"repo-{name}.svg"] = repo_card(by_name[name], n, today)
    for f, content in files.items():
        (OUT / f).write_text(content)
    print("wrote", ", ".join(files))


if __name__ == "__main__":
    main()
