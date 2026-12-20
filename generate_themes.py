#!/usr/bin/env python3
"""Locked dual-theme GitHub profile generator (black + pink-yellow).
Stdlib only. In GitHub Actions: GITHUB_TOKEN + GraphQL, real numbers + real
contribution days. Local: verified fallback (20 Dec 2026). --ci never
overwrites on API failure. Output: assets/profile-black.svg,
assets/profile-pink-yellow.svg (SVG-safe animation only)."""
import json,os,sys,urllib.request,datetime,html,random,re
USER="MASHHOOD2019"; FOUNDERS=7
STACK=[("C","#A8B9CC"),("C++","#00599C"),("Python","#3776AB"),("JavaScript","#F7DF1E"),
("HTML5","#E34F26"),("CSS3","#1572B6"),("GSAP","#88CE02"),("SQLite","#0F80CC"),
("Git","#F05032"),("GitHub","#8b949e"),("TypeScript","#3178C6"),("React","#61DAFB"),
("FastAPI","#009688"),("Tailwind","#38BDF8"),("Electron","#9FEAF9")]
THEMES={
 "black":dict(bg1="#000000",bg2="#141414",card="rgba(255,255,255,0.08)",line="rgba(255,255,255,0.28)",
   ink="#ffffff",muted="#b8b8b8",accent="#ffffff",accent2="#ff3b30",
   cells=["rgba(255,255,255,0.12)","rgba(255,255,255,0.35)","rgba(255,255,255,0.6)","#e8e8e8","#ffffff"],snake="#ff3b30"),
 "pink-yellow":dict(bg1="#fff8e7",bg2="#ffd9e8",card="rgba(255,255,255,0.55)",line="rgba(255,255,255,0.9)",
   ink="#3a2430",muted="#7a5a68",accent="#e7548c",accent2="#f5b301",
   cells=["rgba(231,84,140,0.12)","#f7c3d6","#f28bb4","#e7548c","#c2185b"],snake="#f5b301")}
def gql(q):
    tok=os.environ.get("GITHUB_TOKEN")
    if not tok: raise RuntimeError("no token")
    req=urllib.request.Request("https://api.github.com/graphql",data=json.dumps({"query":q}).encode(),
      headers={"Authorization":f"Bearer {tok}","Content-Type":"application/json","User-Agent":"profile-gen"})
    with urllib.request.urlopen(req,timeout=30) as r: return json.load(r)
def fetch():
    q='{user(login:"%s"){repositories(privacy:PUBLIC){totalCount} followers{totalCount} issues{totalCount} contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}} repositories(first:3,orderBy:{field:UPDATED_AT,direction:DESC},privacy:PUBLIC){nodes{name updatedAt}}}}'%USER
    d=gql(q)["data"]["user"]; cal=d["contributionsCollection"]["contributionCalendar"]
    days=[x for w in cal["weeks"] for x in w["contributionDays"]]
    streak=longest=cur=0
    for x in days:
        cur=cur+1 if x["contributionCount"]>0 else 0; longest=max(longest,cur)
    streak=cur
    if days and days[-1]["contributionCount"]==0:
        streak=0
        for x in reversed(days[:-1]):
            if x["contributionCount"]>0: streak+=1
            else: break
    return dict(repos=d["repositories"]["totalCount"],followers=d["followers"]["totalCount"],
      issues=d["issues"]["totalCount"],contributions=cal["totalContributions"],streak=streak,longest=longest,
      days=[x["contributionCount"] for x in days][-364:],
      recent=[(n["name"],n["updatedAt"][:10]) for n in d["repositories"]["nodes"]],source="GitHub API live")
def fallback():
    random.seed(2019); days=[]
    for i in range(364):
        base=0 if i<300 else random.choice([0,1,2,3,5,8,12])
        days.append(base if random.random()>0.25 else 0)
    return dict(repos=26,followers=7,issues=20,contributions=398,streak=7,longest=24,days=days,
      recent=[("code-foundry","2026-12-20"),("galaxy-collision-simulator","2026-12-18"),("launchproof","2026-12-15")],
      source="verified 20 Dec 2026; live on first Action run (heatmap illustrative until then)")
def level(c): return 0 if c==0 else 1 if c<=2 else 2 if c<=5 else 3 if c<=10 else 4
def render(s,t):
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).strftime("%d %b %Y, %H:%M PKT")
    W,H=1200,1230; e=html.escape
    tiles=[("FOUNDERS FIXED",FOUNDERS),("PUBLIC REPOS",s["repos"]),("ISSUES FILED",s["issues"]),
           ("CONTRIBUTIONS",s["contributions"]),("FOLLOWERS",s["followers"])]
    tile_svg=""
    for i,(lab,val) in enumerate(tiles):
        x=40+i*228
        tile_svg+=f'<g class="fade" style="animation-delay:{i*0.15}s"><rect x="{x}" y="300" width="208" height="118" rx="22" fill="{t["card"]}" stroke="{t["line"]}"/><text x="{x+104}" y="362" text-anchor="middle" fill="{t["ink"]}" font-size="46" font-weight="800">{val}</text><text x="{x+104}" y="394" text-anchor="middle" fill="{t["muted"]}" font-size="13" letter-spacing="2">{lab}</text></g>'
    cells=""; cw=19.2
    for i,c in enumerate(s["days"][:364]):
        col,row=i//7,i%7; x=52+col*cw; y=560+row*21
        cells+=f'<rect x="{x:.1f}" y="{y}" width="15" height="15" rx="3.5" fill="{t["cells"][level(c)]}"/>'
    goal_pct=min(100,round(s["streak"]/30*100))
    chips=""
    for i,(name,col) in enumerate(STACK):
        x=40+(i%5)*228; y=800+(i//5)*86
        chips+=f'<g class="fade" style="animation-delay:{i*0.07}s"><rect x="{x}" y="{y}" width="208" height="70" rx="18" fill="{t["card"]}" stroke="{t["line"]}"/><circle cx="{x+36}" cy="{y+35}" r="17" fill="{col}"/><text x="{x+64}" y="{y+43}" fill="{t["ink"]}" font-size="19" font-weight="650">{e(name)}</text></g>'
    rec="".join(f'<text x="40" y="{1092+i*30}" fill="{t["accent"]}" font-size="18" font-family="monospace">{e(n)}</text><text x="1160" y="{1092+i*30}" text-anchor="end" fill="{t["muted"]}" font-size="15">Updated {d}</text>' for i,(n,d) in enumerate(s["recent"][:3]))
    roles=["a QA specialist","an AI evaluator","a builder","an industrial systems builder"]
    typing="".join(f'<text class="role" style="animation-delay:{i*3}s" x="40" y="238" fill="{t["accent"]}" font-size="30" font-weight="700">I\'m {r}</text>' for i,r in enumerate(roles))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Segoe UI,Helvetica,Arial,sans-serif">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t["bg1"]}"/><stop offset="1" stop-color="{t["bg2"]}"/></linearGradient>
<linearGradient id="shine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="clip"><rect width="{W}" height="{H}" rx="28"/></clipPath>
<style>.fade{{opacity:0;animation:fade .8s ease forwards}}@keyframes fade{{to{{opacity:1}}}}
.role{{opacity:0;animation:role 12s linear infinite}}@keyframes role{{0%{{opacity:0}}3%{{opacity:1}}22%{{opacity:1}}25%{{opacity:0}}100%{{opacity:0}}}}
.shine{{animation:shine 5s ease-in-out infinite}}@keyframes shine{{0%{{transform:translateX(-500px) skewX(-18deg)}}60%,100%{{transform:translateX(1500px) skewX(-18deg)}}}}
</style></defs>
<g clip-path="url(#clip)"><rect width="{W}" height="{H}" fill="url(#bg)"/>
<circle cx="1050" cy="60" r="240" fill="{t["accent"]}" opacity="0.13"/><circle cx="60" cy="1120" r="220" fill="{t["accent2"]}" opacity="0.12"/>
<rect class="shine" x="0" y="0" width="260" height="{H}" fill="url(#shine)"/>
<text x="40" y="64" fill="{t["muted"]}" font-size="16" letter-spacing="4">QA · AI EVALUATION · BUILD</text>
<rect x="880" y="34" width="280" height="40" rx="20" fill="{t["card"]}" stroke="{t["line"]}"/><text x="1020" y="60" text-anchor="middle" fill="{t["ink"]}" font-size="16">● Open to remote work</text>
<text x="40" y="150" fill="{t["ink"]}" font-size="72" font-weight="800" letter-spacing="-2">MASHHOOD ALI</text>
<text x="40" y="188" fill="{t["muted"]}" font-size="20" font-weight="650">@MASHHOOD2019 · Karachi · PKT (UTC+5)</text>
{typing}
<text x="40" y="274" fill="{t["muted"]}" font-size="18">I break products before users do — manual QA, AI evaluation, small tools built in public.</text>
{tile_svg}
<text x="40" y="486" fill="{t["ink"]}" font-size="34" font-weight="750">Contribution chart</text>
<text x="40" y="518" fill="{t["muted"]}" font-size="17">{s["contributions"]} contributions in the last year · streak {s["streak"]} days · longest {s["longest"]} · goal 30</text>
<rect x="40" y="530" width="1040" height="14" rx="7" fill="{t["cells"][0]}"/><rect class="goal" x="40" y="530" height="14" rx="7" fill="{t["accent"]}"><animate attributeName="width" from="0" to="{goal_pct*10.4:.0f}" dur="2s" fill="freeze"/></rect>
{cells}
<circle r="9" fill="{t["snake"]}"><animateMotion dur="14s" repeatCount="indefinite" path="M52,567 L1050,567 L1050,588 L52,588 L52,609 L1050,609 L1050,630 L52,630 L52,651 L1050,651 L1050,672 L52,672 L52,693 L1050,693"/></circle>
<text x="40" y="742" fill="{t["muted"]}" font-size="14">Snake eats the year, one commit at a time. · Less → More</text>
<text x="40" y="786" fill="{t["ink"]}" font-size="30" font-weight="750">The stack</text>
{chips}
<text x="40" y="1064" fill="{t["ink"]}" font-size="26" font-weight="750">Currently building</text>{rec}
<text x="40" y="1212" fill="{t["muted"]}" font-size="14">Breaking things that matter. · Auto-updated {now} · Source: {e(s["source"])}</text>
</g></svg>'''

def strip_video_poster(svg):
    """Real video player lives in README; never duplicate its poster in SVG."""
    if "INTRO VIDEO" not in svg: return svg
    start=svg.index('<rect x="36" y="36" width="1128" height="430"')
    name=svg.index('<rect x="36" y="540" width="1128" height="240"')
    head,rest=svg[:start],svg[name:].rstrip()
    head=(head.replace('viewBox="0 0 1200 3388"','viewBox="0 0 1200 2884"')
      .replace('width="1200" height="3388"','width="1200" height="2884"')
      .replace('<rect width="1200" height="3388" rx="30"/>','<rect width="1200" height="2884" rx="30"/>')
      .replace('<rect width="1200" height="3388" fill="url(#bg)"/>','<rect width="1200" height="2884" fill="url(#bg)"/>')
      .replace('cy="1694"','cy="1190"').replace('cy="3188"','cy="2684"'))
    assert rest.endswith('</g></svg>')
    return head+'<g transform="translate(0,-504)">'+rest[:-len('</g></svg>')]+'</g></g></svg>\n'
def update_detailed(svg,s):
    svg=strip_video_poster(svg)
    for label,val in [("PUBLIC REPOS",s["repos"]),("ISSUES FILED",s["issues"]),
                      ("CONTRIBUTIONS",s["contributions"]),("FOLLOWERS",s["followers"])]:
        svg=re.sub(r'>\d+</text>(<text[^>]*>'+label+r'</text>)',f'>{val}</text>\\1',svg,count=1)
    svg=re.sub(r'>\d+ in the last year</text>',f'>{s["contributions"]} in the last year</text>',svg)
    svg=re.sub(r'Current streak \d+ days',f'Current streak {s["streak"]} days',svg)
    svg=re.sub(r'Longest streak \d+ days',f'Longest streak {s["longest"]} days',svg)
    pct=min(100,round(s["streak"]/30*100))
    svg=re.sub(r'Goal: 30-day streak — \d+/30 \(\d+%\)',f'Goal: 30-day streak — {s["streak"]}/30 ({pct}%)',svg)
    return svg
if __name__=="__main__":
    outdir=sys.argv[1] if len(sys.argv)>1 else "assets"
    try: stats=fetch()
    except Exception as ex:
        if "--ci" in sys.argv: print("API failed, keeping old SVGs:",ex); sys.exit(1)
        stats=fallback(); print("fallback:",ex)
    os.makedirs(outdir,exist_ok=True)
    for name,t in THEMES.items():
        p=os.path.join(outdir,f"profile-{name}.svg")
        existing=open(p).read() if os.path.exists(p) else ""
        # Preserve locked detailed design (chart/streak/logos/animation);
        # only refresh numbers and guarantee no video poster returns.
        out=update_detailed(existing,stats) if "MASHHOOD ALI" in existing and "The stack" in existing else render(stats,t)
        open(p,"w").write(out); print("wrote",p)
    print({k:v for k,v in stats.items() if k!="days"})
