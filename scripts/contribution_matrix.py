"""Draws assets/contribution-matrix.svg: the last year of contributions, popping in
as a diagonal wave and then shining in the same wave every few seconds."""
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
STYLE = """
@keyframes pop{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.15)}100%{opacity:1;transform:none}}
@keyframes shine{0%,17%,100%{transform:none;fill:var(--f)}3%{transform:scale(.6);fill:var(--f)}8%{transform:scale(1.18);fill:#7dffa0}}
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
.c{transform-box:fill-box;transform-origin:center;animation:pop .4s ease-out both,shine 5s ease-in-out infinite}
.r{animation:rise .8s cubic-bezier(.2,.7,.2,1) both}
@media (prefers-reduced-motion:reduce){.c,.r{animation:none}}
"""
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
    cells, months, last = "", [], None
    for i, week in enumerate(weeks):
        x = LEFT + i * STEP
        for day in week["contributionDays"]:
            wave = 0.3 + i * 0.03 + day["weekday"] * 0.02  # left to right, top to bottom
            cells += (f'<rect class="c" style="--f:{COLORS[day["contributionLevel"]]};animation-delay:{wave:.2f}s,{wave + 3.4:.2f}s" x="{x}" y="{TOP + day["weekday"] * STEP}" '
                      f'width="{CELL}" height="{CELL}" rx="4.5" fill="{COLORS[day["contributionLevel"]]}"/>')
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

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<style>{STYLE}</style><rect width="{W}" height="{H}" rx="20" fill="#0a0a0a"/>
<g class="r"><g fill="#fff">{number}</g>{word("caption", round(x + 8, 1), 64, "#b9c0bc")}</g>{months}
{cells}
{legend}
<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="19.5" fill="none" stroke="#222" stroke-width="1.5"/></svg>
'''


if __name__ == "__main__":
    (ROOT / "assets/contribution-matrix.svg").write_text(render(fetch()), encoding="utf-8", newline="\n")
