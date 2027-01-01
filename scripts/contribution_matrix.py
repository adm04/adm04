"""Draws assets/contribution-matrix.svg: the last year of contributions with a shine sweeping across."""
import json, os, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
USER = "adm04"
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount contributionLevel weekday}}}}}}"""
COLORS = {"NONE": "#1b1f1d", "FIRST_QUARTILE": "#0e4429", "SECOND_QUARTILE": "#006d32",
          "THIRD_QUARTILE": "#26a641", "FOURTH_QUARTILE": "#39d353"}
# 5x7 dot-matrix digits, one string per row
DIGITS = {
    "0": "01110 10001 10001 10001 10001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "01110 10001 00001 00110 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "01110 10000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 00100 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
    ",": "00 00 00 00 00 00 01 10"}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
CELL, STEP, LEFT, TOP, W, H = 14, 18, 26, 116, 1002, 286


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body,
                                 {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "contribution-matrix"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def render(cal):
    labels = json.loads((ROOT / "scripts/labels.json").read_text())
    word = lambda k, x, y, fill: f'<path transform="translate({x} {y})" fill="{fill}" d="{labels[k]["d"]}"/>'
    weeks = cal["weeks"][-53:]
    cells, clip, months, last = "", "", [], None
    for i, week in enumerate(weeks):
        x = LEFT + i * STEP
        for day in week["contributionDays"]:
            box = f'<rect x="{x}" y="{TOP + day["weekday"] * STEP}" width="{CELL}" height="{CELL}" rx="4.5"'
            cells += f'{box} fill="{COLORS[day["contributionLevel"]]}"/>'
            clip += box + "/>"
        month = int(week["contributionDays"][0]["date"][5:7])
        if month != last:
            if months and x - months[-1][0] < 40:
                months.pop()  # a partial first month would collide with the next label
            months.append((x, MONTHS[month - 1]))
            last = month
    months = "".join(word(m, x, TOP - 12, "#8a8f8c") for x, m in months if x < LEFT + 51 * STEP)
    number, x = "", LEFT + 2
    for ch in f'{cal["totalContributions"]:,}':
        rows = DIGITS[ch].split()
        for r, row in enumerate(rows):
            for c, on in enumerate(row):
                if on == "1":
                    number += f'<circle cx="{x + c * 5.6:.1f}" cy="{30 + r * 5.6:.1f}" r="2.3"/>'
        x += len(rows[0]) * 5.6 + 5.6
    lx = W - LEFT - 5 * STEP - labels["More"]["w"] - 6
    legend = word("Less", lx - labels["Less"]["w"] - 8, 262, "#8a8f8c") + word("More", lx + 5 * STEP + 4, 262, "#8a8f8c")
    legend += "".join(f'<rect x="{lx + i * STEP}" y="250" width="{CELL}" height="{CELL}" rx="4.5" fill="{c}"/>' for i, c in enumerate(COLORS.values()))

    def sweep(width, grad):  # one pass in about 2s, then a pause, every 4s
        return (f'<g transform="skewX(-20)"><rect x="0" y="-10" width="{width}" height="{H + 20}" fill="url(#{grad})">'
                f'<animateTransform attributeName="transform" type="translate" values="{-width} 0;{W + 130} 0;{W + 130} 0" '
                'keyTimes="0;0.55;1" calcMode="spline" keySplines="0.45 0 0.55 1;0 0 1 1" dur="4s" repeatCount="indefinite"/></rect></g>')

    stops = lambda c, o: f'<stop offset="0" stop-color="{c}" stop-opacity="0"/><stop offset="0.5" stop-color="{c}" stop-opacity="{o}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs><clipPath id="cells">{clip}</clipPath><clipPath id="card"><rect width="{W}" height="{H}" rx="20"/></clipPath>
<linearGradient id="shine">{stops("#6dff95", 0.95)}</linearGradient><linearGradient id="haze">{stops("#39d353", 0.2)}</linearGradient></defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="#0a0a0a"/>
<g fill="#fff">{number}</g>{word("caption", round(x + 8, 1), 64, "#b9c0bc")}{months}
{cells}{legend}
<g>{sweep(360, "haze")}</g><g clip-path="url(#cells)">{sweep(190, "shine")}</g></g>
<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="19.5" fill="none" stroke="#222" stroke-width="1.5"/></svg>
'''


if __name__ == "__main__":
    (ROOT / "assets/contribution-matrix.svg").write_text(render(fetch()), encoding="utf-8", newline="\n")
