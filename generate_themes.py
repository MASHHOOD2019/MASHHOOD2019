#!/usr/bin/env python3
"""Profile auto-update: real GitHub data -> theme SVGs, stats card, headers,
pills, README auto sections, docs/stats.json. Stdlib only.
Fail-closed: API failure keeps last good cache, never writes zeros."""
import json, os, re, sys, urllib.request, urllib.error
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path

USER = "MASHHOOD2019"
ROOT = Path(__file__).resolve().parent
USER_TOKEN = os.environ.get("PROFILE_STATS_TOKEN") or ""
TOKEN = USER_TOKEN or os.environ.get("GITHUB_TOKEN") or ""
STACK = ["C","C++","Python","JavaScript","HTML5","CSS3","GSAP","SQLite","Git","GitHub",
         "TypeScript","React","FastAPI","Tailwind CSS","Electron","Node.js","Express","Vite",
         "Rust","Tauri","OpenGL","SFML","CMake","Playwright","Supabase","Vercel",
         "GitHub Actions","Docker","Linux","Ollama","SQL","Bash","Java","Android","MLX","MCP","Remix",
         "Pytest","Cyber Defence","LLM Agents","Embedded","GLSL","Odoo","MS Access","Windows"]  # 45 tiles in theme SVGs; add only, never remove
SEED = {"repos":27,"repos_total":27,"repos_public":24,"repos_private":3,"followers":7,"issues":20,"contributions":398,"current_streak":1,
        "longest_streak":24,"stars":1,"founders":7,"updated":"2026-12-22",
        "recent":[["code-foundry","2026-12-22"],["auditdeck","2026-12-19"],
                  ["galaxy-collision-simulator","2026-12-18"],["launchproof","2026-12-15"]],
        "languages":[["Python",8],["HTML",4],["C++",4],["JavaScript",2],["TypeScript",2]]}

def api(url):
    req = urllib.request.Request(url, headers={"Accept":"application/vnd.github+json",
        "User-Agent":"profile-generator", **({"Authorization":f"Bearer {TOKEN}"} if TOKEN else {})})
    with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)

def gql(query):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query":query}).encode(),
        headers={"Authorization":f"Bearer {TOKEN}","Content-Type":"application/json",
                 "User-Agent":"profile-generator"})
    with urllib.request.urlopen(req, timeout=30) as r: payload = json.load(r)
    if payload.get("errors"): raise RuntimeError(str(payload["errors"])[:300])
    return payload["data"]

def load_cache():
    p = ROOT/"assets/profile-data.json"
    d = dict(SEED)
    if p.exists():
        try: d = {**SEED, **json.loads(p.read_text())}
        except Exception: pass
    # Old caches only had "repos" = public count; never let that shrink total.
    d["repos_public"] = int(d.get("repos_public") or SEED["repos_public"])
    d["repos_private"] = int(d.get("repos_private") if d.get("repos_private") is not None else SEED["repos_private"])
    d["repos_total"] = max(int(d.get("repos_total") or 0), d["repos_public"] + d["repos_private"])
    d["repos"] = d["repos_total"]
    if not d.get("followers"): d["followers"] = SEED["followers"]
    return d

def fetch():
    d = load_cache()
    # REST public data works with the Actions token
    u = api(f"https://api.github.com/users/{USER}")
    d["repos_public"] = int(u["public_repos"])
    # Actions token cannot see private repos; only a user token can count total.
    # Without it, total = live public + last known private, never public alone.
    if USER_TOKEN:
        try:
            owned = api("https://api.github.com/user/repos?affiliation=owner&per_page=100")
            mine = [r for r in owned if r["owner"]["login"].lower() == USER.lower()]
            d["repos_private"] = sum(1 for r in mine if r["private"])
            d["repos_public"] = sum(1 for r in mine if not r["private"])
        except Exception as e: print("private repo count kept cache:", e)
    d["repos_total"] = d["repos_public"] + int(d.get("repos_private") or 0)
    d["repos"] = d["repos_total"]
    if u.get("followers"): d["followers"] = u["followers"]
    else: print("followers zero/unavailable, kept cache:", d.get("followers"))
    repos = api(f"https://api.github.com/users/{USER}/repos?type=owner&sort=pushed&per_page=100")
    pub = [r for r in repos if not r["private"] and not r["fork"]]
    d["stars"] = sum(r["stargazers_count"] for r in pub)
    d["recent"] = [[r["name"], r["pushed_at"][:10]] for r in pub
                   if r["name"].lower() != USER.lower()][:4]
    langs = {}
    for r in pub:
        if r.get("language"): langs[r["language"]] = langs.get(r["language"],0)+1
    d["languages"] = sorted(langs.items(), key=lambda x:(-x[1],x[0]))[:5]
    try:
        s = api(f"https://api.github.com/search/issues?q=author:{USER}+is:issue&per_page=1")
        d["issues"] = s["total_count"]
    except Exception as e: print("issues search kept cache:", e)
    # Contributions/streak need a user token; keep cache if unavailable
    try:
        if not TOKEN: raise RuntimeError("no token")
        q = ('{user(login:"%s"){contributionsCollection{contributionCalendar{'
             'totalContributions weeks{contributionDays{date contributionCount}}}}}}' % USER)
        cal = gql(q)["user"]["contributionsCollection"]["contributionCalendar"]
        days = {}
        for w in cal["weeks"]:
            for day in w["contributionDays"]:
                days[date.fromisoformat(day["date"])] = day["contributionCount"]
        today = date.today(); longest = run = 0; cur = min(days)
        while cur <= today:
            run = run+1 if days.get(cur,0)>0 else 0
            longest = max(longest, run); cur += timedelta(days=1)
        cursor = today if days.get(today,0)>0 else today-timedelta(days=1); streak = 0
        while days.get(cursor,0)>0: streak += 1; cursor -= timedelta(days=1)
        if cal["totalContributions"] > 0:
            d.update(contributions=cal["totalContributions"], current_streak=streak,
                     longest_streak=longest)
    except Exception as e: print("contributions kept cache:", e)
    d["updated"] = date.today().isoformat()
    if d["repos_total"] <= 0 or d["repos_total"] < d["repos_public"] or d["contributions"] <= 0: raise RuntimeError("zero stats refused")
    return d

HEADLINE = "DON'T READ MY PROFILE. PLAY IT. SOUND ON, OR YOU MISSED THE POINT."
HEADLINE_IMG = f'<img src="assets/headline-maroon.svg?v=22dec6" alt="{HEADLINE}" width="100%">'
HEADLINE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="140" viewBox="0 0 1200 140" role="img" aria-label="DON'T READ MY PROFILE. PLAY IT. SOUND ON, OR YOU MISSED THE POINT.">
<text x="8" y="56" font-family="Arial, Helvetica, sans-serif" font-size="56" font-weight="900" letter-spacing="0" fill="#800000" stroke="#800000" stroke-width="1.4">DON'T READ MY PROFILE. PLAY IT.</text>
<text x="8" y="124" font-family="Arial, Helvetica, sans-serif" font-size="56" font-weight="900" letter-spacing="0" fill="#800000" stroke="#800000" stroke-width="1.4">SOUND ON, OR YOU MISSED THE POINT.</text>
</svg>
"""

def ensure_headline(text):
    # Mashhood rule: headline stays capital bold maroon #800000 via SVG asset.
    # Match the cache-busted src too, and collapse duplicates: a pattern that
    # missed ?v=22dec6 re-added the headline on every Actions run.
    pat = re.compile(r"<strong>Don'?t read my profile\..*?</strong>|<img src=\"assets/headline-maroon\.svg[^\"]*\"[^>]*>", re.I)
    if pat.search(text):
        text = pat.sub(HEADLINE_IMG, text)
        return re.sub(r"(?:" + re.escape(HEADLINE_IMG) + r"\n\n)+", HEADLINE_IMG + "\n\n", text)
    return HEADLINE_IMG + "\n\n" + text


MAROON = "#800000"
PINK_HEXES = ["#e58bb0","#b95d87","#f7c3d6","#f28bb4","#e7548c","#c2185b","#8a2f52",
              "#f3cddc","#f2b8cf","#d77fa5","#ffd9e8","#ffeef5","#ffc7dc"]
def maroonize(text):
    # Mashhood rule 22 Dec: wherever pink was used, same #800000 dark maroon.
    for p in PINK_HEXES:
        text = re.sub(re.escape(p), MAROON, text, flags=re.I)
    return text


def no_long_dashes(text):
    # Mashhood rule: long dashes read as AI written, keep them out of every output.
    text = text.replace(" \u2014 ", ", ").replace(" \u2013 ", "-")
    return text.replace("\u2014", ",").replace("\u2013", "-")

def strip_placeholder(svg):
    svg = re.sub(r'<rect x="36" y="3242"[^>]*/>(?:<circle[^>]*/>){4}'
                 r'<text[^>]*>YOUR CARTOON BANNER STAYS HERE</text>'
                 r'<text[^>]*>Placeholder strip[^<]*</text>'
                 r'<rect x="920" y="3276"[^>]*/>'
                 r'<text[^>]*>BANNER · UNCHANGED</text>', '', svg)
    svg = svg.replace('viewBox="0 0 1200 2884"', 'viewBox="0 0 1200 2750"')
    svg = re.sub(r'(<svg[^>]*height=")2884(")', r'\g<1>2750\g<2>', svg)
    return svg

def update_theme(svg, d):
    svg = strip_placeholder(svg)
    svg = re.sub(r'(>)\d+(</text><text[^>]*>)(?:PUBLIC|TOTAL) REPOS',
                 rf'\g<1>{d["repos_total"]}\g<2>TOTAL REPOS', svg)
    pairs = [
             (r'(>)\d+(</text><text[^>]*>ISSUES FILED)', d["issues"]),
             (r'(>)\d+(</text><text[^>]*>CONTRIBUTIONS)', d["contributions"]),
             (r'(>)\d+(</text><text[^>]*>FOLLOWERS)', d["followers"])]
    for pat, val in pairs: svg = re.sub(pat, rf'\g<1>{val}\g<2>', svg)
    svg = re.sub(r'\d+ in the last year', f'{d["contributions"]} in the last year', svg)
    svg = re.sub(r'Current streak \d+ days?[^<]*',
                 f'Current streak {d["current_streak"]} day{"s" if d["current_streak"]!=1 else ""}', svg)
    svg = re.sub(r'Longest streak \d+ days[^<]*', f'Longest streak {d["longest_streak"]} days', svg)
    pct = min(100, round(d["current_streak"]/30*100))
    svg = re.sub(r'Goal: 30-day streak[^<]*?\d+/30 \(\d+%\)',
                 f'Goal: 30-day streak, {d["current_streak"]}/30 ({pct}%)', svg)
    svg = re.sub(r'(>)\d+(</text><text[^>]*>DAY STREAK)',
                 rf'\g<1>{d["current_streak"]}\g<2>', svg)
    ring = round(327 * (1 - min(d["current_streak"],30)/30))
    svg = re.sub(r'(<animate attributeName="stroke-dashoffset" from="327" to=")\d+(")',
                 rf'\g<1>{ring}\g<2>', svg)
    bar = round(840 * min(d["current_streak"],30)/30)
    svg = re.sub(r'(<animate attributeName="width" from="0" to=")\d+(" dur="1.6s")',
                 rf'\g<1>{bar}\g<2>', svg)
    for old,new in [(">code-foundry</text>",">12-track daily engineering</text>"),("One real program a day, the daily streak, kept honest.","Day 51 done. Report, tests and screenshot in every repo."),("Milky Way vs Andromeda, simulated in OpenGL compute.","3 merged PRs. Four AI genre PRs under review."),("cleanyourtv merged. Four AI genre PRs under review.","3 merged PRs. Four AI genre PRs under review."),("2 merged PRs. Five AI genre PRs under review.","3 merged PRs. Four AI genre PRs under review."),(">OOP PROJECT</text>",">MERGED PR</text>"),("Pre-launch QA checks so founders ship without the 2am bug.","OpenGL galaxy simulation and pre-launch QA checks.")]: svg = svg.replace(old,new,1)
    # 12-track practice day: Day 51 on 2026-12-29, one per day after that.
    day_num = 51 + (date.today() - date(2026, 12, 29)).days
    if day_num >= 51:
        svg = re.sub(r'Day \d+ done\.', f'Day {day_num} done.', svg)
    svg = maroonize(no_long_dashes(svg))
    svg = svg.replace('custom chart, live data in final', 'auto-updated every 6 hours')
    # perf: no indefinite repaint animations on the tall SVG (mobile scroll lag)
    svg = re.sub(r'<circle[^>]*><animateMotion[^>]*/></circle>', '', svg)
    svg = re.sub(r'<linearGradient id="shine".*?</linearGradient>', '', svg, flags=re.S)
    svg = re.sub(r'<rect[^>]*fill="url\(#shine\)"[^>]*/>', '', svg)
    if len(svg.encode()) > 250000: raise RuntimeError(f'theme SVG too large: {len(svg.encode())} bytes')
    return svg

FONT = "Segoe UI, Helvetica, Arial, sans-serif"
def header(num, kicker, title, accent):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 132" width="900" height="132">'
      f'<title>{escape(title)}</title><rect width="900" height="132" rx="24" fill="#0a0a0a"/>'
      f'<rect width="10" height="132" fill="{accent}"/>'
      f'<text x="44" y="52" font-family="ui-monospace,Consolas,monospace" font-size="30" '
      f'letter-spacing="4" fill="#800000">{num} / {kicker}</text>'
      f'<text x="44" y="104" font-family="{FONT}" font-size="46" font-weight="800" fill="#ffffff">{escape(title)}</text>'
      f'<circle cx="842" cy="66" r="14" fill="#ffe08a"/></svg>')

def pill(label, fill, fg, stroke="none"):
    w = 90 + len(label)*19
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 96" width="{w}" height="96">'
      f'<title>{escape(label)}</title><rect x="2" y="2" width="{w-4}" height="92" rx="46" '
      f'fill="{fill}" stroke="{stroke}" stroke-width="3"/>'
      f'<circle cx="40" cy="48" r="9" fill="{"#0a0a0a" if fg=="#0a0a0a" else "#ffe08a"}"/>'
      f'<text x="{w//2+14}" y="60" text-anchor="middle" font-family="{FONT}" font-size="34" '
      f'font-weight="800" fill="{fg}">{escape(label)}</text></svg>')

def stats_card(d):
    tiles = [("CONTRIBUTIONS",d["contributions"],"#800000"),("TOTAL REPOS",d["repos_total"],"#ffe08a"),
             ("ISSUES FILED",d["issues"],"#800000"),("FOLLOWERS",d["followers"],"#ffe08a"),
             ("CURRENT STREAK",f'{d["current_streak"]}d',"#800000"),
             ("LONGEST STREAK",f'{d["longest_streak"]}d',"#ffe08a")]
    cells = ""
    for i,(label,val,color) in enumerate(tiles):
        x = 36 + (i%3)*284; y = 120 + (i//3)*168
        cells += (f'<rect x="{x}" y="{y}" width="260" height="144" rx="24" fill="#141414" stroke="#2a2a2a"/>'
          f'<rect x="{x}" y="{y}" width="260" height="8" fill="{color}"/>'
          f'<text x="{x+28}" y="{y+82}" font-family="{FONT}" font-size="58" font-weight="800" fill="{color}">{val}</text>'
          f'<text x="{x+28}" y="{y+122}" font-family="{FONT}" font-size="28" letter-spacing="2" fill="#b8b8b8">{label}</text>')
    recent = "  ·  ".join(f'{escape(n)} {escape(dt)}' for n,dt in d["recent"][:3])
    recent += f'  ·  {d["repos_public"]} public + {d["repos_private"]} private'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 560" width="900" height="560">'
      f'<title>GitHub activity, updated {d["updated"]}</title>'
      f'<rect width="900" height="560" rx="28" fill="#0a0a0a"/>'
      f'<text x="36" y="66" font-family="{FONT}" font-size="40" font-weight="800" fill="#ffffff">GitHub activity</text>'
      f'<text x="864" y="66" text-anchor="end" font-family="{FONT}" font-size="28" fill="#b8b8b8">updated {d["updated"]}</text>'
      f'{cells}<text x="36" y="516" font-family="{FONT}" font-size="28" fill="#800000">Recent: {recent}</text></svg>')

def replace_section(text, name, body):
    pat = re.compile(rf'(<!-- AUTO:{name}:START -->).*?(<!-- AUTO:{name}:END -->)', re.S)
    return pat.sub(lambda m: f'{m.group(1)}\n{body}\n{m.group(2)}', text)

def main():
    out = ROOT/(sys.argv[1] if len(sys.argv)>1 and not sys.argv[1].startswith("-") else "assets")
    ci = "--ci" in sys.argv
    try: d = fetch()
    except Exception as e:
        print("fetch failed, keeping last good files:", e)
        if ci: sys.exit(1)
        d = load_cache()
    (ROOT/"assets").mkdir(exist_ok=True); (ROOT/"assets/headers").mkdir(exist_ok=True)
    (ROOT/"assets/pills").mkdir(exist_ok=True); (ROOT/"docs").mkdir(exist_ok=True)
    for name in ("profile-black.svg","profile-pink-yellow.svg",
                 "profile-black-30.svg","profile-pink-yellow-30.svg"):
        p = ROOT/"assets"/name
        src = p if p.exists() else ROOT/"assets"/name.replace("-30.svg",".svg")
        if src.exists(): p.write_text(update_theme(src.read_text(), d))
    # Clickable slices are crops (viewBox) of the black theme body. Regenerate
    # every slice from the updated theme so numbers never go stale in slices,
    # preserving each slice header (its crop) exactly.
    black = ROOT/"assets/profile-black-30.svg"
    slices_dir = ROOT/"assets/slices"
    if black.exists() and slices_dir.exists():
        body = black.read_text()
        body = body[body.find("><defs>")+1:]
        for slice_path in sorted(slices_dir.glob("*.svg")):
            old_slice = slice_path.read_text()
            slice_header = old_slice[:old_slice.find("><defs>")+1]
            if slice_header and body:
                slice_path.write_text(slice_header + body)
    (ROOT/"assets/profile-stats.svg").write_text(maroonize(no_long_dashes(stats_card(d))))
    (ROOT/"assets/headline-maroon.svg").write_text(HEADLINE_SVG)
    for num,kick,title,acc in [("01","PROOF","Proof of work","#800000"),("02","STACK","Tech stack","#ffe08a"),
                               ("03","ACTIVITY","GitHub activity","#800000"),("04","CONNECT","Connect","#ffe08a")]:
        (ROOT/f'assets/headers/header-{kick.lower()}.svg').write_text(maroonize(no_long_dashes(header(num,kick,title,acc))))
    for label,fill,fg,stroke in [("LinkedIn","#800000","#ffffff","none"),("Email","#ffe08a","#0a0a0a","none"),
                                 ("QA reports","#0a0a0a","#ffffff","#800000"),
                                 ("Interactive profile","#0a0a0a","#ffffff","#ffe08a")]:
        slug = label.lower().replace(" ","-")
        (ROOT/f'assets/pills/pill-{slug}.svg').write_text(maroonize(no_long_dashes(pill(label,fill,fg,stroke))))
    (ROOT/"assets/profile-data.json").write_text(json.dumps(d,indent=2)+"\n")
    (ROOT/"docs/stats.json").write_text(json.dumps(d,indent=2)+"\n")
    readme = ROOT/"README.md"
    if readme.exists():
        t = readme.read_text()
        recent = "\n".join(f'- **[{n}](https://github.com/{USER}/{n})**: updated {dt}'
                           for n,dt in d["recent"])
        tech = " · ".join(f'`{n}`' for n in STACK)
        t = replace_section(t,"RECENT",recent); t = replace_section(t,"TECH",tech)
        t = ensure_headline(t)
        # Practice day in README text follows the same anchor as the SVGs.
        day_num = 51 + (date.today() - date(2026, 12, 29)).days
        if day_num >= 51:
            block = ((day_num - 1) // 5) * 5 + 1
            t = re.sub(r'Day \d+ and counting', f'Day {day_num} and counting', t)
            t = re.sub(r'currently at Day \d+-\d+', f'currently at Day {block}-{block+4}', t)
        # Cache bust every asset image whenever the data changes, otherwise
        # the GitHub app keeps serving the old SVG from its image cache.
        cache_key = f'{d["updated"].replace("-", "")}-{d["repos_total"]}-{d["contributions"]}-pr3'
        t = re.sub(r'(assets/[^"\s]+?)\?v=[A-Za-z0-9-]+', rf'\g<1>?v={cache_key}', t)
        # Cartoon banner is always the actual last line of the README.
        banner = re.search(r'<img src="assets/images/meme-banner\.jpg"[^>]*>', t)
        if banner:
            t = t.replace(banner.group(0), "").rstrip() + "\n\n" + banner.group(0) + "\n"
        readme.write_text(no_long_dashes(t))
    print("updated", d)

if __name__ == "__main__": main()
