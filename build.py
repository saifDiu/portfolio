#!/usr/bin/env python3
"""Build the static portfolio into _site/.

Standard library only. Usage:
    python3 build.py              # build into _site/
    python3 build.py --serve      # build, then preview at http://127.0.0.1:4321 (PORT=… to change)
"""
import datetime
import html
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
OUT = ROOT / "_site"
SITE = json.loads((CONTENT / "data/site.json").read_text())
YEAR = datetime.date.today().year
# Sub-folder the site is served from, e.g. "/portfolio" on username.github.io/portfolio/.
# Empty on a custom domain. The GitHub workflow sets it automatically.
BASE = os.environ.get("BASE_PATH", "").rstrip("/")
e = html.escape


def load(name):
    return json.loads((CONTENT / "data" / f"{name}.json").read_text())


PROJECTS = load("projects")
TUTORIALS = load("tutorials")
CERTS = load("certifications")
EXPERIENCE = load("experience")


def load_posts():
    posts = []
    for f in (CONTENT / "blog").glob("*.html"):
        raw = f.read_text()
        m = re.match(r"\s*<!--(.*?)-->\s*", raw, re.S)
        meta = json.loads(m.group(1))
        body = raw[m.end():]
        words = len(re.sub(r"<[^>]+>", " ", body).split())
        meta["minutes"] = max(2, round(words / 220))
        meta["body"] = body
        text = ""
        for para in re.findall(r"<p>(.*?)</p>", body, re.S):
            text = (text + " " + html.unescape(re.sub(r"<[^>]+>", "", para)).strip()).strip()
            if len(text) >= 140:
                break
        text = meta.get("excerpt") or meta.get("subtitle") or text
        meta["excerpt"] = text if len(text) <= 220 else text[:217].rsplit(" ", 1)[0] + "…"
        meta["iso"] = datetime.datetime.strptime(meta["date"], "%d %b %Y").date().isoformat()
        posts.append(meta)
    posts.sort(key=lambda p: (p["iso"], p.get("order", 0)), reverse=True)
    return posts


POSTS = load_posts()
CAL_ATTRS = (f'data-cal-link="{e(SITE["cal_link"])}" data-cal-namespace="30min" '
             'data-cal-config=\'{"layout":"month_view","useSlotsViewOnSmallScreen":"true"}\'')
ARROW = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"></path></svg>')
URLS = []  # for sitemap


# ---------------------------------------------------------------- layout
def head(title, desc, path, image=None, extra=""):
    url = SITE["url"] + path
    img = SITE["url"] + (image or "/assets/img/og.png")
    ga = SITE.get("google_analytics")
    ga_tag = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script>\n'
              f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}"
              f"gtag('js',new Date());gtag('config','{ga}');</script>") if ga else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#EEF0E9">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="preload" href="/assets/fonts/geist-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/geist-mono-latin.woff2" as="font" type="font/woff2" crossorigin>
<script>document.documentElement.classList.add("js")</script>
<link rel="stylesheet" href="/assets/css/site.css">
{ga_tag}
<script>
(function (C, A, L) {{ let p = function (a, ar) {{ a.q.push(ar); }}; let d = C.document; C.Cal = C.Cal || function () {{ let cal = C.Cal; let ar = arguments; if (!cal.loaded) {{ cal.ns = {{}}; cal.q = cal.q || []; d.head.appendChild(d.createElement("script")).src = A; cal.loaded = true; }} if (ar[0] === L) {{ const api = function () {{ p(api, arguments); }}; const namespace = ar[1]; api.q = api.q || []; if(typeof namespace === "string"){{cal.ns[namespace] = cal.ns[namespace] || api;p(cal.ns[namespace], ar);p(cal, ["initNamespace", namespace]);}} else p(cal, ar); return;}} p(cal, ar); }}; }})(window, "https://app.cal.com/embed/embed.js", "init");
Cal("init", "30min", {{origin:"https://app.cal.com"}});
Cal.config = Cal.config || {{}};
Cal.config.forwardQueryParams = true;
Cal.ns["30min"]("ui", {{"hideEventTypeDetails":false,"layout":"month_view"}});
</script>
{extra}
</head>
"""


NAV = [("/projects/", "Projects"), ("/experience/", "Experience"), ("/blog/", "Blog"), ("/tools/", "Tools")]


def header(path):
    links = "".join(
        f'<a href="{h}"{" aria-current=\"page\"" if path.startswith(h) else ""}>{t}</a>' for h, t in NAV)
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
<a class="logo" href="/"><i></i>saif.islam</a>
<nav class="site-nav" aria-label="Main">{links}<a class="btn-dark" href="/#talk">Discuss a project</a></nav>
</header>"""


def footer():
    return f"""<footer class="site-footer"><div class="wrap">
<span>© {YEAR} Saif Islam · Dhaka · Dubai</span>
<nav aria-label="Site"><a href="/projects/">Projects</a><a href="/experience/">Experience</a><a href="/certifications/">Certifications</a><a href="/tutorials/">Tutorials</a><a href="/blog/">Blog</a><a href="/tools/">Tools</a></nav>
<nav aria-label="Social"><a href="{SITE['linkedin']}" rel="me noopener" target="_blank">LinkedIn</a><a href="{SITE['github']}" rel="me noopener" target="_blank">GitHub</a><a href="{SITE['fiverr']}" rel="noopener" target="_blank">Fiverr</a></nav>
</div></footer>"""


def cta_band(title="Have a similar challenge?", text="Tell me what’s broken or what you want to build. You get a clear plan and an honest estimate."):
    return f"""<section class="band"><div class="wrap band-inner">
<div style="display:flex;flex-direction:column;gap:10px;max-width:640px"><h2 class="h2">{e(title)}</h2><p class="lead" style="font-size:17px">{e(text)}</p></div>
<div style="display:flex;flex-wrap:wrap;gap:12px"><button type="button" class="btn-dark" {CAL_ATTRS}>Book a free 30-min call</button><a class="btn-ghost" href="/#talk">Send a project brief</a></div>
</div></section>"""


def page(path, title, desc, main, image=None, scripts="", sitemap=True, priority="0.7"):
    doc = (head(title, desc, path, image) +
           f'<body>\n<div class="page">\n{header(path)}\n<main id="main">\n{main}\n</main>\n{footer()}\n</div>\n{scripts}</body>\n</html>\n')
    write(path, doc)
    if sitemap:
        URLS.append((path, priority))


def write(path, doc):
    target = OUT / path.lstrip("/")
    if path.endswith("/"):
        target = target / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(doc)


def hero(eyebrow, title, lead="", back=None):
    b = f'<a class="back" href="{back[0]}">← {e(back[1])}</a>' if back else ""
    lead_html = f'<p class="lead">{e(lead)}</p>' if lead else ""
    return f'<div class="wrap"><div class="hero">{b}<span class="eyebrow">{e(eyebrow)}</span><h1 class="h1">{e(title)}</h1>{lead_html}</div></div>'


# ---------------------------------------------------------------- home
MONO = "font-family: 'Geist Mono', monospace"
RIBBON = ('<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#F08A64" stroke-width="2" stroke-linecap="round" '
          'stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="9" r="6"></circle><path d="M8.5 14L7 22l5-3 5 3-1.5-8"></path></svg>')


def home():
    t = (CONTENT / "home.html").read_text()
    creds = "\n".join(f"""<div style="background: #F8F9F5; border: 1px solid #D5DACF; border-radius: 18px; padding: 20px 22px; display: flex; align-items: center; gap: 18px">
<span style="width: 52px; height: 52px; border-radius: 14px; background: #18211C; display: flex; align-items: center; justify-content: center; flex: none">{RIBBON}</span>
<div style="flex: 1; display: flex; flex-direction: column; line-height: 1.35"><span style="font-weight: 600; font-size: 18px">{e(c['name'])}</span><span style="font-size: 14px; color: #4A554E">{e(c['issuer'])} · {c['date'][:4]}</span></div>
<a href="{e(c['url'] or '/certifications/')}"{' target="_blank" rel="noopener"' if c['url'] else ''} style="font-size: 14px; font-weight: 600; min-height: 44px; display: inline-flex; align-items: center">{'Verify' if c['url'] else 'Details'}</a>
</div>""" for c in CERTS[:3])
    t1, t2, t3 = TUTORIALS[0], TUTORIALS[2], TUTORIALS[4]
    courses = f"""<a href="{t1['url']}" target="_blank" rel="noopener" style="background: #18211C; color: #EEF0E9; border-radius: 18px; padding: 26px; text-decoration: none; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap"><span style="{MONO}; font-size: 12px; color: #F08A64">TECHNICAL · RECORDED</span><span style="{MONO}; font-size: 12px; color: #A9B3AB">Free on YouTube</span></div>
<span style="font-family: Geist, sans-serif; font-weight: 700; font-size: 26px; line-height: 1.15; letter-spacing: -0.03em">Odoo development crash course</span>
<span style="font-size: 15px; color: #C9D0C6">Odoo module development, step by step: set up, build and ship your first custom module.</span>
<span style="font-weight: 600; color: #F08A64; font-size: 15px; padding-top: 6px">Watch the course</span>
</a>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(200px, 100%), 1fr)); gap: 12px">""" + "".join(
        f"""
<a href="{t['url']}" target="_blank" rel="noopener" style="background: #F8F9F5; border: 1px solid #D5DACF; border-radius: 18px; padding: 22px; text-decoration: none; display: flex; flex-direction: column; gap: 8px">
<span style="{MONO}; font-size: 12px; color: #4A554E">BEGINNER · VIDEO</span>
<span style="font-family: Geist, sans-serif; font-weight: 600; font-size: 19px; line-height: 1.2; letter-spacing: -0.02em; color: #18211C">{e(t['title'])}</span>
</a>""" for t in (t2, t3)) + "\n</div>"
    p0, rest = POSTS[0], POSTS[1:4]
    notes = f"""<a href="/blog/{p0['slug']}/" style="flex: 1 1 440px; background: #18211C; color: #EEF0E9; border-radius: 24px; padding: 36px; text-decoration: none; display: flex; flex-direction: column; gap: 18px; justify-content: space-between; min-height: 340px; box-sizing: border-box">
<div style="display: flex; flex-direction: column; gap: 18px">
<span style="{MONO}; font-size: 12px; color: #A9B3AB; letter-spacing: 0.06em">LATEST NOTE · {e(p0['category'].upper())} · {p0['minutes']} MIN READ</span>
<span style="font-family: Geist, sans-serif; font-weight: 800; font-size: clamp(28px, 2.8vw, 38px); line-height: 1.08; letter-spacing: -0.02em">{e(p0['title'])}</span>
<span style="font-size: 17px; color: #C9D0C6">{e(p0['excerpt'])}</span>
</div>
<span style="font-weight: 600; color: #F08A64; display: inline-flex; align-items: center; gap: 8px">Read the note
{ARROW}</span>
</a>
<div style="flex: 1 1 380px; display: flex; flex-direction: column">""" + "".join(
        f"""
<a href="/blog/{p['slug']}/" style="text-decoration: none; padding: 22px 0; border-top: {'1.5px solid #18211C' if i == 0 else '1px solid #C9CFC2'};{' border-bottom: 1px solid #C9CFC2;' if i == len(rest) - 1 else ''} display: flex; flex-direction: column; gap: 6px">
<span style="{MONO}; font-size: 12px; color: #4A554E; letter-spacing: 0.06em">{e(p['category'].replace('Odoo ', '').upper())} · {p['minutes']} MIN</span>
<span style="font-family: Geist, sans-serif; font-weight: 600; font-size: 22px; line-height: 1.25; color: #18211C">{e(p['title'])}</span>
</a>""" for i, p in enumerate(rest)) + f"""
<a href="/blog/" style="padding-top: 18px; font-weight: 600; font-size: 15px; display: inline-flex; align-items: center; gap: 8px; min-height: 44px">All notes
{ARROW}</a>
</div>"""
    tool = f"""<a href="/tools/odoo-install-script/" style="background: #F8F9F5; border: 1px solid #D5DACF; border-radius: 20px; padding: 26px; text-decoration: none; display: flex; flex-direction: column; gap: 12px">
<div style="display: flex; justify-content: space-between; align-items: center"><span style="width: 44px; height: 44px; border-radius: 12px; background: #DDE3D6; display: flex; align-items: center; justify-content: center"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#18211C" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="2"></rect><path d="M6 9l3 3-3 3M12 15h6"></path></svg></span><span style="{MONO}; font-size: 11px; color: #18211C; background: #F08A64; padding: 3px 10px; border-radius: 999px">LIVE · FREE</span></div>
<span style="font-family: Geist, sans-serif; font-weight: 600; font-size: 20px; color: #18211C">Odoo install script generator</span>
<span style="font-size: 15px; color: #3F4A43">A production Docker install script for Odoo 17–19, pre-tuned for your OS and server specs.</span>
</a>"""
    for k, v in {"CREDENTIALS": creds, "COURSES": courses, "NOTES": notes, "TOOL_CARDS": tool,
                 "EMAIL": SITE["email"], "LINKEDIN": SITE["linkedin"], "GITHUB": SITE["github"],
                 "FIVERR": SITE["fiverr"], "CAL_ATTRS": CAL_ATTRS, "YEAR": str(YEAR)}.items():
        t = t.replace("{{" + k + "}}", v)
    t = t.replace("<form data-brief ", f'<form data-brief data-to="{e(SITE["email"])}" ', 1)
    assert "{{" not in t, re.findall(r"\{\{\w+\}\}", t)
    person = {"@context": "https://schema.org", "@type": "Person", "name": SITE["name"], "url": SITE["url"],
              "jobTitle": "Lead Odoo Consultant", "email": "mailto:" + SITE["email"],
              "sameAs": [SITE["linkedin"], SITE["github"], SITE["fiverr"]]}
    extra = f'<script type="application/ld+json">{json.dumps(person)}</script>'
    doc = (head("Saif Islam — Odoo ERP & automation", SITE["description"], "/", extra=extra) +
           f'<body>\n<a class="skip" href="#year">Skip to content</a>\n{t}\n<script src="/assets/js/main.js" defer></script>\n</body>\n</html>\n')
    write("/", doc)
    URLS.append(("/", "1.0"))


# ---------------------------------------------------------------- projects
def project_card(p):
    tags = "".join(f'<span class="tag">{e(t)}</span>' for t in p["tags"])
    feat = '<span class="pill">★ FEATURED</span>' if p.get("featured") else ""
    return f"""<a class="card" href="/projects/{p['slug']}/">
<div style="display:flex;justify-content:space-between;align-items:center;gap:12px"><span class="icon-box" aria-hidden="true" style="font-size:24px">{p['emoji']}</span>{feat}</div>
<span class="mono muted" style="font-size:12px;letter-spacing:.06em">{e(p['eyebrow'])}</span>
<span class="card-title">{e(p['title'])}</span>
<span class="mono muted" style="font-size:12px">{e(p['client'])}</span>
<span class="card-text">{e(p['summary'])}</span>
<div class="tags">{tags}</div>
<span class="card-cta">View case study →</span>
</a>"""


def projects():
    cards = "\n".join(project_card(p) for p in PROJECTS)
    main = hero("Projects", "All projects.", "End-to-end Odoo implementations: custom modules, integrations and dashboards built for real business impact.", ("/", "Back home")) + \
        f'<div class="wrap section"><div class="grid">{cards}</div></div>' + cta_band()
    page("/projects/", "Projects — Saif Islam", "Odoo ERP case studies by Saif Islam: multi-company finance, property management, manufacturing, distribution, import/export and more.", main, priority="0.9")
    for i, p in enumerate(PROJECTS):
        prev_p = PROJECTS[i - 1] if i > 0 else None
        next_p = PROJECTS[i + 1] if i + 1 < len(PROJECTS) else None
        secs = "".join(
            f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px, 100%), 1fr));gap:24px;padding:40px 0;border-top:1px solid #D5DACF">'
            f'<span class="eyebrow">{e(s["heading"].title())}</span><div class="prose" style="font-size:18px">'
            + "".join(f"<p>{e(x)}</p>" for x in s["paras"]) + "</div></div>" for s in p["sections"])
        n = len(p["sections"]) + 1
        built = "".join(f'<div class="card"><span style="font-size:28px" aria-hidden="true">{b["icon"]}</span><span style="font-weight:600;font-size:18px;line-height:1.35">{e(b["text"])}</span></div>' for b in p.get("built", []))
        nav = ""
        if prev_p:
            nav += f'<a class="card" href="/projects/{prev_p["slug"]}/"><span class="mono muted" style="font-size:12px">← PREVIOUS</span><span class="card-title" style="font-size:19px">{e(prev_p["title"])}</span></a>'
        if next_p:
            nav += f'<a class="card" href="/projects/{next_p["slug"]}/" style="text-align:right"><span class="mono muted" style="font-size:12px">NEXT →</span><span class="card-title" style="font-size:19px">{e(next_p["title"])}</span></a>'
        tags = "".join(f'<span class="tag">{e(t)}</span>' for t in p["tags"])
        main = f"""<div class="wrap"><div class="hero" style="max-width:900px"><a class="back" href="/projects/">← All projects</a>
<span class="eyebrow">{p['emoji']} {e(p['eyebrow'])}</span><h1 class="h1" style="font-size:clamp(36px,5vw,68px)">{e(p['title'])}</h1><p class="lead">{e(p['summary'])}</p><div class="tags">{tags}</div></div>
<div class="meta-grid"><div><span class="k">ROLE</span><span class="v">{e(p['role'])}</span></div><div><span class="k">CLIENT</span><span class="v">{e(p['client'])}</span></div><div><span class="k">YEAR</span><span class="v">{e(p['year'])}</span></div></div>
<div style="padding:24px 0 0">{secs}</div>
<div class="section" style="border-top:1px solid #D5DACF;padding-top:40px"><span class="eyebrow">0{n} — What was built</span><div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(240px, 100%), 1fr))">{built}</div>
<div class="post-nav" style="margin-top:32px">{nav}</div></div></div>""" + cta_band(text="If your systems don’t talk to each other yet, let’s fix that.")
        page(f"/projects/{p['slug']}/", f"{p['title']} — Case study — Saif Islam", p["summary"], main)


# ---------------------------------------------------------------- experience / certs / tutorials
def experience():
    items = ""
    for x in EXPERIENCE:
        pts = "".join(f"<li><strong>{e(a)}:</strong> {e(b)}</li>" if a else f"<li>{e(b)}</li>" for a, b in x["points"])
        cur = '<span class="live">CURRENT ROLE</span>' if x.get("current") else ""
        items += f"""<li>
<div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:16px;align-items:flex-start">
<div class="row"><span class="icon-box" aria-hidden="true">{e(x['badge'])}</span><div style="display:flex;flex-direction:column;gap:2px">{cur}<span style="font-weight:800;font-size:clamp(24px,2.6vw,32px);line-height:1.1;letter-spacing:-0.02em">{e(x['role'])}</span><span class="muted" style="font-size:16px">{e(x['company'])} · {e(x['location'])}</span></div></div>
<div style="display:flex;flex-direction:column;align-items:flex-end;gap:6px"><span class="mono" style="font-size:15px;font-weight:500;color:#EEF0E9;background:{'#D9481F' if x.get('current') else '#18211C'};padding:6px 14px;border-radius:10px">{e(x['version'])}</span><span class="mono muted" style="font-size:13px">{e(x['period'])}</span></div>
</div>
<ul>{pts}</ul>
</li>"""
    main = hero("Experience", "Full work history.", "Every role, current position first.", ("/", "Back home")) + \
        f'<div class="wrap section"><ol class="timeline">{items}</ol></div>' + cta_band("Need someone who has done this before?")
    page("/experience/", "Experience — Saif Islam", "Saif Islam’s work history: Lead Consultant at Appsgate (Dubai), Odoo Technical Lead, Python & Odoo software engineer.", main)


def certifications():
    cards = ""
    for c in CERTS:
        badge = '<span class="live">VERIFIED</span>' if c.get("verified") else ""
        feat = '<span class="pill">★ FEATURED</span>' if c.get("featured") else ""
        link = f'<a class="card-cta" href="{e(c["url"])}" target="_blank" rel="noopener">View credential ↗</a>' if c.get("url") else ""
        date = datetime.date.fromisoformat(c["date"]).strftime("%b %Y")
        cards += f"""<div class="card"><div style="display:flex;justify-content:space-between;align-items:center;gap:12px"><span class="icon-box">{e(c['badge'])}</span><div style="display:flex;gap:8px;align-items:center">{feat}{badge}</div></div>
<span class="card-title">{e(c['name'])}</span><span class="mono muted" style="font-size:13px">{e(c['issuer'])} · {date}</span>{link}</div>"""
    main = hero("Certifications", "Credentials & learning.", "Professional credentials and completed coursework.", ("/", "Back home")) + \
        f'<div class="wrap section"><div class="grid">{cards}</div></div>'
    page("/certifications/", "Certifications — Saif Islam", "Saif Islam’s certifications, including Odoo 19 and Odoo 18 Functional Certification.", main)


def tutorials():
    cards = "".join(f"""<a class="card" href="{t['url']}" target="_blank" rel="noopener">
<img class="thumb" src="{t['cover']}" alt="" loading="lazy" width="1200" height="675">
<span class="mono muted" style="font-size:12px">▶ YOUTUBE</span><span class="card-title" style="font-size:20px">{e(t['title'])}</span><span class="card-cta">Watch on YouTube ↗</span></a>""" for t in TUTORIALS)
    main = hero("Media · Tutorials", "Watch & learn.", "Short video walkthroughs on Odoo development. Click a card to watch on YouTube.", ("/", "Back home")) + \
        f'<div class="wrap section"><div class="grid">{cards}</div></div>'
    page("/tutorials/", "Tutorials — Saif Islam", "Free Odoo development video tutorials by Saif Islam.", main)


# ---------------------------------------------------------------- blog
def blog():
    cats = sorted({p["category"] for p in POSTS})
    filt = '<div style="display:flex;flex-wrap:wrap;gap:8px" role="group" aria-label="Filter by category">' + \
        '<button type="button" class="btn-dark" data-cat="">All</button>' + \
        "".join(f'<button type="button" class="btn-ghost" data-cat="{e(c)}">{e(c)}</button>' for c in cats) + "</div>"
    cards = "".join(f"""<a class="card" href="/blog/{p['slug']}/" data-category="{e(p['category'])}">
{f'<img class="thumb" src="{p["cover"]}" alt="" loading="lazy">' if p.get('cover') else ''}
<span class="mono muted" style="font-size:12px;letter-spacing:.06em">{e(p['category'].upper())} · {e(p['date'])} · {p['minutes']} MIN</span>
<span class="card-title">{e(p['title'])}</span><span class="card-text">{e(p['excerpt'])}</span><span class="card-cta">Read the note →</span></a>""" for p in POSTS)
    js = """<script>
document.querySelectorAll('[data-cat]').forEach(function(b){b.addEventListener('click',function(){
var c=b.getAttribute('data-cat');document.querySelectorAll('[data-cat]').forEach(function(x){x.className=x===b?'btn-dark':'btn-ghost'});
document.querySelectorAll('[data-category]').forEach(function(a){a.hidden=!!c&&a.getAttribute('data-category')!==c});});});
</script>
"""
    main = hero("The journal", "Notes & essays.", "Practical writing on Odoo development, implementation and the space between them.", ("/", "Back home")) + \
        f'<div class="wrap section">{filt}<div class="grid">{cards}</div></div>'
    page("/blog/", "Blog — Saif Islam", "Notes and essays on Odoo development and implementation by Saif Islam.", main, scripts=js, priority="0.8")
    for i, p in enumerate(POSTS):
        newer = POSTS[i - 1] if i > 0 else None
        older = POSTS[i + 1] if i + 1 < len(POSTS) else None
        nav = ""
        if older:
            nav += f'<a class="card" href="/blog/{older["slug"]}/"><span class="mono muted" style="font-size:12px">← OLDER</span><span class="card-title" style="font-size:18px">{e(older["title"])}</span></a>'
        if newer:
            nav += f'<a class="card" href="/blog/{newer["slug"]}/" style="text-align:right"><span class="mono muted" style="font-size:12px">NEWER →</span><span class="card-title" style="font-size:18px">{e(newer["title"])}</span></a>'
        sub = f'<p class="lead">{e(p["subtitle"])}</p>' if p.get("subtitle") else ""
        cover = f'<img class="article-cover" src="{p["cover"]}" alt="">' if p.get("cover") else ""
        ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "datePublished": p["iso"],
              "author": {"@type": "Person", "name": SITE["name"], "url": SITE["url"]},
              "image": SITE["url"] + p["cover"] if p.get("cover") else None, "mainEntityOfPage": f"{SITE['url']}/blog/{p['slug']}/"}
        main = f"""<article class="article"><div class="article-head"><a class="back" href="/blog/">← All notes</a>
<span class="eyebrow">{e(p['category'])} · {p['minutes']} min read</span><h1 class="h1" style="font-size:clamp(34px,4.6vw,56px);line-height:1.05">{e(p['title'])}</h1>{sub}
<span class="mono muted" style="font-size:13px">By Saif Islam · <time datetime="{p['iso']}">{e(p['date'])}</time></span></div>
{cover}<div class="prose">{p['body']}</div>
<div class="post-nav">{nav}</div></article>
<script type="application/ld+json">{json.dumps(ld)}</script>""" + cta_band("Want this done right on your Odoo?")
        page(f"/blog/{p['slug']}/", f"{p['title']} — Saif Islam", p["excerpt"], main, image=p.get("cover"))


# ---------------------------------------------------------------- tools
def tools():
    main = hero("Tools", "Free tools, built by me.", "Small, useful things I’ve built along the way. New ones added regularly.", ("/", "Back home")) + \
        f"""<div class="wrap section"><div class="grid">
<a class="card dark" href="/tools/odoo-install-script/"><div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:28px" aria-hidden="true">🛠️</span><span class="pill">LIVE · FREE</span></div>
<span class="card-title">Odoo install script generator</span><span class="card-text">Get a production Docker install script for Odoo, pre-tuned for your OS, Odoo version and server specs.</span><span class="card-cta">Open tool →</span></a>
<div class="card"><div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:28px" aria-hidden="true">🧾</span><span class="tag">COMING SOON</span></div><span class="card-title">QWeb report starter kit</span><span class="card-text">Clean invoice and statement templates to fork for your own reports.</span></div>
<div class="card"><div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:28px" aria-hidden="true">⌨️</span><span class="tag">COMING SOON</span></div><span class="card-title">Server action cheat sheet</span><span class="card-text">What works inside safe_eval, what doesn’t, and the batch-safe patterns.</span></div>
<div class="card"><div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:28px" aria-hidden="true">✅</span><span class="tag">COMING SOON</span></div><span class="card-title">Go-live readiness checklist</span><span class="card-text">The list I run before every Odoo cut-over, as a printable sheet.</span></div>
</div></div>"""
    page("/tools/", "Tools — Saif Islam", "Free tools for the Odoo community, including a production Odoo install script generator.", main)

    opts = lambda pairs: "".join(f'<option value="{v}">{t}</option>' for v, t in pairs)
    main = hero("Tools · Odoo install script", "Get your custom install script.",
                "Tell me your server’s specs. The workers, Postgres memory and swap settings are pre-tuned before you download. Everything runs in your browser.", ("/tools/", "All tools")) + \
        f"""<div class="wrap section" data-install-tool>
<div data-step="form" class="card" style="padding:clamp(24px,3.5vw,40px);gap:22px">
<form novalidate style="display:flex;flex-direction:column;gap:22px">
<div class="fields">
<label class="field">Operating system<select name="os" required>{opts([("ubuntu_24_04", "Ubuntu 24.04 LTS"), ("ubuntu_22_04", "Ubuntu 22.04 LTS"), ("debian_12", "Debian 12"), ("debian_11", "Debian 11")])}</select></label>
<label class="field">Odoo version<select name="odoo_version" required>{opts([("19", "Odoo 19"), ("18", "Odoo 18"), ("17", "Odoo 17")])}</select></label>
</div>
<div class="fields">
<label class="field">CPU cores<input type="number" name="cpu_cores" min="1" max="128" step="1" placeholder="2" required inputmode="numeric"></label>
<label class="field">RAM (GB)<input type="number" name="ram_gb" min="1" max="1024" step="1" placeholder="4" required inputmode="numeric"></label>
<label class="field">Free storage (GB)<input type="number" name="storage_gb" min="5" max="10000" step="1" placeholder="40" required inputmode="numeric"></label>
</div>
<p data-error role="alert" hidden style="margin:0;color:#B23A15;font-size:14px"></p>
<div><button type="submit" class="btn-accent">Preview my script {ARROW}</button></div>
</form></div>

<div data-step="preview" hidden style="display:flex;flex-direction:column;gap:24px">
<div class="tool">
<div class="card"><span class="mono muted" style="font-size:12px">🖥️ YOUR SERVER</span><div class="sum" data-sum-in></div></div>
<div class="card"><span class="mono muted" style="font-size:12px">⚡ AUTO-TUNED FOR YOU</span><div class="sum" data-sum-out></div></div>
</div>
<div class="warn" data-warn hidden style="white-space:pre-line"></div>
<div class="code"><div class="code-bar"><span data-filename></span><button type="button" data-copy class="btn-ghost" style="color:#EEF0E9;border-color:#3A463F;min-height:36px;padding:6px 14px">📋 Copy script</button></div><pre><code data-code></code></pre></div>
<div style="display:flex;flex-wrap:wrap;gap:12px"><button type="button" class="btn-ghost" data-back>← Edit</button><button type="button" class="btn-accent" data-download>Download script {ARROW}</button></div>
</div>

<div data-step="success" hidden class="card" style="padding:clamp(24px,3.5vw,40px);gap:16px">
<span style="font-weight:800;font-size:34px;line-height:1.1">Downloaded!</span>
<span class="card-text" style="font-size:16px">Copy <strong data-filename></strong> to your server and run it as root:</span>
<div class="code"><pre><code>sudo bash <span data-filename></span></code></pre></div>
<div><button type="button" class="btn-ghost" data-reset>Generate another →</button></div>
</div>
</div>"""
    page("/tools/odoo-install-script/", "Odoo install script generator (Ubuntu, Debian) — Saif Islam",
         "Generate a production Docker install script for Odoo 17, 18 or 19 on Ubuntu or Debian, pre-tuned for your CPU, RAM and storage.",
         main, scripts='<script src="/assets/js/install-script.js" defer></script>\n', priority="0.8")


def not_found():
    main = hero("404", "This page took a different route.", "The page you were looking for isn’t here. It may have moved when the site was rebuilt.") + \
        '<div class="wrap section"><div style="display:flex;flex-wrap:wrap;gap:12px"><a class="btn-dark" href="/">Go home</a><a class="btn-ghost" href="/projects/">See projects</a><a class="btn-ghost" href="/blog/">Read the blog</a></div></div>'
    doc = head("Page not found — Saif Islam", "Page not found.", "/404.html") + \
        f'<body>\n<div class="page">\n{header("/404")}\n<main id="main">\n{main}\n</main>\n{footer()}\n</div>\n</body>\n</html>\n'
    (OUT / "404.html").write_text(doc)


# ---------------------------------------------------------------- old URLs (Odoo site) -> new
REDIRECTS = {
    "/portfolio/projects": "/projects/", "/portfolio/experience": "/experience/",
    "/portfolio/certifications": "/certifications/", "/portfolio/tutorials": "/tutorials/",
    "/slides": "/tutorials/", "/slides/all": "/tutorials/",
    "/blog/odoo-technical-1": "/blog/", "/blog/odoo-functional-2": "/blog/", "/blog/odoo-techno-functional-3": "/blog/",
}


def redirects():
    for p in PROJECTS:
        REDIRECTS[f"/portfolio/projects/{p['slug']}-{p['n']}"] = f"/projects/{p['slug']}/"
    for p in POSTS:
        cat = {"Odoo Technical": "odoo-technical-1", "Odoo Functional": "odoo-functional-2",
               "Odoo Techno-Functional": "odoo-techno-functional-3"}[p["category"]]
        REDIRECTS[f"/blog/{cat}/{p['slug']}-{p['order']}"] = f"/blog/{p['slug']}/"
    for old, new in REDIRECTS.items():
        if (OUT / old.lstrip("/") / "index.html").exists():
            continue
        write(old + "/", f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Moved</title>'
                         f'<link rel="canonical" href="{SITE["url"]}{new}"><meta name="robots" content="noindex">'
                         f'<meta http-equiv="refresh" content="0; url={new}"></head>'
                         f'<body><p>This page moved to <a href="{new}">{SITE["url"]}{new}</a>.</p></body></html>\n')


def seo_files():
    today = datetime.date.today().isoformat()
    sm = "".join(f"<url><loc>{SITE['url']}{u}</loc><lastmod>{today}</lastmod><priority>{pr}</priority></url>\n" for u, pr in URLS)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}</urlset>\n')
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE['url']}/sitemap.xml\n")
    (OUT / "CNAME").write_text(SITE["domain"] + "\n")
    (OUT / ".nojekyll").write_text("")


def apply_base_path():
    """Prefix root-relative links with BASE so the site works from a sub-folder."""
    for f in OUT.rglob("*"):
        if f.suffix == ".html":
            s = f.read_text()
            s = re.sub(r'((?:href|src)=")/(?!/)', rf"\g<1>{BASE}/", s)
            s = re.sub(r"(url=)/(?!/)", rf"\g<1>{BASE}/", s)
            s = s.replace('src="/assets/', f'src="{BASE}/assets/')
            f.write_text(s)
        elif f.suffix in (".css", ".js"):
            s = f.read_text()
            s = s.replace("url('/assets/", f"url('{BASE}/assets/").replace("fetch('/assets/", f"fetch('{BASE}/assets/")
            f.write_text(s)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    home(); projects(); experience(); certifications(); tutorials(); blog(); tools(); not_found()
    redirects(); seo_files()
    if BASE:
        apply_base_path()
    print(f"Built {len(URLS)} pages into {OUT}" + (f" (base path {BASE})" if BASE else ""))
    if "--serve" in sys.argv:
        import functools, http.server
        port = int(os.environ.get("PORT", "4321"))
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
        print(f"Preview: http://127.0.0.1:{port}{BASE}/  (Ctrl+C to stop)")
        server.serve_forever()


if __name__ == "__main__":
    main()
