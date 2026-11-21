#!/usr/bin/env python3
"""Generate the SVG cards used by README.md.

Run locally:      python scripts/update_cards.py
Live data (CI):   GH_USER=<username> GH_TOKEN=<token> python scripts/update_cards.py
Without GH_USER the cards are built from the FALLBACK numbers below.
Only the Python standard library is used.
"""
import json
import os
import urllib.request
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)
USER = os.environ.get("GH_USER", "").strip()
TOKEN = os.environ.get("GH_TOKEN", "").strip()

SANS = "'Segoe UI','Noto Sans',Ubuntu,Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
HEAT = ["#141a26", "#1d3a63", "#2563a8", "#3b82f6", "#7cb4ff"]
LANG_COLORS = {
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#4b8bbe",
    "Jupyter Notebook": "#f37626", "HTML": "#e34c26", "CSS": "#8b5cf6",
    "C++": "#f34b7d", "C": "#9aa4b2", "Java": "#b07219", "Shell": "#89e051",
    "Dart": "#00b4ab", "Go": "#00add8", "Rust": "#dea584", "Kotlin": "#a97bff",
}

# ---------------------------------------------------------------- data ------
def fallback():
    cells = {(0, 4): 1, (21, 2): 3, (34, 6): 2, (47, 6): 4, (48, 5): 6,
             (49, 3): 5, (49, 4): 3, (50, 3): 4, (50, 4): 3, (51, 2): 2,
             (51, 5): 3, (52, 1): 3}
    weeks = [[0] * 7 for _ in range(53)]
    for (w, d), n in cells.items():
        weeks[w][d] = n
    return {
        "stars": 1, "repos": 4, "followers": 1,
        "year_total": sum(cells.values()),
        "streak_now": 0, "streak_now_label": "No active streak",
        "streak_best": 3, "streak_best_label": "Best run",
        "weeks": weeks,
        "langs": [("TypeScript", 76), ("Jupyter Notebook", 15), ("Python", 7),
                  ("HTML", 1), ("CSS", 1)],
    }


def http(url, payload=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-cards"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def live():
    d = fallback()
    u = http(f"https://api.github.com/users/{USER}")
    d["repos"], d["followers"] = u["public_repos"], u["followers"]
    repos, page = [], 1
    while True:
        chunk = http(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"]]
    d["stars"] = sum(r["stargazers_count"] for r in own)
    bytes_by_lang = defaultdict(int)
    for r in own:
        for k, v in http(r["languages_url"]).items():
            bytes_by_lang[k] += v
    total = sum(bytes_by_lang.values()) or 1
    top = sorted(bytes_by_lang.items(), key=lambda kv: -kv[1])[:5]
    if top:
        d["langs"] = [(k, round(v * 100 / total)) for k, v in top]
    if TOKEN:
        q = ('query($u:String!){user(login:$u){contributionsCollection{contributionCalendar'
             '{totalContributions weeks{contributionDays{contributionCount date}}}}}}')
        cal = http("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}})
        cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        weeks = [[day["contributionCount"] for day in w["contributionDays"]] for w in cal["weeks"]]
        weeks = [w + [0] * (7 - len(w)) for w in weeks][-53:]
        days = [(date.fromisoformat(day["date"]), day["contributionCount"])
                for w in cal["weeks"] for day in w["contributionDays"]]
        d["weeks"], d["year_total"] = weeks, cal["totalContributions"]
        # streaks
        today = date.today()
        run, best, best_end, cur, cur_end = 0, 0, None, 0, None
        for dt, n in days:
            if n > 0:
                run += 1
                if run > best:
                    best, best_end = run, dt
            else:
                run = 0
        counts = dict(days)
        probe = today if counts.get(today, 0) > 0 else today - timedelta(days=1)
        while counts.get(probe, 0) > 0:
            cur += 1
            cur_end = cur_end or probe
            probe -= timedelta(days=1)
        d["streak_now"], d["streak_best"] = cur, best
        d["streak_now_label"] = f"Through {cur_end:%b %d}" if cur else "No active streak"
        d["streak_best_label"] = (f"{best_end - timedelta(days=best - 1):%b %d} – {best_end:%b %d}"
                                  if best else "Best run")
    return d


def get_data():
    if USER:
        try:
            return live()
        except Exception as exc:  # network / rate limit: keep the last good look
            print("live fetch failed, using fallback:", exc)
    return fallback()

# ------------------------------------------------------------ svg helpers ---
def frame(w, h, body, title, inner=True):
    panel = (f'<rect x="20" y="16" width="{w-40}" height="{h-32}" rx="14" fill="#0a1020" '
             f'fill-opacity=".72" stroke="url(#bd)" stroke-opacity=".55"/>') if inner else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
<defs>
<linearGradient id="bd" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3b82f6"/><stop offset=".55" stop-color="#22d3ee" stop-opacity=".45"/><stop offset="1" stop-color="#a855f7"/></linearGradient>
<radialGradient id="g1" cx=".14" cy=".02" r=".55"><stop offset="0" stop-color="#3b82f6" stop-opacity=".5"/><stop offset="1" stop-color="#3b82f6" stop-opacity="0"/></radialGradient>
<radialGradient id="g2" cx=".72" cy=".05" r=".5"><stop offset="0" stop-color="#22c55e" stop-opacity=".3"/><stop offset="1" stop-color="#22c55e" stop-opacity="0"/></radialGradient>
<radialGradient id="g3" cx=".6" cy="1.02" r=".55"><stop offset="0" stop-color="#a855f7" stop-opacity=".45"/><stop offset="1" stop-color="#a855f7" stop-opacity="0"/></radialGradient>
<clipPath id="cp"><rect width="{w}" height="{h}" rx="18"/></clipPath>
</defs>
<rect width="{w}" height="{h}" rx="18" fill="#070b14"/>
<g clip-path="url(#cp)"><rect width="{w}" height="{h}" fill="url(#g1)"/><rect width="{w}" height="{h}" fill="url(#g2)"/><rect width="{w}" height="{h}" fill="url(#g3)"/></g>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="18" fill="none" stroke="url(#bd)" stroke-opacity=".6"/>
{panel}
{body}
</svg>'''


def text(x, y, s, size=12, fill="#e6edf7", weight=400, anchor="start", font=SANS, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}" {extra}>{escape(str(s))}</text>')


def level(n, mx):
    if n <= 0:
        return 0
    return min(4, 1 + int(3 * (n - 1) / max(mx - 1, 1) + 0.5)) if mx > 1 else 3


def heat_cells(weeks, x0, y0, step, size, pulse=True):
    mx = max((n for w in weeks for n in w), default=0)
    out = []
    for wi, w in enumerate(weeks):
        for di, n in enumerate(w):
            lv = level(n, mx)
            x, y = x0 + wi * step, y0 + di * step
            anim = ""
            if lv and pulse:
                anim = (f'<animate attributeName="opacity" values="1;.55;1" dur="{3 + (wi + di) % 3}s" '
                        f'repeatCount="indefinite"/>')
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="2" fill="{HEAT[lv]}">{anim}</rect>'
                       if anim else f'<rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="2" fill="{HEAT[lv]}"/>')
    return "".join(out)

# ------------------------------------------------------------------ cards ---
def card_signal(d):
    tiles = [("Stars", d["stars"], "#60a5fa", 10), ("Contributions", d["year_total"], "#22d3ee", 100),
             ("Repos", d["repos"], "#a78bfa", 10), ("Followers", d["followers"], "#4ade80", 10)]
    b = text(36, 46, "Profile Signal", 17, "#f1f5f9", 700)
    b += text(36, 62, "Live GitHub numbers, refreshed daily", 10, "#7d8da6")
    for i, (lab, val, col, tgt) in enumerate(tiles):
        x = 36 + i * 94
        frac = max(0.06, min(1, val / tgt))
        b += (f'<rect x="{x}" y="76" width="86" height="58" rx="10" fill="#0d1526" stroke="{col}" stroke-opacity=".35"/>'
              + text(x + 10, 93, lab, 9.5, "#8fa0ba") + text(x + 10, 115, val, 20, col, 700)
              + f'<rect x="{x+10}" y="123" width="66" height="3.5" rx="2" fill="#1b2538"/>'
              + f'<rect x="{x+10}" y="123" width="{66*frac:.1f}" height="3.5" rx="2" fill="{col}">'
              + f'<animate attributeName="width" from="0" to="{66*frac:.1f}" dur="1.1s" fill="freeze"/></rect>')
    return frame(430, 150, b, "Profile signal")


def card_streak(d):
    b = ""
    for x in (150, 280):
        b += f'<line x1="{x}" y1="44" x2="{x}" y2="120" stroke="#3b82f6" stroke-opacity=".35"/>'
    b += (text(80, 74, d["year_total"], 28, "#c084fc", 700, "middle")
          + text(80, 96, "Contributions", 11, "#a8b8d0", 400, "middle")
          + text(80, 112, "Last 12 months", 9.5, "#5eead4", 400, "middle"))
    r = 28; circ = 2 * 3.14159 * r
    frac = min(1, d["streak_now"] / max(d["streak_best"], 1)) if d["streak_now"] else 0
    b += (f'<circle cx="215" cy="64" r="{r}" fill="none" stroke="#2a1d4a" stroke-width="4"/>'
          f'<circle cx="215" cy="64" r="{r}" fill="none" stroke="#c084fc" stroke-width="4" stroke-linecap="round" '
          f'stroke-dasharray="{circ*frac:.1f} {circ:.1f}" transform="rotate(-90 215 64)"/>'
          f'<path d="M215 31c5 5 7 9 3 13-1-3-3-4-3-4s-4 3-3 6c-4-4-2-10 3-15z" fill="#c084fc"/>'
          + text(215, 72, d["streak_now"], 22, "#fde68a", 700, "middle")
          + text(215, 112, "Current streak", 11, "#fde68a", 600, "middle")
          + text(215, 126, d["streak_now_label"], 9.5, "#8fa0ba", 400, "middle"))
    b += (text(350, 74, d["streak_best"], 28, "#c084fc", 700, "middle")
          + text(350, 96, "Longest streak", 11, "#a8b8d0", 400, "middle")
          + text(350, 112, d["streak_best_label"], 9.5, "#5eead4", 400, "middle"))
    return frame(430, 150, b, "Contribution streaks")


def card_languages(d):
    b = text(40, 62, "Language Stack", 24, "#f1f5f9", 700)
    b += text(40, 84, "Repository-weighted technologies", 12, "#7d8da6", 600)
    b += text(660, 60, "> stack.scan", 13, "#60a5fa", 700, "end", MONO)
    for i, (name, pct) in enumerate(d["langs"][:5]):
        y = 124 + i * 27
        col = LANG_COLORS.get(name, "#8b949e")
        w = max(6, 390 * pct / 100)
        b += (f'<circle cx="46" cy="{y-4}" r="5" fill="{col}"/>'
              + text(62, y, name, 13, "#f1f5f9", 700)
              + text(250, y, f"{pct}%", 12, col, 700, "end")
              + f'<rect x="270" y="{y-9}" width="390" height="9" rx="4.5" fill="#1a2231"/>'
              + f'<rect x="270" y="{y-9}" width="{w:.1f}" height="9" rx="4.5" fill="{col}">'
              + f'<animate attributeName="width" from="0" to="{w:.1f}" dur="1.2s" begin="{i*0.12:.2f}s" fill="freeze"/></rect>')
    return frame(700, 266, b, "Language stack")


def card_highlights(d):
    items = [("Open Source", f"{d['repos']} public {'repository' if d['repos']==1 else 'repositories'}", "#3b82f6"),
             ("Impact", f"{d['stars']} {'star' if d['stars']==1 else 'stars'} earned", "#22c55e"),
             ("Community", f"{d['followers']} {'follower' if d['followers']==1 else 'followers'}", "#a855f7")]
    b = text(40, 50, "Highlights", 13, "#8fa0ba", 700, extra='letter-spacing="1.5"')
    cw = (620 - 28) / 3
    for i, (t, s, col) in enumerate(items):
        x = 40 + i * (cw + 14)
        b += (f'<rect x="{x:.1f}" y="66" width="{cw:.1f}" height="64" rx="12" fill="#0d1526" stroke="{col}" stroke-opacity=".4"/>'
              f'<rect x="{x:.1f}" y="76" width="4" height="44" rx="2" fill="{col}"/>'
              + text(x + 22, 94, t, 15, "#f1f5f9", 700) + text(x + 22, 114, s, 12, "#8fa0ba"))
    return frame(700, 150, b, "Highlights")


def legend(x, y):
    s = text(x, y + 9, "Less", 10, "#7d8da6", anchor="end")
    for i, c in enumerate(HEAT):
        s += f'<rect x="{x+8+i*14}" y="{y}" width="10" height="10" rx="2" fill="{c}"/>'
    return s + text(x + 8 + 5 * 14 + 4, y + 9, "More", 10, "#7d8da6")


def card_activity(d):
    b = text(40, 62, "Contribution Activity", 22, "#f1f5f9", 700)
    b += text(40, 82, f"{d['year_total']} contributions in the last year", 12, "#7d8da6", 600)
    b += legend(560, 52)
    b += heat_cells(d["weeks"], 40, 104, 11.6, 9.2)
    return frame(700, 214, b, "Contribution activity")


def card_snake(d):
    x0, y0, step, size = 40, 112, 11.6, 9.2
    weeks = d["weeks"]
    pts = []
    for wi in range(len(weeks)):
        cx = x0 + wi * step + size / 2
        ys = [y0 + r * step + size / 2 for r in range(7)]
        ys = ys if wi % 2 == 0 else ys[::-1]
        pts += [(cx, ys[0]), (cx, ys[-1])]
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    b = text(40, 52, "Snake trail", 12, "#60a5fa", 700, extra='letter-spacing="2"')
    b += text(40, 78, f"{d['year_total']} contributions, one continuous run", 20, "#f1f5f9", 700)
    b += ('<circle cx="632" cy="48" r="3.5" fill="#22d3ee"><animate attributeName="opacity" values="1;.2;1" dur="1.6s" repeatCount="indefinite"/></circle>'
          + text(642, 52, "Live", 11, "#e6edf7", 700))
    b += heat_cells(weeks, x0, y0, step, size, pulse=False)
    b += f'<path id="route" d="{path}" fill="none" stroke="none"/>'
    dur = 26
    for i, (r, op) in enumerate([(2.2, .25), (2.8, .38), (3.4, .55), (4.0, .75)]):
        b += (f'<circle r="{r}" fill="#9cc7ff" opacity="{op}"><animateMotion dur="{dur}s" repeatCount="indefinite" '
              f'begin="{(4-i)*0.1:.1f}s"><mpath xlink:href="#route"/></animateMotion></circle>')
    b += (f'<circle r="5.5" fill="#eaf3ff"><animateMotion dur="{dur}s" repeatCount="indefinite"><mpath xlink:href="#route"/></animateMotion></circle>')
    return frame(700, 214, b, "Contribution snake")


def card_banner():
    W, H = 860, 380
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Animated night desk scene">']
    s.append('''<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a1424"/><stop offset="1" stop-color="#0b1b2c"/></linearGradient>
<linearGradient id="slat" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8fe3d2" stop-opacity=".75"/><stop offset="1" stop-color="#8fe3d2" stop-opacity=".05"/></linearGradient>
<radialGradient id="scr" cx=".5" cy=".4" r=".8"><stop offset="0" stop-color="#2b6bff"/><stop offset="1" stop-color="#0c2a78"/></radialGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#3b82f6" stop-opacity=".45"/><stop offset="1" stop-color="#3b82f6" stop-opacity="0"/></radialGradient>
<clipPath id="r"><rect width="860" height="380" rx="16"/></clipPath></defs>
<g clip-path="url(#r)">
<rect width="860" height="380" fill="url(#bg)"/>''')
    for i in range(11):  # window blinds
        s.append(f'<rect x="18" y="{22+i*26}" width="210" height="13" rx="2" fill="url(#slat)"/>')
    s.append('<rect x="18" y="22" width="210" height="272" fill="none" stroke="#1d3347" stroke-width="3"/>')
    # pinboard and notes
    s.append('<rect x="318" y="36" width="190" height="112" rx="6" fill="#10202f" stroke="#1d3347" stroke-width="2"/>')
    for (x, y, c) in [(332, 48, "#d7dde8"), (372, 52, "#e8d98a"), (418, 46, "#c9d8e8"), (460, 54, "#e8b5b5"), (340, 96, "#bfe3c8"), (392, 98, "#d7dde8"), (446, 94, "#e8d98a")]:
        s.append(f'<rect x="{x}" y="{y}" width="34" height="34" rx="2" fill="{c}" opacity=".78"/>')
        s.append(f'<rect x="{x+6}" y="{y+9}" width="20" height="2" fill="#2a3a4d" opacity=".6"/><rect x="{x+6}" y="{y+16}" width="14" height="2" fill="#2a3a4d" opacity=".6"/>')
    # clock
    s.append('<circle cx="580" cy="82" r="30" fill="#0f1c2a" stroke="#2a4058" stroke-width="3"/>')
    s.append('<line x1="580" y1="82" x2="580" y2="62" stroke="#9fb4cc" stroke-width="2.5" stroke-linecap="round"><animateTransform attributeName="transform" type="rotate" from="0 580 82" to="360 580 82" dur="720s" repeatCount="indefinite"/></line>')
    s.append('<line x1="580" y1="82" x2="598" y2="82" stroke="#e6edf7" stroke-width="2" stroke-linecap="round"><animateTransform attributeName="transform" type="rotate" from="0 580 82" to="360 580 82" dur="60s" repeatCount="indefinite"/></line>')
    # wall shelf with plant
    s.append('<rect x="690" y="58" width="130" height="86" rx="4" fill="#0d1a28" stroke="#1d3347" stroke-width="2"/>')
    for i in range(6):
        s.append(f'<rect x="{702+i*18}" y="{116-(i%3)*12}" width="10" height="{20+(i%3)*12}" fill="#25445f" opacity=".8"/>')
    # desk
    s.append('<ellipse cx="480" cy="300" rx="260" ry="50" fill="url(#glow)"/>')
    s.append('<rect y="292" width="860" height="10" fill="#17283a"/><rect y="302" width="860" height="80" fill="#0d1723"/>')
    s.append('<rect x="60" y="312" width="130" height="60" rx="4" fill="#111e2c" stroke="#1d3347"/><rect x="76" y="326" width="98" height="6" rx="2" fill="#2a4058"/>')
    # chair + person
    s.append('<rect x="130" y="176" width="96" height="150" rx="22" fill="#141f2d" stroke="#1f3144" stroke-width="2"/>')
    s.append('<rect x="218" y="220" width="88" height="86" rx="30" fill="#b3261e"/>')
    s.append('<path d="M232 232c10 20 18 40 18 62" stroke="#7f1a15" stroke-width="3" fill="none"/>')
    s.append('<circle cx="262" cy="196" r="22" fill="#2b1b17"/><path d="M240 192c4-16 36-18 44 0-10-6-30-6-44 0z" fill="#0f172a"/>')
    s.append('<line x1="292" y1="246" x2="352" y2="284" stroke="#b3261e" stroke-width="18" stroke-linecap="round"/>')
    # keyboard
    s.append('<rect x="318" y="284" width="130" height="9" rx="3" fill="#22344a"/>')
    # monitor
    s.append('<rect x="388" y="150" width="224" height="130" rx="9" fill="#111b28" stroke="#2a4058" stroke-width="2"/>')
    s.append('<rect x="400" y="162" width="200" height="104" rx="4" fill="url(#scr)"/>')
    widths = [92, 138, 74, 118, 160, 64]
    for i, w in enumerate(widths):
        y = 174 + i * 14
        s.append(f'<rect x="412" y="{y}" width="{w}" height="5" rx="2.5" fill="#cfe2ff" opacity=".9">'
                 f'<animate attributeName="width" values="0;{w};{w};0" keyTimes="0;.35;.85;1" dur="9s" begin="{i*0.6:.1f}s" repeatCount="indefinite"/></rect>')
    s.append('<rect x="412" y="256" width="7" height="3" fill="#ffffff"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>')
    s.append('<rect x="490" y="280" width="28" height="12" fill="#18273a"/><rect x="468" y="290" width="72" height="5" rx="2" fill="#22344a"/>')
    # tower
    s.append('<rect x="650" y="170" width="76" height="124" rx="7" fill="#101b28" stroke="#25384d" stroke-width="2"/>')
    for i in range(3):
        s.append(f'<rect x="662" y="{186+i*18}" width="52" height="8" rx="2" fill="#1a2a3d"/>')
    s.append('<circle cx="714" cy="276" r="3" fill="#34d399"><animate attributeName="opacity" values="1;.25;1" dur="1.4s" repeatCount="indefinite"/></circle>')
    # mug + steam
    s.append('<rect x="620" y="268" width="22" height="24" rx="4" fill="#7a4b2e"/><path d="M642 273h3a4 4 0 0 1 0 10h-3" fill="none" stroke="#7a4b2e" stroke-width="3"/>')
    for i, x in enumerate((626, 632, 638)):
        s.append(f'<path d="M{x} 260c-4-6 4-10 0-16" stroke="#9fb4cc" stroke-width="2" fill="none" stroke-linecap="round" opacity=".5"><animate attributeName="opacity" values="0;.55;0" dur="3s" begin="{i*0.7:.1f}s" repeatCount="indefinite"/></path>')
    # floating motes
    for i, (x, y) in enumerate([(120, 60), (270, 40), (640, 30), (800, 200), (60, 250), (560, 330)]):
        s.append(f'<circle cx="{x}" cy="{y}" r="1.8" fill="#9cc7ff" opacity=".6"><animate attributeName="cy" values="{y};{y-14};{y}" dur="{5+i}s" repeatCount="indefinite"/><animate attributeName="opacity" values=".2;.8;.2" dur="{5+i}s" repeatCount="indefinite"/></circle>')
    s.append(text(26, 360, "// building things that think, see and sense", 13, "#4f8cff", 400, font=MONO))
    s.append('</g><rect x=".5" y=".5" width="859" height="379" rx="16" fill="none" stroke="#1d3347"/></svg>')
    return "".join(s)


def main():
    d = get_data()
    files = {
        "banner.svg": card_banner(), "profile-signal.svg": card_signal(d),
        "streak.svg": card_streak(d), "language-stack.svg": card_languages(d),
        "highlights.svg": card_highlights(d), "contribution-activity.svg": card_activity(d),
        "snake-trail.svg": card_snake(d),
    }
    for name, svg in files.items():
        (OUT / name).write_text(svg, encoding="utf-8")
    print("wrote", ", ".join(files))


if __name__ == "__main__":
    main()
