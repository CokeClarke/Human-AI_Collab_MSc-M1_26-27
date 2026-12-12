"""Build index.html (Capstone Menu, Format A) from the doc's markdown export.
Usage: python3 build.py menu.md out_dir
"""
import re, sys, html, os
import markdown

SRC, OUT = sys.argv[1], sys.argv[2]
md_text = open(SRC, encoding="utf-8").read()
md_text = md_text.replace("\r\n", "\n")

def md(s):
    return markdown.markdown(s, extensions=["tables", "sane_lists"])

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

# ---------- split ----------
lines = md_text.split("\n")
title_line = lines[0]
body = "\n".join(lines[1:])
first_ch = body.index("## Challenge 0:")
glance_i = body.index("## The challenges at a glance")
intro = body[:glance_i]
glance = body[glance_i:first_ch]
rest = body[first_ch:]
cred_i = rest.index("## Credits and License")
chal_txt, credits = rest[:cred_i], rest[cred_i:]

# header meta and notes
intro_parts = re.split(r"\n(?=## )", intro.strip())
head = intro_parts[0]
head_paras = [p.strip() for p in head.split("\n\n") if p.strip()]
meta_line = next(p for p in head_paras if p.startswith("Human & AI"))
licence = next(p for p in head_paras if p.startswith("©"))
errors = next(p for p in head_paras if "note on errors" in p)
meta_bits = [b.strip() for b in re.split(r"[|·]", meta_line) if b.strip()]
version = next((b for b in meta_bits if b.lower().startswith("version")), "")
guide_sections = intro_parts[1:]

# glance table -> short descriptions and real-user flags
glance_rows = {}
for row in glance.split("\n"):
    cells = [c.strip() for c in row.strip().strip("|").split("|")]
    if len(cells) >= 6 and cells[0].isdigit():
        glance_rows[int(cells[0])] = {"build": cells[3], "agentic": cells[4], "test": cells[5]}

# ---------- parse challenges ----------
chals = []
for block in re.split(r"\n(?=## Challenge \d+:)", chal_txt.strip()):
    m = re.match(r"## Challenge (\d+): (.+)", block)
    n, ttl = int(m.group(1)), m.group(2).strip()
    pre, *subs = re.split(r"\n(?=### )", block)
    def field(label):
        mm = re.search(r"\*\*" + label + r":\s*\*\*\s*(.+)", pre)
        return mm.group(1).strip().rstrip(".") if mm else ""
    lead = ""
    for p in pre.split("\n\n")[1:]:
        p = p.strip()
        if p and not p.startswith("**"):
            lead += p + "\n\n"
    secs = {}
    order = []
    for s in subs:
        h, _, txt = s.partition("\n")
        h = h[4:].strip()
        secs[h] = txt.strip()
        order.append(h)
    chals.append(dict(n=n, title=ttl, programme=field("Programme"), tags=field("Tags"),
                      agentic=field("Agentic option"), lead=lead.strip(), secs=secs, order=order))

D_COL = {"Delegation": "#FFB020", "Description": "#2DD4FF", "Discernment": "#B18CFF", "Diligence": "#3EE08F"}
PROG_COL = ["#FFB020", "#2DD4FF", "#B18CFF", "#3EE08F", "#FF5C7A"]
programmes = []
for c in chals:
    if c["programme"] not in programmes:
        programmes.append(c["programme"])
pcol = {p: PROG_COL[i % len(PROG_COL)] for i, p in enumerate(programmes)}

def get(c, prefix):
    for h in c["order"]:
        if h.startswith(prefix):
            return h, c["secs"][h]
    return None, ""

def render_4d(txt):
    out = []
    for row in txt.split("\n"):
        cells = [x.strip() for x in row.strip().strip("|").split("|")]
        if len(cells) == 2 and cells[0] in D_COL:
            col = D_COL[cells[0]]
            out.append(f'<div class="d4" style="--c:{col}"><div class="d4h"><span class="d4b">D</span>{cells[0]}</div><p>{html.escape(cells[1])}</p></div>')
    return '<div class="d4grid">' + "".join(out) + "</div>"

def render_roadmap(txt):
    out = []
    for row in txt.split("\n"):
        cells = [x.strip() for x in row.strip().strip("|").split("|")]
        if len(cells) == 2 and re.match(r"^\d", cells[0]):
            out.append(f'<li><span class="rs">Sessions {html.escape(cells[0])}</span><span>{html.escape(cells[1])}</span></li>')
    out.append('<li class="rfix"><span class="rs">5 to 7</span><span>Prototype 0, then the common steps to the Final Prototype (see <a href="#roadmap">the roadmap</a>)</span></li>')
    return '<ol class="road">' + "".join(out) + "</ol>"

def render_min(txt):
    parts = re.split(r"\n\n(?=\*\*Test with real users\*\*)", txt)
    h = md(parts[0])
    if len(parts) > 1:
        t = parts[1].replace("**Test with real users**", "").strip()
        t = re.sub(r"^\(required at the Final Prototype, recommended before Prototype 0\):\s*", "", t)
        t = t[0].upper() + t[1:]
        h += f'<div class="rut"><div class="rut-h">Test with real users \u00b7 required at the Final Prototype, recommended before Prototype 0</div>{md(t)}</div>'
    return h

def chal_html(c):
    n = c["n"]
    col = pcol[c["programme"]]
    tags = "".join(f'<span class="tag">{html.escape(t.strip())}</span>' for t in c["tags"].split("·") if t.strip())
    g = glance_rows.get(n, {})
    has_test = g.get("test", "No") == "Yes"
    s = [f'<article class="chal" id="challenge-{n}" data-prog="{html.escape(c["programme"])}" data-agentic="{html.escape(g.get("agentic",""))}" data-test="{"yes" if has_test else "no"}">']
    s.append(f'<header class="ch-head"><div class="ch-num" style="--c:{col}">{n}</div><div><div class="ch-prog" style="color:{col}">{html.escape(c["programme"])}</div><h3>{html.escape(c["title"])}</h3><div class="tags">{tags}<span class="tag ag">Agentic: {html.escape(c["agentic"])}</span>{"<span class=\"tag rt\">Real-user test</span>" if has_test else ""}</div></div></header>')
    if c["lead"]:
        s.append(f'<div class="lead">{md(c["lead"])}</div>')
    _, build = get(c, "What you build")
    s.append(f'<div class="build"><div class="lbl">What you build</div>{md(build)}</div>')
    _, prob = get(c, "The problem"); _, user = get(c, "Target user")
    s.append(f'<div class="two"><section><h4>The problem</h4>{md(prob)}</section><section><h4>Target user</h4>{md(user)}</section></div>')
    hmin, tmin = get(c, "Minimum version"); hamb, tamb = get(c, "Ambitious version")
    s.append(f'<div class="two"><section class="box min"><h4>Minimum version <span class="when">Prototype 0 · Session 5</span></h4>{render_min(tmin)}</section>'
             f'<section class="box amb"><h4>Ambitious version <span class="when">Final Prototype · Session 7</span></h4>{md(tamb)}<p class="amb-note">You do not need all of these. One or two, done well, beat five done superficially.</p></section></div>')
    _, ai = get(c, "Where AI fits")
    extra = ""
    if "If you build" in tamb:
        pass
    s.append(f'<section><h4>Where AI fits</h4>{render_4d(ai)}</section>')
    _, data = get(c, "Data you can use"); _, env = get(c, "Environmental angle"); _, outl = get(c, "Suggested outlet")
    s.append(f'<div class="two"><section><h4>Data you can use</h4>{md(data)}</section><section><h4>Environmental angle</h4>{md(env)}<h4>Suggested outlet</h4>{md(outl)}</section></div>')
    _, traps = get(c, "Known traps"); _, road = get(c, "Roadmap")
    s.append(f'<div class="two"><section class="box traps"><h4>Known traps</h4>{md(traps)}</section><section><h4>Roadmap</h4>{render_roadmap(road)}</section></div>')
    s.append('<a class="totop" href="#challenges">↑ Back to all challenges</a></article>')
    return "\n".join(s)

def card_html(c):
    n = c["n"]; g = glance_rows.get(n, {}); col = pcol[c["programme"]]
    has_test = g.get("test", "No") == "Yes"
    return (f'<a class="card" href="#challenge-{n}" data-prog="{html.escape(c["programme"])}" data-agentic="{html.escape(g.get("agentic",""))}" data-test="{"yes" if has_test else "no"}" style="--c:{col}">'
            f'<span class="cn">{n:02d}</span><span class="cp">{html.escape(c["programme"])}</span>'
            f'<span class="ct">{html.escape(c["title"])}</span><span class="cb">{html.escape(g.get("build",""))}</span>'
            f'<span class="cf">{"<i>Real-user test</i>" if has_test else ""}{"<i>Agent: " + html.escape(g.get("agentic","")) + "</i>"}</span></a>')

# ---------- guide sections ----------
nav_ids = {"What this menu is for": "about", "Rules for every entry": "rules", "Bringing your own project": "own",
           "Projects proposed by lecturers": "lecturers", "Choosing a challenge": "choosing",
           "The same roadmap for everyone": "roadmap", "Three routes to a capstone": "routes", "How to read an entry": "read"}
guide_html = []
for sec in guide_sections:
    h, _, txt = sec.partition("\n")
    h = h[3:].strip()
    sid = nav_ids.get(h, slug(h))
    guide_html.append(f'<section class="g" id="{sid}"><h2>{html.escape(h)}</h2>{md(txt.strip())}</section>')

cred_parts = re.split(r"\n(?=## )", credits.strip())
cred_html = "".join(f'<div><h3>{html.escape(p.partition(chr(10))[0][3:].strip())}</h3>{md(p.partition(chr(10))[2].strip())}</div>' for p in cred_parts)

prog_opts = "".join(f'<option value="{html.escape(p)}">{html.escape(p)}</option>' for p in programmes)

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Capstone Menu · Human &amp; AI Collaboration · KEDGE Business School</title>
<meta name="description" content="Capstone Menu for the Human &amp; AI Collaboration course, KEDGE Business School, 2026-2027: 35 challenges across 17 MSc programmes.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Poppins:wght@600;700;800&display=swap" rel="stylesheet">
<style>
:root{{--bg:#0A0F24;--p1:#111833;--p2:#1A2244;--ln:rgba(255,255,255,.12);--tx:#EEF1F8;--soft:#D8DDEA;--mut:#B7BFD1;--dim:#7D869C;
--amber:#FFB020;--cyan:#2DD4FF;--violet:#B18CFF;--green:#3EE08F;--pink:#FF5C7A;--grad:linear-gradient(90deg,#FFB020,#FF5C7A 50%,#B18CFF)}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth;scroll-padding-top:80px}}
body{{margin:0;background:var(--bg);color:var(--soft);font:16px/1.6 Inter,system-ui,sans-serif;-webkit-font-smoothing:antialiased}}
.orbs{{position:fixed;inset:0;z-index:-1;overflow:hidden;pointer-events:none}}
.orb{{position:absolute;border-radius:50%;filter:blur(120px);opacity:.22}}
h1,h2,h3,h4{{font-family:Poppins,sans-serif;color:var(--tx);line-height:1.2}}
a{{color:var(--cyan)}}
.grad{{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}}
nav{{position:sticky;top:0;z-index:10;background:rgba(10,15,36,.82);backdrop-filter:blur(12px);border-bottom:1px solid var(--ln)}}
nav .in{{max-width:1180px;margin:auto;display:flex;align-items:center;gap:22px;padding:14px 24px;overflow-x:auto}}
nav .brand{{font-family:Poppins;font-weight:700;color:var(--tx);white-space:nowrap;margin-right:auto;text-decoration:none}}
nav a.l{{color:var(--mut);text-decoration:none;font-size:14px;white-space:nowrap}} nav a.l:hover{{color:var(--tx)}}
.wrap{{max-width:1180px;margin:auto;padding:0 24px}}
.hero{{padding:90px 0 50px}}
.eyebrow{{color:var(--amber);font-weight:600;letter-spacing:.08em;text-transform:uppercase;font-size:13px}}
.hero h1{{font-size:clamp(40px,7vw,84px);margin:12px 0 10px;font-weight:800}}
.hero .sub{{font-size:clamp(18px,2.4vw,24px);color:var(--tx);font-weight:500;margin:0}}
.hero .meta{{color:var(--mut);margin-top:14px}}
.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:40px 0}}
.stat{{background:var(--p1);border:1px solid var(--ln);border-radius:18px;padding:20px}}
.stat b{{display:block;font-family:Poppins;font-size:34px;color:var(--tx)}}
.stat span{{color:var(--mut);font-size:14px}}
.notes{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
.note{{border:1px solid var(--ln);border-radius:16px;padding:16px 18px;font-size:14px;color:var(--mut);background:rgba(255,255,255,.03)}}
.note p{{margin:0}}
.btns{{display:flex;gap:12px;margin-top:30px;flex-wrap:wrap}}
.btn{{display:inline-block;padding:12px 22px;border-radius:999px;font-weight:600;text-decoration:none;color:#0A0F24;background:var(--grad)}}
.btn.o{{background:transparent;color:var(--tx);border:1px solid var(--ln)}}
.guide{{display:grid;grid-template-columns:1fr;gap:22px;margin:30px 0 70px}}
section.g{{background:var(--p1);border:1px solid var(--ln);border-radius:22px;padding:28px 32px}}
section.g h2{{margin-top:0;font-size:28px}}
section.g h3{{font-size:19px;margin:26px 0 8px;color:var(--amber)}}
table{{width:100%;border-collapse:collapse;font-size:15px;margin:12px 0}}
th,td{{text-align:left;padding:10px 12px;border-bottom:1px solid var(--ln);vertical-align:top}}
th{{color:var(--tx);font-family:Poppins;font-weight:600;font-size:14px;background:rgba(255,255,255,.04)}}
td:first-child{{color:var(--tx);font-weight:500}}
.tw{{overflow-x:auto}}
#challenges{{padding-top:20px}}
.sec-h{{font-size:clamp(30px,4vw,44px);margin:0 0 8px}}
.filters{{display:flex;gap:12px;flex-wrap:wrap;margin:22px 0}}
  .filters input[type=search],.filters select{{background:var(--p1);color:var(--tx);border:1px solid var(--ln);border-radius:12px;padding:11px 14px;font:inherit;font-size:15px}}
.filters input[type=search]{{flex:1;min-width:220px}}
.filters input[type=checkbox]{{accent-color:#FFB020;width:16px;height:16px}}
.filters label{{display:flex;align-items:center;gap:8px;padding:11px 14px!important;color:var(--mut);font-size:14px;background:var(--p1);border:1px solid var(--ln);border-radius:12px;padding:0 14px}}
.count{{color:var(--dim);font-size:14px;margin-bottom:14px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px;margin-bottom:70px}}
.card{{display:flex;flex-direction:column;gap:6px;text-decoration:none;background:var(--p1);border:1px solid var(--ln);border-radius:18px;padding:18px;transition:.2s;position:relative;overflow:hidden}}
.card::before{{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--c)}}
.card:hover{{transform:translateY(-3px);border-color:var(--c);background:var(--p2)}}
.cn{{font-family:Poppins;font-weight:800;font-size:22px;color:var(--c)}}
.cp{{font-size:12px;color:var(--dim);text-transform:uppercase;letter-spacing:.04em}}
.ct{{font-family:Poppins;font-weight:600;color:var(--tx);font-size:17px;line-height:1.3}}
.cb{{color:var(--mut);font-size:14px}}
.cf{{display:flex;gap:6px;flex-wrap:wrap;margin-top:auto;padding-top:6px}}
.cf i{{font-style:normal;font-size:11px;border:1px solid var(--ln);border-radius:999px;padding:2px 9px;color:var(--mut)}}
.chal{{background:var(--p1);border:1px solid var(--ln);border-radius:26px;padding:34px 36px;margin:0 0 34px}}
.ch-head{{display:flex;gap:22px;align-items:flex-start;margin-bottom:18px}}
.ch-num{{flex:none;width:72px;height:72px;border-radius:20px;border:2px solid var(--c);background:color-mix(in srgb,var(--c) 14%,transparent);color:var(--c);display:flex;align-items:center;justify-content:center;font-family:Poppins;font-weight:800;font-size:32px}}
.ch-prog{{font-size:13px;font-weight:600;text-transform:uppercase;letter-spacing:.05em}}
.ch-head h3{{font-size:clamp(24px,3vw,34px);margin:4px 0 10px}}
.tags{{display:flex;flex-wrap:wrap;gap:8px}}
.tag{{font-size:12.5px;border:1px solid var(--ln);border-radius:999px;padding:3px 11px;color:var(--mut)}}
.tag.ag{{border-color:rgba(177,140,255,.5);color:#CDB9FF}}
.tag.rt{{border-color:rgba(62,224,143,.5);color:#8FF0BE}}
.lead{{color:var(--mut);font-style:italic}}
.build{{background:linear-gradient(90deg,rgba(255,176,32,.12),rgba(177,140,255,.12));border:1px solid rgba(255,176,32,.35);border-radius:16px;padding:16px 20px;margin:16px 0 8px;color:var(--tx);font-size:17px}}
.build p{{margin:0}} .lbl{{font-size:12px;color:var(--amber);text-transform:uppercase;letter-spacing:.08em;font-weight:600;margin-bottom:4px}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:26px}}
.chal h4{{font-size:17px;margin:24px 0 8px;display:flex;flex-wrap:wrap;gap:10px;align-items:baseline}}
.when{{font-family:Inter;font-weight:500;font-size:12px;color:var(--dim);text-transform:uppercase;letter-spacing:.05em}}
.box{{background:rgba(255,255,255,.03);border:1px solid var(--ln);border-radius:16px;padding:4px 20px 12px;margin-top:18px}}
.box.min{{border-color:rgba(45,212,255,.35)}} .box.amb{{border-color:rgba(177,140,255,.35)}} .box.traps{{border-color:rgba(255,92,122,.35)}}
.box h4{{margin-top:16px}}
.amb-note{{margin:12px 0 4px;padding:10px 14px;border-radius:10px;background:rgba(177,140,255,.12);color:#E2D7FF;font-weight:500;font-size:15px}}
.chal ul{{padding-left:20px;margin:6px 0}} .chal li{{margin:4px 0}}
.rut{{border-left:3px solid var(--green);background:rgba(62,224,143,.08);border-radius:0 10px 10px 0;padding:10px 14px;margin:12px 0 6px;font-size:15px}}
.rut-h{{color:var(--green);font-weight:600;font-size:13px;text-transform:uppercase;letter-spacing:.05em}}
.rut p{{margin:4px 0 0}}
.d4grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}
.d4{{border:1px solid color-mix(in srgb,var(--c) 45%,transparent);background:color-mix(in srgb,var(--c) 8%,transparent);border-radius:16px;padding:14px}}
.d4h{{font-family:Poppins;font-weight:700;color:var(--c);display:flex;align-items:center;gap:8px}}
.d4b{{width:28px;height:28px;border-radius:8px;border:2px solid var(--c);display:inline-flex;align-items:center;justify-content:center;font-size:15px}}
.d4 p{{font-size:14.5px;margin:8px 0 0}}
.road{{list-style:none;padding:0;margin:8px 0;border-left:2px solid var(--ln)}}
.road li{{position:relative;padding:0 0 14px 20px;display:flex;flex-direction:column}}
.road li::before{{content:"";position:absolute;left:-7px;top:6px;width:12px;height:12px;border-radius:50%;background:var(--cyan)}}
.road li.rfix::before{{background:var(--violet)}}
.rs{{font-size:12px;color:var(--cyan);font-weight:600;text-transform:uppercase;letter-spacing:.05em}}
.road li.rfix .rs{{color:var(--violet)}}
.totop{{display:inline-block;margin-top:14px;font-size:14px;text-decoration:none;color:var(--mut)}}
footer{{border-top:1px solid var(--ln);margin-top:40px;padding:40px 0 60px;color:var(--dim);font-size:14px}}
footer .cr{{display:grid;grid-template-columns:1fr 1fr;gap:30px}}
footer h3{{font-size:16px;color:var(--mut)}}
.hidden{{display:none!important}}
@media (max-width:860px){{.two,.notes,footer .cr{{grid-template-columns:1fr}}.d4grid{{grid-template-columns:1fr 1fr}}.stats{{grid-template-columns:1fr 1fr}}.chal{{padding:24px 20px}}section.g{{padding:22px}}}}
@media (max-width:520px){{.d4grid{{grid-template-columns:1fr}}.ch-head{{flex-direction:column}}}}
@media print{{nav,.filters,.cards,.orbs,.totop,.btns{{display:none}}body{{background:#fff;color:#000}}}}
</style>
</head>
<body>
<div class="orbs"><div class="orb" style="width:620px;height:620px;background:#FFB020;left:-200px;top:-160px"></div><div class="orb" style="width:640px;height:640px;background:#B18CFF;right:-220px;top:30%"></div><div class="orb" style="width:560px;height:560px;background:#2DD4FF;left:20%;bottom:-260px"></div></div>
<nav><div class="in"><a class="brand" href="#top"><span class="grad">Human &amp; AI</span> Collaboration</a>
<a class="l" href="../">Course home</a><a class="l" href="#about">About</a><a class="l" href="#rules">Rules</a><a class="l" href="#own">Own project</a><a class="l" href="#lecturers">Lecturer projects</a><a class="l" href="#choosing">Choosing</a><a class="l" href="#roadmap">Roadmap</a><a class="l" href="#challenges">Challenges</a></div></nav>
<div class="wrap" id="top">
<header class="hero">
<div class="eyebrow">KEDGE Business School · 2026-2027 · Full-time MSc programmes</div>
<h1><span class="grad">Capstone Menu</span></h1>
<p class="sub">Human &amp; AI Collaboration: Think, Learn and Co-work with AI</p>
<p class="meta">January to February 2027 · Course Designer &amp; Lead Instructor: Jorge Clarke · {html.escape(version)}</p>
<div class="stats"><div class="stat"><b>35</b><span>challenges, including one worked example</span></div><div class="stat"><b>17</b><span>MSc programmes as sources of inspiration</span></div><div class="stat"><b>S5</b><span>Prototype 0: a working minimum version</span></div><div class="stat"><b>S7</b><span>Final Prototype: presentation and live demo</span></div></div>
<div class="notes"><div class="note">{md(licence)}</div><div class="note">{md(errors)}</div></div>
<div class="btns"><a class="btn" href="#challenges">Browse the challenges</a><a class="btn o" href="#challenge-0">Read Challenge 0 first</a></div>
</header>
<div class="guide">
{''.join(guide_html)}
</div>
<section id="challenges">
<h2 class="sec-h">The <span class="grad">challenges</span></h2>
<p>Any team can choose any challenge. The programme only shows where the idea comes from. One team per challenge per section.</p>
<div class="filters"><input id="q" type="search" placeholder="Search a title, a topic or a tool..."><select id="prog"><option value="">All programmes</option>{prog_opts}</select>
<label><input type="checkbox" id="rt"> Real-user test only</label><label><input type="checkbox" id="ag"> Agentic possible</label></div>
<div class="count" id="count"></div>
<div class="cards" id="cards">{''.join(card_html(c) for c in chals)}</div>
{''.join(chal_html(c) for c in chals)}
</section>
</div>
<footer><div class="wrap"><div class="cr">{cred_html}</div></div></footer>
<script>
const q=document.getElementById('q'),pr=document.getElementById('prog'),rt=document.getElementById('rt'),ag=document.getElementById('ag');
const cards=[...document.querySelectorAll('.card')],arts=[...document.querySelectorAll('.chal')];
function f(){{const s=q.value.trim().toLowerCase();let n=0;
 arts.forEach((a,i)=>{{const c=cards[i];const ok=(!pr.value||a.dataset.prog===pr.value)&&(!rt.checked||a.dataset.test==='yes')&&(!ag.checked||!/not a natural/i.test(a.dataset.agentic))&&(!s||a.textContent.toLowerCase().includes(s));
 c.classList.toggle('hidden',!ok);a.classList.toggle('hidden',!ok);if(ok)n++;}});
 document.getElementById('count').textContent=n+' of '+arts.length+' challenges shown';}}
[q,pr,rt,ag].forEach(e=>e.addEventListener('input',f));f();
window.addEventListener('hashchange',()=>{{const t=document.querySelector(location.hash);if(t&&t.classList.contains('hidden')){{q.value='';pr.value='';rt.checked=ag.checked=false;f();t.scrollIntoView();}}}});
</script>
</body>
</html>
"""
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)
print("challenges", len(chals), "programmes", len(programmes), "guide", len(guide_html), "glance", len(glance_rows))
