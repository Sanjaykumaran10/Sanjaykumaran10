#!/usr/bin/env python3
"""Render profile graphics from public GitHub data using only the stdlib."""
import argparse, collections, datetime as dt, hashlib, html, json, math, os, pathlib, re, urllib.request

ROOT=pathlib.Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
USERNAME='Sanjaykumaran10'
BG='#0c1826'; BORDER='#254757'; TEXT='#e4eef7'; MUTED='#9bb4c5'; ACCENT='#5de4c9'
COLORS={'Java':'#ed9a55','HTML':'#f07c64','Python':'#63b8f7','TypeScript':'#6f8dff','C++':'#d28bdf','Kotlin':'#ad91ff','JavaScript':'#f7d56b','CSS':'#8e9eff','Go':'#5ecddb','Rust':'#e68f70'}
def esc(s): return html.escape(str(s), quote=True)
def text(x,y,value,size=15,color=TEXT,weight=400,extra=''):
    return f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}" {extra}>{esc(value)}</text>'
def panel(w,h,title,desc,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{esc(title)}</title><desc>{esc(desc)}</desc><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="15" fill="{BG}" stroke="{BORDER}"/>{body}</svg>\n'
def save(name,content):
    path=ASSETS/name
    if not path.exists() or path.read_text()!=content:
        path.write_text(content)
def chip(x,y,n,label):
    return text(x,y,n,29,ACCENT,700)+text(x,y+24,label,13,MUTED)
def render_activity(data):
    days=data.get('days')
    total=sum(d['count'] for d in days) if days is not None else '—'
    active=sum(d['count']>0 for d in days) if days is not None else '—'
    parts=[text(26,36,'Activity overview',20,TEXT,700),
           text(894,35,data.get('updated',''),12,MUTED,extra='text-anchor="end"')]
    for i,(n,label) in enumerate([(data['repos'],'Public repositories'),(data['stars'],'Repository stars'),(total,'Visible contributions'),(active,'Active days')]):
        x=26+i*226
        parts.append(chip(x,83,n,label))
        if i: parts.append(f'<path d="M{x-15} 56v53" stroke="{BORDER}"/>')
    save('activity.svg',panel(920,130,'GitHub activity overview','Public repository count, stars, contributions and active days. Updated '+data.get('updated',''),''.join(parts)))
def poly(points, color, stroke='none'):
    pts=' '.join(f'{x:.1f},{y:.1f}' for x,y in points)
    return f'<polygon points="{pts}" fill="{color}" stroke="{stroke}" stroke-width=".5"/>'
def render_city(data):
    days=data.get('days')
    parts=[text(26,37,'Contribution city',22,TEXT,700),text(26,60,'Daily activity visible to the public GitHub API.',13,MUTED)]
    if days is None:
        parts.extend([text(460,147,'Awaiting the first GitHub refresh',20,ACCENT,700,extra='text-anchor="middle"'),text(460,176,'The city is generated from real contribution data.',13,MUTED,extra='text-anchor="middle"')])
        save('city.svg',panel(920,220,'Contribution city','Awaiting first refresh; no simulated data.', ''.join(parts)))
        return
    days=sorted(days,key=lambda d:d['date'])
    if not days: raise ValueError('Contribution calendar was empty')
    total=sum(d['count'] for d in days)
    peak=max(d['count'] for d in days)
    active=sum(d['count']>0 for d in days)
    parts.extend([text(26,117,f'{total:,}',33,ACCENT,700),text(26,140,'Contributions',13,MUTED),
                  text(26,187,str(active),23,TEXT,700),text(26,207,'Active days',12,MUTED),
                  text(26,249,str(peak),23,TEXT,700),text(26,269,'Busiest day',12,MUTED)])
    first=dt.date.fromisoformat(days[0]['date'])
    start=first-dt.timedelta(days=(first.weekday()+1)%7)
    bounds=[]
    for day in days:
        when=dt.date.fromisoformat(day['date']); delta=(when-start).days
        c,r=divmod(delta,7)
        # Tilt the grid so its two axes have distinct slopes.
        x=250+c*11.0+r*6.3
        y=235+c*1.95-r*5.3
        n=day['count']
        h=0 if n==0 else 5+75*math.sqrt(n/max(peak,1))
        bounds.append((y,x,n,h,day['date']))
    for y,x,n,h,date in sorted(bounds):
        A=(x,y-h); B=(x+9.2,y+1.6-h); C=(x+14.6,y-2.9-h); D=(x+5.4,y-4.5-h)
        shade=0 if n==0 else min(1,math.sqrt(n/max(peak,1)))
        top='#1b3741' if not n else '#53e2c2' if shade>.42 else '#2fa9a0'
        front='#176b72' if shade>.42 else '#18545c'; right='#10434f'
        if h:
            parts.append(poly([A,B,(B[0],B[1]+h),(A[0],A[1]+h)],front))
            parts.append(poly([B,C,(C[0],C[1]+h),(B[0],B[1]+h)],right))
        parts.append(poly([A,B,C,D],top,'#102b35'))
    parts += [text(26,365,f"{days[0]['date']}  —  {days[-1]['date']}",12,MUTED),
              text(894,365,'Height scales with daily contribution count',12,MUTED,extra='text-anchor="end"')]
    save('city.svg',panel(920,390,'Contribution city',f'{total} contributions over {len(days)} days; each bar represents one day.', ''.join(parts)))
def render_languages(data):
    ordered=sorted(data['languages'].items(),key=lambda p:(-p[1],p[0]))
    total=sum(v for _,v in ordered)
    parts=[text(26,37,'Language stack',21,TEXT,700),text(26,62,'Primary languages across public, original code repositories',13,MUTED)]
    if not total:
        parts.append(text(26,105,'No public repositories with a primary language.',15,MUTED))
        save('languages.svg',panel(920,130,'Language stack','No public language data',''.join(parts))); return
    offset=26
    for lang,n in ordered:
        w=868*n/total
        parts.append(f'<rect x="{offset:.2f}" y="82" width="{w:.2f}" height="12" rx="2" fill="{COLORS.get(lang,"#60b8ba")}"/>'); offset+=w
    for i,(lang,n) in enumerate(ordered):
        col=i%3; row=i//3; x=26+col*296; y=127+row*28
        parts.extend([f'<circle cx="{x+5}" cy="{y-5}" r="5" fill="{COLORS.get(lang,"#60b8ba")}"/>',text(x+18,y,lang,14,TEXT,600),
                      text(x+270,y,f'{n}/{total}  ·  {n/total:.0%}',13,MUTED,extra='text-anchor="end"')])
    height=120+math.ceil(len(ordered)/3)*28
    save('languages.svg',panel(920,height,'Language stack','Repository counts by GitHub primary language.', ''.join(parts)))
PROJECTS=[
('swarail','SwaRail','Railway journey and reservations','Java · Spring Boot · PostgreSQL','SOURCE','#6ad9e5','rail'),
('fabflow','FabFlow','Interactive chip manufacturing explorer','Animations · Semiconductor processes','LIVE DEMO','#a6a8ff','chip'),
('patternpath','PatternPath','Java DSA roadmap and practice','DSA · Patterns · Problems','LIVE DEMO','#6de5b4','code'),
('design-atlas','Design Atlas','System design learning and labs','LLD · HLD · Interviews','LIVE DEMO','#b99bff','network'),
('save365','Save365','Offline savings challenge tracker','Android · Kotlin','SOURCE','#72e0a4','wallet'),
('moodmix','MoodMix','Mood-based activity discovery','Android · Java','SOURCE','#f2b58e','spark'),
('voicefold','Voicefold','Audio recordings and organized notes','Android · Audio','DOWNLOAD','#70cfea','mic'),
('packetpath','PacketPath','Network concepts and simulations','Networking · Interactive labs','LIVE DEMO','#6de5d3','network')]
ICONS={
'rail':'<rect x="8" y="6" width="25" height="25" rx="6"/><path d="M8 19h25M15 31l-5 7m16-7 5 7M14 35h13"/><circle cx="15" cy="25" r="1"/><circle cx="26" cy="25" r="1"/>',
'chip':'<rect x="10" y="10" width="23" height="23" rx="3"/><rect x="16" y="16" width="11" height="11"/><path d="M15 4v6m7-6v6m7-6v6M15 33v6m7-6v6m7-6v6M4 15h6m-6 7h6m-6 7h6m23-14h6m-6 7h6m-6 7h6"/>',
'code':'<path d="m13 12-9 10 9 10m17-20 9 10-9 10m-6-22-6 24"/>',
'network':'<rect x="15" y="4" width="13" height="11" rx="2"/><rect x="3" y="29" width="13" height="10" rx="2"/><rect x="27" y="29" width="13" height="10" rx="2"/><path d="M21.5 15v7M9.5 29v-7h24v7"/>',
'wallet':'<rect x="5" y="10" width="33" height="25" rx="5"/><path d="M5 15V9l27-5v6M38 19H27a5 5 0 0 0 0 10h11"/><circle cx="29" cy="24" r="1"/>',
'spark':'<path d="M22 4l4 13 13 5-13 4-4 13-4-13-13-4 13-5ZM35 5v10m-5-5h10"/>',
'mic':'<rect x="15" y="4" width="13" height="23" rx="6"/><path d="M9 21v2a12.5 12.5 0 0 0 25 0v-2M21.5 35.5V41m-8 0h16"/>'}
def render_projects():
    for slug,title,desc,tech,link,accent,icon in PROJECTS:
        body=(f'<rect x="1" y="1" width="438" height="134" rx="12" fill="{BG}" stroke="{BORDER}"/>'
              f'<path d="M1 29V15Q1 1 15 1h64" fill="none" stroke="{accent}" stroke-width="2"/>'
              f'<rect x="18" y="20" width="54" height="54" rx="11" fill="#142b3c"/>'
              f'<g transform="translate(24 26)" stroke="{accent}" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>'
              +text(86,37,title,21,TEXT,700)+text(86,60,desc,13,MUTED)+text(18,105,tech,13,accent,600)
              +text(422,105,link+'  →',11,MUTED,700,extra='text-anchor="end"'))
        save(slug+'.svg',f'<svg xmlns="http://www.w3.org/2000/svg" width="440" height="136" viewBox="0 0 440 136" role="img"><title>{esc(title)}</title><desc>{esc(desc)}</desc>{body}</svg>\n')
def api(url,token=None,payload=None):
    headers={'Accept':'application/vnd.github+json','User-Agent': 'profile-dashboard'}
    if token: headers['Authorization']='Bearer '+token
    if payload is not None: headers['Content-Type']='application/json'
    req=urllib.request.Request(url, headers=headers, data=json.dumps(payload).encode() if payload is not None else None)
    with urllib.request.urlopen(req,timeout=35) as res: return json.load(res)
def fetch():
    token=os.environ.get('GITHUB_TOKEN')
    if not token: raise RuntimeError('GITHUB_TOKEN is needed for contribution data')
    # Explicitly public repository metadata only; no private repository names or source.
    repos=[]
    for page in range(1,101):
        url=f'https://api.github.com/users/{USERNAME}/repos?type=owner&per_page=100&page={page}'
        # Authenticate to avoid shared-runner rate limits; filter public metadata below.
        items=api(url,token)
        repos.extend(r for r in items if not r.get('private') and r.get('owner',{}).get('login','').lower()==USERNAME.lower())
        if len(items)<100: break
    langs=collections.Counter(r['language'] for r in repos if r.get('language') and not r.get('fork') and not r.get('archived') and r['name'].lower()!=USERNAME.lower())
    query='''query($login:String!) { user(login:$login) { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }'''
    response=api('https://api.github.com/graphql',token,{'query':query,'variables':{'login':USERNAME}})
    if response.get('errors'): raise RuntimeError('GitHub contribution query failed: '+str(response['errors']))
    calendar=response['data']['user']['contributionsCollection']['contributionCalendar']
    days=[{'date':d['date'],'count':int(d['contributionCount'])} for w in calendar['weeks'] for d in w['contributionDays']]
    if not days or sum(d['count'] for d in days)!=calendar['totalContributions']: raise RuntimeError('Incomplete contribution calendar')
    return {'repos':len(repos),'stars':sum(r['stargazers_count'] for r in repos),'languages':dict(langs),'days':days,'updated':dt.datetime.now(dt.timezone.utc).date().isoformat()}
def publish_versioned_cards():
    """Use content-addressed paths so GitHub's image cache never serves old cards."""
    readme=ROOT/'README.md'
    source=readme.read_text()
    for name in ('activity','city','languages'):
        canonical=ASSETS/(name+'.svg')
        digest=hashlib.sha256(canonical.read_bytes()).hexdigest()[:12]
        versioned=ASSETS/f'{name}-{digest}.svg'
        if not versioned.exists(): versioned.write_bytes(canonical.read_bytes())
        for old in ASSETS.glob(f'{name}-*.svg'):
            if old!=versioned and re.fullmatch(rf'{name}-[0-9a-f]{{12}}\.svg',old.name):
                old.unlink()
        source=re.sub(rf'\./assets/{name}(?:-[0-9a-f]{{12}})?\.svg',f'./assets/{versioned.name}',source)
    if source!=readme.read_text(): readme.write_text(source)

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--data',type=pathlib.Path); args=parser.parse_args()
    data=json.loads(args.data.read_text()) if args.data else fetch()
    ASSETS.mkdir(exist_ok=True)
    render_activity(data); render_city(data); render_languages(data); render_projects(); publish_versioned_cards()
if __name__=='__main__': main()
