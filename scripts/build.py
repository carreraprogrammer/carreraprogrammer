"""Draws the profile SVGs. Standard library only, no third-party card services.

python scripts/build.py          redraw from assets/stats.json
python scripts/build.py --fetch  refresh stats.json from the GitHub API first (needs GITHUB_TOKEN)
"""
import base64, datetime as dt, json, os, re, sys, urllib.request
from pathlib import Path

LOGIN = "carreraprogrammer"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
INK, DEEP, PAPER, MUTED, RED = "#1C1D20", "#141517", "#EFEFEE", "#999D9E", "#D84A47"


def gql(query):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]


def fetch():
    today = dt.date.today()
    cal = "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}"
    years = " ".join(
        f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z"){{{cal}}}'
        for y in range(2022, today.year + 1)
    )
    data = gql(
        f'{{user(login:"{LOGIN}"){{{years} last:contributionsCollection{{contributionCalendar{{totalContributions}}}}}}'
        f' prs:search(query:"author:{LOGIN} is:pr is:merged is:public",type:ISSUE){{issueCount}}}}'
    )
    user = data["user"]
    days, total = {}, 0
    for key, col in user.items():
        if key == "last":
            continue
        total += col["contributionCalendar"]["totalContributions"]
        for week in col["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
    best = run = 0
    for date in sorted(days):
        run = run + 1 if days[date] else 0
        best = max(best, run)
    stats = {
        "total": total,
        "last_year": user["last"]["contributionCalendar"]["totalContributions"],
        "merged_prs": data["prs"]["issueCount"],
        "longest_streak": best,
        "updated": today.isoformat(),
    }
    if not stats["total"] or not stats["last_year"]:
        raise RuntimeError("GitHub returned empty stats, keeping the previous file")
    (ASSETS / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")


def font(name, file, weight=400):
    b64 = base64.b64encode((ASSETS / "fonts" / file).read_bytes()).decode()
    return f"@font-face{{font-family:{name};font-weight:{weight};src:url(data:font/woff2;base64,{b64}) format('woff2')}}"


FONTS = font("P", "poppins-regular.woff2") + font("P", "poppins-bold.woff2", 700) + font("J", "jetbrains-mono.woff2")


def svg(name, w, h, title, body, css=""):
    (ASSETS / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">'
        f"<title>{title}</title><style>{FONTS}text{{font-family:P,sans-serif}}.m{{font-family:J,monospace}}{css}"
        f"@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>\n"
    )


# Same motion as the logo on carrera-portfolio.vercel.app, where the tilted mark straightens into "cp".
LOGO_MOVES = {
    "c-logo-svg": "rotate(-55deg) translateY(100px) translateX(300px)",
    "p-logo-svg": "rotate(-38deg) translateY(-180px) translateX(340px)",
    "p-logo-svg-2": "rotate(-45deg) translateY(-300px) translateX(500px)",
}


def hero():
    raw = (ASSETS / "logo.svg").read_text()
    logo = re.search(r"<g fill=.*</g>", raw, re.S).group(0)
    css = ""
    for name, move in LOGO_MOVES.items():
        css += (
            f"#{name}{{transform-origin:50% 50%;transform:{move};animation:{name} 9s ease-in-out infinite}}"
            f"@keyframes {name}{{0%,14%{{transform:none}}27%,84%{{transform:{move}}}97%,100%{{transform:none}}}}"
        )
    svg("hero.svg", 1200, 420, "Daniel Carrera, AI Agentic Engineer", f"""
<rect width="1200" height="420" fill="{INK}"/>
<svg x="768" y="38" width="340" height="340" viewBox="0 0 750 750" overflow="visible">{logo}</svg>
<text x="64" y="86" class="m" font-size="26" fill="{RED}">AI AGENTIC ENGINEER</text>
<text x="58" y="212" font-size="132" font-weight="700" fill="{PAPER}" letter-spacing="-5">DANIEL</text>
<text x="58" y="326" font-size="132" font-weight="700" fill="none" stroke="{MUTED}" stroke-width="1.6" letter-spacing="-5">CARRERA</text>
<text x="64" y="380" font-size="26" fill="{MUTED}">LLM agents in production, on 5 years of full-stack work</text>
<rect y="412" width="1200" height="8" fill="{RED}"/>""", css)


def stats():
    s = json.loads((ASSETS / "stats.json").read_text())
    cells = [
        (f"{s['total']:,}", "contributions", "since July 2022"),
        (f"{s['last_year']:,}", "contributions", "in the last 12 months"),
        (f"{s['merged_prs']:,}", "pull requests", "merged in public repos"),
        (f"{s['longest_streak']}", "days in a row", "longest streak"),
    ]
    body = f'<rect width="1200" height="250" fill="{INK}"/>'
    for i, (n, a, b) in enumerate(cells):
        x = 64 + i * 284
        if i:
            body += f'<rect x="{x-32}" y="56" width="1" height="138" fill="{MUTED}" opacity=".35"/>'
        body += (
            f'<text x="{x}" y="118" font-size="68" font-weight="700" letter-spacing="-2" fill="{RED if i == 1 else PAPER}">{n}</text>'
            f'<text x="{x}" y="160" font-size="24" fill="{PAPER}">{a}</text>'
            f'<text x="{x}" y="192" font-size="20" fill="{MUTED}">{b}</text>'
        )
    svg("stats.svg", 1200, 250, "; ".join(f"{n} {a} {b}" for n, a, b in cells), body)


def flow():
    steps = [("Spec", "I define the", "outcome", 1), ("Plan", "lead agent", "splits the work", 0),
             ("Build", "tests first,", "then code", 0), ("Verify", "a second agent", "checks it", 0),
             ("Decide", "I judge the", "result", 1)]
    body = f'<rect width="1200" height="290" fill="{INK}"/><rect x="120" y="99" width="960" height="2" fill="{MUTED}" opacity=".5"/>'
    body += f'<circle class="dot" cx="120" cy="100" r="7" fill="{PAPER}"/>'
    for i, (t, a, b, me) in enumerate(steps):
        x = 120 + i * 240
        body += (
            f'<circle cx="{x}" cy="100" r="24" fill="{RED if me else INK}" stroke="{RED if me else MUTED}" stroke-width="2"/>'
            f'<text x="{x}" y="108" class="m" font-size="22" text-anchor="middle" fill="{PAPER}">{i+1}</text>'
            f'<text x="{x}" y="172" font-size="32" font-weight="700" text-anchor="middle" fill="{PAPER}">{t}</text>'
            f'<text x="{x}" y="208" font-size="22" text-anchor="middle" fill="{MUTED}">{a}</text>'
            f'<text x="{x}" y="236" font-size="22" text-anchor="middle" fill="{MUTED}">{b}</text>'
        )
    body += f'<text x="1136" y="44" class="m" font-size="20" text-anchor="end" fill="{RED}">red = me, the rest = agents</text>'
    svg("flow.svg", 1200, 290, "How I work. I write the spec, agents plan, build and verify, I judge the result", body,
        ".dot{animation:go 7s ease-in-out infinite}@keyframes go{to{transform:translateX(960px)}}")


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    hero(); stats(); flow()
