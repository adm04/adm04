"""Draws the four animated charts in the activity section. Every chart builds up, holds, then loops."""
import base64, collections, datetime, json, math, os, pathlib, urllib.request
from contribution_matrix import ROOT, USER, fetch

HERE = pathlib.Path(__file__).resolve().parent
LABELS = json.loads((HERE / "labels.json").read_text())
FONT = base64.b64encode((HERE / "dots.woff2").read_bytes()).decode()
RED, WHITE, GRAY, PINK, DIM = "#FF2B36", "#FFFFFF", "#9A9A9A", "#FF9A9F", "#5A5A5A"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
LOOP = 8  # seconds
STYLE = f"""@font-face{{font-family:Dots;src:url(data:font/woff2;base64,{FONT}) format('woff2')}}
text{{font-family:Dots;font-weight:900}}
@keyframes growx{{0%{{transform:scaleX(0)}}14%,93%{{transform:none}}100%{{transform:scaleX(0)}}}}
@keyframes growy{{0%{{transform:scaleY(0)}}9%{{transform:scaleY(1.12)}}13%,93%{{transform:none}}100%{{transform:scaleY(0)}}}}
@keyframes arc{{0%{{stroke-dasharray:0 100}}18%,93%{{stroke-dasharray:var(--p) 100}}100%{{stroke-dasharray:0 100}}}}
@keyframes draw{{0%{{stroke-dashoffset:100}}40%,100%{{stroke-dashoffset:0}}}}
@keyframes hold{{0%{{opacity:0}}6%,93%{{opacity:1}}100%{{opacity:0}}}}
@keyframes area{{0%,20%{{opacity:0}}50%,93%{{opacity:1}}100%{{opacity:0}}}}
@keyframes pop{{0%{{transform:scale(0)}}4%{{transform:scale(1.9)}}8%,100%{{transform:none}}}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
@keyframes blink{{50%{{opacity:.35}}}}
.x{{transform-box:fill-box;transform-origin:left;animation:growx {LOOP}s cubic-bezier(.3,.7,.3,1) infinite both}}
.y{{transform-box:fill-box;transform-origin:bottom;animation:growy {LOOP}s ease-out infinite both}}
.a{{animation:arc {LOOP}s ease-out infinite both}}
.l{{stroke-dasharray:100;animation:draw {LOOP}s linear infinite}}
.h{{animation:hold {LOOP}s linear infinite both}}
.f{{animation:area {LOOP}s linear infinite both}}
.p{{transform-box:fill-box;transform-origin:center;animation:pop {LOOP}s ease-out infinite both}}
.b{{animation:blink 1.6s ease-in-out infinite}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.m{{display:none}}}}"""


def api(path, body=None):
    req = urllib.request.Request("https://api.github.com/" + path, body and json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "activity-cards"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def word(text, x, y, size=13, fill="#b5b5b5"):
    if text not in LABELS:  # a language we have no outline for
        return dot(text, x, y, size + 1, fill)
    return f'<path transform="translate({x} {y}) scale({size / 13:.3f})" fill="{fill}" d="{LABELS[text]["d"]}"/>'


def dot(text, x, y, size, fill=WHITE, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{text}</text>'


def card(name, w, h, body):
    (ROOT / f"assets/{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w * 2}" height="{h * 2}"><style>{STYLE}</style>'
        f'<defs><pattern id="grid" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="7" cy="7" r=".9" fill="#1e1e1e"/></pattern>'
        f'<linearGradient id="fade" x2="0" y2="1"><stop stop-color="{RED}" stop-opacity=".45"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="scan"><stop stop-color="{RED}" stop-opacity="0"/><stop offset="1" stop-color="{RED}" stop-opacity=".35"/></linearGradient>'
        f'<clipPath id="card"><rect width="{w}" height="{h}" rx="16"/></clipPath></defs>'
        f'<g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="#0a0a0a"/><rect width="{w}" height="{h}" fill="url(#grid)"/>{body}</g>'
        f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="15.25" fill="none" stroke="#262626" stroke-width="1.5"/></svg>\n',
        encoding="utf-8", newline="\n")


def overview(c):
    rows = [("Private work", c["restrictedContributionsCount"], RED), ("Commits", c["totalCommitContributions"], WHITE),
            ("New repos", c["totalRepositoryContributions"], GRAY), ("Pull requests", c["totalPullRequestContributions"], PINK)]
    total, top = sum(r[1] for r in rows) or 1, max(r[1] for r in rows) or 1
    out = dot("Activity overview", 30, 50, 27) + word("Where the last 12 months went", 31, 74, 13, "#8f8f8f")
    for i, (name, n, color) in enumerate(rows):
        y, delay = 116 + i * 35, f'style="animation-delay:{i * 0.18:.2f}s"'
        out += (f'<circle class="b" cx="36" cy="{y - 5}" r="4.5" fill="{color}" {delay}/>' + word(name, 50, y, 14, "#d5d5d5")
                + f'<rect x="162" y="{y - 10}" width="190" height="10" rx="5" fill="#1c1c1c"/>'
                f'<rect class="x" {delay} x="162" y="{y - 10}" width="{max(10, n / top * 190):.1f}" height="10" rx="5" fill="{color}"/>'
                f'<g class="h" {delay}>{dot(f"{n:,}", 366, y + 1, 18, color)}</g>')
    cx, cy = 610, 130
    out += (f'<g class="m" transform="translate({cx} {cy})"><path d="M0 0L0 -112A112 112 0 0 1 97 -56Z" fill="url(#scan)">'
            f'<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="4s" repeatCount="indefinite"/></path></g>')
    for i, (_, n, color) in enumerate(rows):
        r = 100 - i * 21
        out += (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#1c1c1c" stroke-width="12"/>'
                f'<circle class="a" style="--p:{max(1.2, n / total * 100):.1f};animation-delay:{i * 0.18:.2f}s" pathLength="100" cx="{cx}" cy="{cy}" r="{r}" fill="none" '
                f'stroke="{color}" stroke-width="12" stroke-linecap="round" stroke-dasharray="{max(1.2, n / total * 100):.1f} 100" transform="rotate(-90 {cx} {cy})"/>')
    card("arka-activity-overview", 800, 260, out)


def languages(repos):
    sizes = collections.Counter()
    for repo in repos:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] += e["size"]
    total = sum(sizes.values()) or 1
    rows = [(k, v / total * 100) for k, v in sizes.most_common(4)]
    rows.append(("Other", max(0, 100 - sum(p for _, p in rows))))
    out, start = dot("Top languages", 20, 36, 21) + word("Share of code in public repos", 20, 54, 11, "#8f8f8f"), 0
    ring = ""
    for i, ((name, pct), color) in enumerate(zip(rows, (RED, WHITE, GRAY, PINK, DIM))):
        y, delay = 86 + i * 27, f"animation-delay:{i * 0.22:.2f}s"
        out += (f'<rect class="b" style="{delay}" x="20" y="{y - 9}" width="10" height="10" rx="3" fill="{color}"/>' + word(name, 38, y, 12, "#d5d5d5")
                + f'<g class="h" style="{delay}">{dot(f"{pct:.0f}%", 184, y + 1, 17, WHITE, "end")}</g>'
                f'<rect class="x" style="{delay}" x="38" y="{y + 6}" width="{max(3, pct / 100 * 146 / (rows[0][1] / 100 or 1)):.1f}" height="3" rx="1.5" fill="{color}"/>')
        part = max(0.5, pct - 1.2)
        ring += (f'<circle class="a" style="--p:{part:.1f};{delay}" pathLength="100" r="52" fill="none" stroke="{color}" stroke-width="20" '
                 f'stroke-dasharray="{part:.1f} 100" transform="rotate({start * 3.6 - 90:.1f})"/>')
        start += pct
    out += (f'<g transform="translate(286 130)"><circle r="52" fill="none" stroke="#1c1c1c" stroke-width="20"/><g>{ring}'
            f'<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="24s" repeatCount="indefinite"/></g>'
            f'{dot(len(sizes), 0, 10, 30, WHITE, "middle")}</g>')
    card("arka-languages", 380, 220, out)


def hours(stamps):
    count = collections.Counter(datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(IST).hour for s in stamps)
    top = max(count.values(), default=1)
    peaks = {h for h, _ in count.most_common(2)}
    best = count.most_common(1)[0][0] if count else 0
    out = dot("Productive hours", 20, 36, 21) + word("Commits by hour, Kolkata time", 20, 54, 11, "#8f8f8f")
    for h in range(24):
        height = max(3, count[h] / top * 92)
        color = RED if h in peaks else WHITE if count[h] > top * 0.6 else "#6f6f6f" if count[h] > top * 0.15 else "#3a3a3a"
        bar = f'<rect class="y" style="animation-delay:{h * 0.045:.3f}s" x="{21 + h * 14.2:.1f}" y="{166 - height:.1f}" width="10" height="{height:.1f}" rx="3" fill="{color}"/>'
        out += f'<g class="b">{bar}</g>' if h in peaks else bar
    for h in (0, 6, 12, 18, 23):
        out += dot(f"{h:02d}", round(26 + h * 14.2, 1), 183, 12, "#a5a5a5", "middle")
    out += (f'<g class="m"><rect x="-46" y="66" width="46" height="100" fill="url(#scan)"><animate attributeName="x" values="-46;380" dur="4s" repeatCount="indefinite"/></rect></g>'
            + word("Busiest hour", 20, 207, 12, "#b5b5b5") + dot(f"{best:02d}:00 - {(best + 1) % 24:02d}:00", 102, 208, 16, RED))
    card("arka-productive-time", 380, 220, out)


def graph(days):
    days = days[-31:]
    values = [d["contributionCount"] for d in days]
    step = next(s for s in (1, 2, 5, 10, 20, 50, 100, 500) if s * 4 >= max(values))
    pts = [(58 + i * 712 / (len(days) - 1), 236 - v / (step * 4) * 150) for i, v in enumerate(values)]
    out = dot("Last 31 days", 30, 46, 27) + word("Contributions per day", 31, 68, 13, "#8f8f8f") + dot(f"{sum(values):,}", 770, 50, 32, RED, "end")
    for i in range(5):
        y = 236 - i * 37.5
        out += f'<path d="M58 {y}H770" stroke="#232323" stroke-dasharray="2 5"/>' + dot(step * i, 46, y + 4, 13, "#a5a5a5", "end")
    line = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        mid = (x1 + x2) / 2
        line += f"C{mid:.1f} {y1:.1f} {mid:.1f} {y2:.1f} {x2:.1f} {y2:.1f}"
    out += (f'<path class="f" d="{line}L770 236L58 236Z" fill="url(#fade)"/>'
            f'<g class="h"><path class="l" pathLength="100" d="{line}" fill="none" stroke="{RED}" stroke-width="3" stroke-linecap="round"/></g>')
    length = [0]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        length.append(length[-1] + math.hypot(x2 - x1, y2 - y1))
    for i, (x, y) in enumerate(pts):  # each point pops as the line reaches it
        delay = length[i] / length[-1] * LOOP * 0.4
        out += f'<g class="p" style="animation-delay:{delay:.2f}s"><circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="#fff"/></g>'
        if i % 3 == 0:
            out += dot(int(days[i]["date"][8:]), round(x, 1), 257, 13, "#a5a5a5", "middle")
    out += (f'<g class="m"><circle r="13" fill="{RED}" opacity=".3"/><circle r="6" fill="{RED}"/><animateMotion dur="{LOOP}s" repeatCount="indefinite" '
            f'calcMode="linear" keyTimes="0;0.4;1" keyPoints="0;1;1" path="{line}"/></g>')
    card("activity-graph", 800, 275, out)


if __name__ == "__main__":
    user = api("graphql", {"query": """query($login:String!){user(login:$login){contributionsCollection{totalCommitContributions
totalPullRequestContributions totalRepositoryContributions restrictedContributionsCount}
repositories(first:100,privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false){nodes{languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}""",
                           "variables": {"login": USER}})["data"]["user"]
    overview(user["contributionsCollection"])
    languages(user["repositories"]["nodes"])
    commits = [c for page in range(1, 6) for c in api(f"search/commits?q=author:{USER}&sort=author-date&per_page=100&page={page}")["items"]]
    hours([c["commit"]["author"]["date"] for c in commits])
    graph([d for w in fetch()["weeks"] for d in w["contributionDays"]])
