"""Fills the two Overview cards with live numbers: totals, streaks, repos and a 12-month chart."""
import datetime, json, os, pathlib, urllib.request
from contribution_matrix import DIGITS, MONTHS, ROOT, USER, fetch

HERE = pathlib.Path(__file__).resolve().parent


def account():
    query = "query($login:String!){user(login:$login){createdAt repositories(privacy:PUBLIC,ownerAffiliations:OWNER){totalCount}}}"
    body = json.dumps({"query": query, "variables": {"login": USER}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body,
                                 {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "overview-cards"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]["user"]


def streaks(counts):
    longest = run = 0
    for n in counts:
        run = run + 1 if n else 0
        longest = max(longest, run)
    current = 0
    for n in reversed(counts[:-1] if counts and not counts[-1] else counts):  # today may still be empty
        if not n:
            break
        current += 1
    return current, longest


def dots(value, cy=72, pitch=3.5):
    """Dot-matrix number centred on x=0."""
    text = f"{value:,}"
    widths = [len(DIGITS[c].split()[0]) + 1 for c in text]
    x, out = -(sum(widths) - 2) * pitch / 2, ""
    for ch, w in zip(text, widths):
        for r, row in enumerate(DIGITS[ch].split()):
            out += "".join(f'<circle cx="{x + c * pitch:.1f}" cy="{cy + (r - 3) * pitch:.1f}" r="{pitch * 0.41:.2f}"/>' for c, on in enumerate(row) if on == "1")
        x += w * pitch
    return f'<g fill="#fff">{out}</g>'


def chart(days):
    """13 points, each the total of 4 weeks, ending today."""
    labels = json.loads((HERE / "labels.json").read_text())
    days = days[-364:]
    points = [sum(d["contributionCount"] for d in days[i:i + 28]) for i in range(0, len(days), 28)]
    step = next(s for s in (5, 10, 25, 50, 100, 150, 200, 250, 500, 1000, 5000) if s * 3 >= max(points))
    xs = [30 + i * 185 / (len(points) - 1) for i in range(len(points))]
    ys = [85 - p / (step * 3) * 75 for p in points]
    out = "".join(f'<path d="M30 {85 - i * 25}H215" stroke="#242424" stroke-dasharray="2 4"/>'
                  f'<text class="a" x="24" y="{88 - i * 25}" text-anchor="end" fill="#8a8a8a">{step * i}</text>' for i in range(4))
    line = "L".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    out += (f'<g class="curve-anim"><path d="M30,85L{line}L215,85Z" fill="url(#areaFillGrad)"/>'
            f'<path d="M{line}" fill="none" stroke="#D71921" stroke-width="2" stroke-linejoin="round"/></g>'
            f'<circle cx="{xs[-1]:.1f}" cy="{ys[-1]:.1f}" r="3.5" fill="#fff" class="node-anim"/>')
    for i in (0, 3, 6, 9):
        name = MONTHS[int(days[i * 28]["date"][5:7]) - 1]
        out += f'<path transform="translate({xs[i] - 7:.1f} 102) scale(.69)" fill="#8a8a8a" d="{labels[name]["d"]}"/>'
    return out


if __name__ == "__main__":
    cal, user = fetch(), account()
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    current, longest = streaks([d["contributionCount"] for d in days])
    joined = datetime.date.fromisoformat(user["createdAt"][:10])
    today = datetime.date.fromisoformat(days[-1]["date"])
    years = today.year - joined.year - ((today.month, today.day) < (joined.month, joined.day))
    total = cal["totalContributions"]
    for name, out, values in (
        ("streak", "arka-streak", {"total": dots(total), "current": dots(current, pitch=3.5 if current < 100 else 2.9), "longest": dots(longest)}),
        ("profile", "arka-profile-details", {"total": f"{total:,}", "repos": user["repositories"]["totalCount"], "years": years, "chart": chart(days)}),
    ):
        svg = (HERE / f"{name}.template.svg").read_text(encoding="utf-8")
        for key, value in values.items():
            svg = svg.replace("{{%s}}" % key, str(value))
        (ROOT / f"assets/{out}.svg").write_text(svg, encoding="utf-8", newline="\n")
