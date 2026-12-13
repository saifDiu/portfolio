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
COURSE = SITE.get("course")
if COURSE and COURSE.get("coupon") and COURSE.get("coupon_expires"):
    _exp = datetime.datetime.fromisoformat(COURSE["coupon_expires"])
    if datetime.datetime.now(datetime.timezone.utc) >= _exp:
        COURSE = {k: v for k, v in COURSE.items() if k not in ("coupon", "discount", "coupon_expires")}  # expired: drop it
    else:
        COURSE["ends_label"] = _exp.strftime("%-d %b")
PROMO_KEY = (COURSE or {}).get("coupon") or (COURSE or {}).get("url", "")
CAP = ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
       'stroke-linejoin="round" aria-hidden="true"><path d="M22 10L12 5 2 10l10 5 10-5z"></path><path d="M6 12v5c3 2 9 2 12 0v-5"></path></svg>')


def coupon_attrs(alt=None):
    """Marks coupon-only markup so site.js can remove it once the coupon expires."""
    if not (COURSE and COURSE.get("coupon_expires")):
        return ""
    a = f' data-coupon-exp="{e(COURSE["coupon_expires"])}"'
    return a + (f' data-coupon-alt="{e(alt)}"' if alt is not None else "")


def course_url():
    """Udemy link with the referral code and the coupon applied automatically."""
    if not COURSE:
        return ""
    sep = "&" if "?" in COURSE["url"] else "?"
    return COURSE["url"] + (f"{sep}couponCode={COURSE['coupon']}" if COURSE.get("coupon") else "")


def promo_bar():
    if not COURSE:
        return ""
    off = (f"<span{coupon_attrs('')}> · <strong>{e(COURSE['discount'])}</strong> with code <code>{e(COURSE['coupon'])}</code>"
           + (f" · ends {e(COURSE['ends_label'])}" if COURSE.get('ends_label') else "") + "</span>") if COURSE.get("coupon") else ""
    return (f'<div class="promo-bar"><div class="promo-bar-in">'
            f'<span class="promo-new">NEW</span><a href="{e(course_url())}" target="_blank" rel="noopener sponsored">'
            f'<span class="pb-long">My {e(COURSE["platform"])} course: <strong>{e(COURSE["short"])}</strong>{off}</span>'
            f'<span class="pb-short"><strong>Odoo 20 course</strong>' + (f'<span{coupon_attrs("")}> · {e(COURSE["discount"])}</span>' if COURSE.get("coupon") else "") + ' on ' + e(COURSE["platform"]) + '</span>'
            ' <span aria-hidden="true">→</span></a>'
            f'<button type="button" class="promo-x" data-promo-key="{e(PROMO_KEY)}" aria-label="Dismiss announcement">×</button></div></div>')


def course_promo():
    if not COURSE:
        return ""
    coupon = ""
    if COURSE.get("coupon"):
        coupon = (f'<button type="button" class="coupon"{coupon_attrs("")} data-copy-coupon="{e(COURSE["coupon"])}" aria-label="Copy coupon code {e(COURSE["coupon"])}">'
                  f'<span class="coupon-k">{e(COURSE["discount"].upper())} · CODE</span><span class="coupon-v">{e(COURSE["coupon"])}</span>'
                  f'<span class="coupon-c" data-coupon-label>Copy</span></button>')
    return f"""<div class="hero-course">
<span class="hero-course-ic">{CAP}</span>
<div class="hero-course-text"><span class="hero-course-k">NEW ON {e(COURSE['platform'].upper())} · JUST LAUNCHED{(f"<span{coupon_attrs('')}> · OFFER ENDS {e(COURSE['ends_label'].upper())}</span>") if COURSE.get('ends_label') else ''}</span><span class="hero-course-t">{e(COURSE['title'])}</span></div>
<div class="hero-course-act">{coupon}<a class="btn-accent" href="{e(course_url())}" target="_blank" rel="noopener sponsored"><span{coupon_attrs('Enroll on ' + COURSE['platform'])}>{e('Enroll at ' + COURSE['discount'] if COURSE.get('discount') else 'Enroll on ' + COURSE['platform'])}</span> {ARROW}</a></div>
</div>"""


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
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/geist-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/geist-mono-latin.woff2" as="font" type="font/woff2" crossorigin>
<script>document.documentElement.classList.add("js");try{{if(localStorage.getItem("promo-off")==={json.dumps(PROMO_KEY)})document.documentElement.classList.add("promo-off")}}catch(e){{}}</script>
<script src="/assets/js/site.js" defer></script>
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


def header(path, skip=True):
    """The one global navbar, used on every page including home."""
    links = "".join(
        f'<a href="{h}"{" aria-current=\"page\"" if path.startswith(h) else ""}>{t}</a>' for h, t in NAV)
    skip_link = '<a class="skip" href="#main">Skip to content</a>\n' if skip else ""
    return f"""{skip_link}{promo_bar()}<header class="site-header" style="position: relative">
<a class="logo" href="/"><i></i>saif.islam</a>
<button type="button" class="nav-toggle" aria-expanded="false" aria-controls="site-nav"><span class="nav-burger" aria-hidden="true"></span><span class="sr">Menu</span></button>
<nav class="site-nav" id="site-nav" aria-label="Main">{links}<a class="btn-dark" href="/#talk">Discuss a project</a></nav>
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
    courses = f"""<a href="{e(course_url())}" target="_blank" rel="noopener sponsored" style="background: #18211C; color: #EEF0E9; border-radius: 18px; padding: 26px; text-decoration: none; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap"><span style="{MONO}; font-size: 12px; color: #F08A64">FUNCTIONAL · ON {e(COURSE['platform'].upper())}</span><span style="{MONO}; font-size: 12px; color: #18211C; background: #F08A64; padding: 2px 10px; border-radius: 999px"><span{coupon_attrs('NEW')}>{e((COURSE.get('discount') or '').upper() + ' · ' if COURSE.get('discount') else '')}NEW</span></span></div>
<span style="font-family: Geist, sans-serif; font-weight: 700; font-size: 26px; line-height: 1.15; letter-spacing: -0.03em">{e(COURSE['title'])}</span>
<span style="font-size: 15px; color: #C9D0C6">{e(COURSE['blurb'])}{(f"<span{coupon_attrs('')}> Code <code style=\"{MONO}; color: #EEF0E9\">{e(COURSE['coupon'])}</code> is applied automatically.</span>") if COURSE.get('coupon') else ''}</span>
<span style="font-weight: 600; color: #F08A64; font-size: 15px; padding-top: 6px">Enroll on {e(COURSE['platform'])} →</span>
</a>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(200px, 100%), 1fr)); gap: 12px">""" + "".join(
        f"""
<a href="{t['url']}" target="_blank" rel="noopener" style="background: #F8F9F5; border: 1px solid #D5DACF; border-radius: 18px; padding: 22px; text-decoration: none; display: flex; flex-direction: column; gap: 8px">
<span style="{MONO}; font-size: 12px; color: #4A554E">FREE · YOUTUBE</span>
<span style="font-family: Geist, sans-serif; font-weight: 600; font-size: 19px; line-height: 1.2; letter-spacing: -0.02em; color: #18211C">{e(t['title'])}</span>
</a>""" for t in (t1, t2)) + "\n</div>"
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
    for k, v in {"HEADER": header("/", skip=False), "COURSE_PROMO": course_promo(), "CREDENTIALS": creds, "COURSES": courses, "NOTES": notes, "TOOL_CARDS": tool,
                 "EMAIL": SITE["email"], "LINKEDIN": SITE["linkedin"], "GITHUB": SITE["github"],
                 "FIVERR": SITE["fiverr"], "CAL_ATTRS": CAL_ATTRS, "YEAR": str(YEAR)}.items():
        t = t.replace("{{" + k + "}}", v)
    w3 = SITE.get("web3forms_key", "").strip()
    t = t.replace("<form data-brief ", f'<form data-brief data-to="{e(SITE["email"])}"' + (f' data-w3="{e(w3)}"' if w3 else "") + " ", 1)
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
def split_client(p):
    """'Marsa Properties, United Arab Emirates — Real Estate' -> (name, country, industry)."""
    head, _, industry = p["client"].partition(" — ")
    name, _, country = head.rpartition(", ")
    return (name or head), (country or ""), industry


SHORT_COUNTRY = {"United Arab Emirates": "UAE", "United States": "USA"}


def project_card(p, i):
    name, country, industry = split_client(p)
    tags = [t for t in p["tags"] if t != "Odoo"]
    chips = "".join(f'<span class="tag">{e(t)}</span>' for t in tags)
    dark = " is-feat" if p.get("featured") else ""
    return f"""<a class="pcard{dark}" href="/projects/{p['slug']}/" data-tags="{e('|'.join(tags))}">
<div class="pcard-top"><span class="pcard-n" aria-hidden="true">{i:02d}</span><span class="pcard-ic" aria-hidden="true">{p['emoji']}</span></div>
<span class="pcard-k mono">{e(p['eyebrow'].replace('ODOO · ', ''))}{' · ★ FEATURED' if p.get('featured') else ''}</span>
<span class="pcard-h">{e(p['title'])}</span>
<span class="pcard-c mono">{e(name)} · {e(SHORT_COUNTRY.get(country, country))}{(' · ' + e(industry)) if industry else ''}</span>
<span class="pcard-x">{e(p['summary'])}</span>
<div class="tags">{chips}</div>
<div class="pcard-f"><span class="mono">{e(p['year'])}</span><span class="pcard-go">Case study {ARROW}</span></div>
</a>"""


def projects():
    countries = sorted({split_client(p)[1] for p in PROJECTS if split_client(p)[1]})
    tagcount = {}
    for p in PROJECTS:
        for t in p["tags"]:
            if t != "Odoo":
                tagcount[t] = tagcount.get(t, 0) + 1
    order = sorted(tagcount.items(), key=lambda kv: (-kv[1], kv[0]))
    chips = f'<button type="button" class="fchip" aria-pressed="true" data-tag="">All <span>{len(PROJECTS)}</span></button>' + "".join(
        f'<button type="button" class="fchip" aria-pressed="false" data-tag="{e(t)}">{e(t)} <span>{n}</span></button>' for t, n in order)
    kpis = f"""<div class="kpis"><div><span class="kpi-n">{len(PROJECTS)}</span><span class="kpi-l">case studies</span></div>
<div><span class="kpi-n">{len(countries)}</span><span class="kpi-l">countries: {e(', '.join(SHORT_COUNTRY.get(c, c) for c in countries))}</span></div>
<div><span class="kpi-n">{len(tagcount)}</span><span class="kpi-l">Odoo areas covered</span></div>
<div><span class="kpi-n">{sum(1 for p in PROJECTS if 'Multi-Company' in p['tags'])}</span><span class="kpi-l">multi-company setups</span></div></div>"""
    cards = "\n".join(project_card(p, i) for i, p in enumerate(PROJECTS, 1))
    main = hero2("Selected work · Case studies", "Odoo, <em>shipped.</em>",
                 "End-to-end Odoo implementations: custom modules, integrations and dashboards built for real business impact.",
                 "work.", ("/", "Back home")) + \
        f"""<div class="wrap">{kpis}</div>
<div class="wrap section"><div class="fchips" role="group" aria-label="Filter by Odoo area">{chips}</div>
<div class="pgrid">{cards}</div><p class="jempty" hidden>No case studies in that area yet.</p></div>""" + cta_band()
    page("/projects/", "Projects — Saif Islam", "Odoo ERP case studies by Saif Islam: multi-company finance, property management, manufacturing, distribution, import/export and more.",
         main, scripts='<script src="/assets/js/pages.js" defer></script>\n', priority="0.9")

    for i, p in enumerate(PROJECTS):
        n = i + 1
        name, country, industry = split_client(p)
        nxt = PROJECTS[(i + 1) % len(PROJECTS)]
        prev_p = PROJECTS[i - 1]
        tags = "".join(f'<span class="tag">{e(t)}</span>' for t in p["tags"])
        secs, jump = "", ""
        for k, s in enumerate(p["sections"], 1):
            label = s["heading"].split("—", 1)[-1].strip().title().replace("&", "&amp;")
            sid = slugify(label)
            jump += f'<li><a href="#{sid}"><span class="mono">0{k}</span>{label}</a></li>'
            secs += (f'<section class="cs-sec" id="{sid}"><span class="eyebrow">0{k} — {label}</span>'
                     f'<div class="cs-text">' + "".join(f"<p>{e(x)}</p>" for x in s["paras"]) + "</div></section>")
        k = len(p["sections"]) + 1
        jump += f'<li><a href="#built"><span class="mono">0{k}</span>What was built</a></li>'
        built = "".join(f'<li><span class="flow-ic" aria-hidden="true">{b["icon"]}</span><span class="flow-n mono">{j:02d}</span><span class="flow-t">{e(b["text"])}</span></li>'
                        for j, b in enumerate(p.get("built", []), 1))
        facts = "".join(f'<div><span class="k">{k_}</span><span class="v">{e(v)}</span></div>' for k_, v in
                        [("ROLE", p["role"]), ("CLIENT", name), ("COUNTRY", country), ("INDUSTRY" if industry else "YEAR", industry or p["year"])] if v)
        if industry:
            facts += f'<div><span class="k">YEAR</span><span class="v">{e(p["year"])}</span></div>'
        main = f"""<section class="hero2 cs-hero"><div class="wrap hero2-in">
<div class="hero2-text" style="max-width:860px"><a class="back" href="/projects/">← All case studies</a>
<span class="eyebrow">{p['emoji']} Case {n:02d} · {e(p['eyebrow'])}</span>
<h1 class="hero2-h" style="font-size:clamp(40px,5.6vw,84px)">{e(p['title'])}</h1><p class="lead">{e(p['summary'])}</p><div class="tags">{tags}</div></div>
<span class="hero2-wm" aria-hidden="true">{n:02d}</span></div></section>
<div class="wrap"><div class="facts">{facts}</div></div>
<div class="wrap cs-grid">
<aside class="cs-aside"><span class="mono muted" style="font-size:12px;letter-spacing:.06em">CASE {n:02d} / {len(PROJECTS):02d}</span>
<ol class="cs-jump">{jump}</ol>
<div class="cs-ask"><strong>Similar project?</strong><span class="muted">Talk it through on a free 30-minute call.</span><button type="button" class="btn-dark" {CAL_ATTRS}>Book a call</button></div></aside>
<div class="cs-body">{secs}
<section class="cs-sec" id="built"><span class="eyebrow">0{k} — What was built</span><ol class="flow">{built}</ol></section>
</div></div>
<div class="wrap cs-next"><a class="nextcase" href="/projects/{nxt['slug']}/"><span class="mono" style="color:#A9B3AB;font-size:12px;letter-spacing:.06em">NEXT CASE · {((i + 1) % len(PROJECTS)) + 1:02d}</span>
<span class="nextcase-h">{e(nxt['title'])} <span aria-hidden="true">→</span></span><span style="color:#C9D0C6">{e(split_client(nxt)[0])}</span></a>
<a class="back" href="/projects/{prev_p['slug']}/">← Previous: {e(prev_p['title'])}</a></div>""" + cta_band(text="If your systems don’t talk to each other yet, let’s fix that.")
        page(f"/projects/{p['slug']}/", f"{p['title']} — Case study — Saif Islam", p["summary"], main,
             scripts='<script src="/assets/js/pages.js" defer></script>\n')


def hero2(eyebrow, title_html, lead="", watermark="", back=None, extra=""):
    """Inner-page hero in the home page's language: mono eyebrow, huge headline, outlined watermark."""
    b = f'<a class="back" href="{back[0]}">← {e(back[1])}</a>' if back else ""
    lead_html = f'<p class="lead">{lead}</p>' if lead else ""
    wm = f'<span class="hero2-wm" aria-hidden="true">{e(watermark)}</span>' if watermark else ""
    return f"""<section class="hero2"><div class="wrap hero2-in">
<div class="hero2-text">{b}<span class="eyebrow">{e(eyebrow)}</span><h1 class="hero2-h">{title_html}</h1>{lead_html}{extra}</div>{wm}
</div></section>"""


MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def parse_period(period):
    a, b = [x.strip() for x in period.split("—")]
    ma, ya = a.split(); start = (int(ya), MONTHS[ma])
    if b.lower() == "present":
        t = datetime.date.today(); end = (t.year, t.month)
    else:
        mb, yb = b.split(); end = (int(yb), MONTHS[mb])
    return start, end


def months_between(s, en):
    return (en[0] - s[0]) * 12 + (en[1] - s[1]) + 1


def fmt_duration(n):
    y, m = divmod(n, 12)
    parts = ([f"{y} yr" + ("s" if y > 1 else "")] if y else []) + ([f"{m} mo" + ("s" if m > 1 else "")] if m else [])
    return " ".join(parts) or "1 mo"


# ---------------------------------------------------------------- experience: "the changelog"
def experience():
    roles = []
    for x in EXPERIENCE:
        s, en = parse_period(x["period"])
        roles.append(dict(x, start=s, end=en, months=months_between(s, en)))
    first = min(r["start"] for r in roles); last = max(r["end"] for r in roles)
    span = months_between(first, last)
    total_years = span // 12
    countries = len({r["location"].split(",")[-1].strip() for r in roles})

    # Timeline: a thin to-scale bar (no text inside) + equal-width labelled steps below it.
    chron = sorted(roles, key=lambda r: r["start"])
    segs, steps = "", ""
    for i, r in enumerate(chron):
        left = (months_between(first, r["start"]) - 1) / span * 100
        width = r["months"] / span * 100
        anchor = r["version"].replace(".", "-")
        now = " is-now" if r.get("current") else ""
        segs += (f'<a class="rail-seg{now}" href="#{anchor}" style="left:{left:.2f}%;width:{width:.2f}%;--k:{i}" '
                 f'aria-label="{e(r["version"])} {e(r["role"])}"></a>')
        steps += (f'<li><a class="rail-step{now}" href="#{anchor}" style="--k:{i}"><span class="rail-dot" aria-hidden="true"></span>'
                  f'<span class="rail-v">{e(r["version"])}{" · now" if r.get("current") else ""}</span>'
                  f'<span class="rail-r">{e(r["role"])}</span>'
                  f'<span class="rail-p">{e(r["company"])}<br>{e(r["period"].replace(" — ", " – "))} · {fmt_duration(r["months"])}</span></a></li>')
    years = "".join(
        f'<span class="{"yr-edge" if y in (first[0], last[0]) else ""}" style="left:{max(0, months_between(first, (y, 1)) - 1) / span * 100:.2f}%">{y}</span>'
        for y in range(first[0], last[0] + 1))
    rail = (f'<div class="rail" aria-label="Career timeline"><div class="rail-bar">{segs}</div>'
            f'<div class="rail-years" aria-hidden="true">{years}</div><ol class="rail-steps">{steps}</ol></div>')

    releases = ""
    for r in roles:
        anchor = r["version"].replace(".", "-")
        titled = [p for p in r["points"] if p[0]]
        plain = [p for p in r["points"] if not p[0]]
        body = ""
        if titled:
            body += '<div class="notes-grid">' + "".join(
                f'<div class="note"><span class="note-k">{e(a)}</span><span class="note-v">{e(b)}</span></div>' for a, b in titled) + "</div>"
        if plain:
            body += '<ul class="changes">' + "".join(f"<li>{e(b)}</li>" for _, b in plain) + "</ul>"
        tag = '<span class="live">LATEST · CURRENT ROLE</span>' if r.get("current") else f'<span class="mono muted" style="font-size:12px;letter-spacing:.06em">RELEASED {r["start"][0]}</span>'
        releases += f"""<article class="release{' is-now' if r.get('current') else ''}" id="{anchor}">
<aside class="release-side"><span class="release-v">{e(r['version'])}</span><span class="mono muted" style="font-size:13px">{e(r['period'])}</span><span class="mono muted" style="font-size:13px">{fmt_duration(r['months'])}</span></aside>
<div class="release-main">
{tag}
<h2 class="release-h">{e(r['role'])}</h2>
<div class="release-meta"><span class="icon-box" aria-hidden="true">{e(r['badge'])}</span><span><strong>{e(r['company'])}</strong><br><span class="muted">{e(r['location'])}</span></span></div>
{body}
</div></article>"""

    stack = "".join(f'<span class="chip">{e(s)}</span>' for s in SITE.get("stack", []))
    stats = f"""<div class="kpis"><div><span class="kpi-n">{total_years}+</span><span class="kpi-l">years shipping</span></div>
<div><span class="kpi-n">{len(roles)}</span><span class="kpi-l">major versions</span></div>
<div><span class="kpi-n">{countries}</span><span class="kpi-l">countries worked in</span></div>
<div><span class="kpi-n">{e(roles[0]['version'])}</span><span class="kpi-l">current release</span></div></div>"""

    main = hero2("02 — Experience · Full history", 'The <em>changelog.</em>',
                 "Every role I’ve shipped, newest first, written like release notes. Each version added something the next one needed.",
                 roles[0]["version"], ("/#work", "Back home")) + \
        f"""<div class="wrap">{rail}{stats}</div>
<div class="wrap releases">{releases}</div>
<section class="wrap stack-sec"><div class="sec-head"><span class="eyebrow">Toolkit</span><h2 class="h2">What I build with.</h2></div><div class="chips">{stack}</div>
<div class="sec-links"><a href="/certifications/">Certifications →</a><a href="/projects/">Case studies →</a></div></section>""" + \
        cta_band("Need someone who has done this before?")
    page("/experience/", "Experience — Saif Islam",
         "Saif Islam’s work history as a changelog: Lead Consultant at Appsgate (Dubai), Odoo Technical Lead, Python & Odoo software engineer.",
         main, scripts='<script src="/assets/js/pages.js" defer></script>\n')


def certifications():
    def card(c, big=False):
        d = datetime.date.fromisoformat(c["date"])
        verify = (f'<a class="cred-cta" href="{e(c["url"])}" target="_blank" rel="noopener">Verify credential ↗</a>' if c.get("url")
                  else '<span class="cred-cta muted">Credential on request</span>')
        status = '<span class="live">VERIFIED</span>' if c.get("verified") else '<span class="mono muted" style="font-size:12px;letter-spacing:.06em">COMPLETED</span>'
        return f"""<article class="cred{' is-feat' if big else ''}">
<div class="cred-top"><span class="cred-badge" aria-hidden="true">{e(c['badge'])}</span>{status}</div>
<div class="cred-body"><span class="mono" style="font-size:12px;letter-spacing:.06em;color:{'#F08A64' if big else '#B23A15'}">{e(c['issuer'].upper())}</span>
<h2 class="cred-h">{e(c['name'])}</h2></div>
<div class="cred-foot"><span class="mono"><time datetime="{c['date']}">{d.strftime('%d %b %Y')}</time></span>{verify}</div>
</article>"""
    certs = sorted(CERTS, key=lambda c: c["date"], reverse=True)
    feat = [c for c in certs if c.get("featured")] or certs[:1]
    rest = [c for c in certs if c not in feat]
    issuers = sorted({c["issuer"] for c in certs})
    kpis = f"""<div class="kpis"><div><span class="kpi-n">{len(certs)}</span><span class="kpi-l">credentials</span></div>
<div><span class="kpi-n">{sum(1 for c in certs if c.get('verified'))}</span><span class="kpi-l">verified</span></div>
<div><span class="kpi-n">{sum(1 for c in certs if c['issuer'] == 'Odoo')}</span><span class="kpi-l">official Odoo certifications</span></div>
<div><span class="kpi-n">{len(issuers)}</span><span class="kpi-l">issuers: {e(', '.join(issuers))}</span></div></div>"""
    course = ""
    if COURSE:
        course = f"""<a class="cred-course" href="{e(course_url())}" target="_blank" rel="noopener sponsored">
<span class="hero-course-ic">{CAP}</span><span style="display:flex;flex-direction:column;gap:2px;flex:1"><span class="mono" style="font-size:11px;color:#B23A15;letter-spacing:.06em">PREPARING FOR THE ODOO CERTIFICATION?</span>
<strong style="font-size:18px">{e(COURSE['title'])}</strong></span><span class="cred-cta">Take my {e(COURSE['platform'])} course →</span></a>"""
    main = hero2("03 — Credentials", "Certified to <em>build it.</em>", "Professional credentials and completed coursework, newest first.",
                 "cert.", ("/#credentials", "Back home")) + \
        f"""<div class="wrap">{kpis}</div>
<div class="wrap section"><div class="cred-grid">{''.join(card(c, True) for c in feat)}{''.join(card(c) for c in rest)}</div>{course}</div>"""
    page("/certifications/", "Certifications — Saif Islam", "Saif Islam’s certifications, including Odoo 19 and Odoo 18 Functional Certification.", main)


def tutorials():
    play = ('<span class="play" aria-hidden="true"><svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor">'
            '<path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.5-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z"/></svg></span>')
    f, rest = TUTORIALS[0], TUTORIALS[1:]
    feat = f"""<a class="vfeat" href="{f['url']}" target="_blank" rel="noopener" data-video="{f['url'].rsplit('/', 1)[-1]}" data-title="{e(f['title'])}">
<span class="vthumb"><img src="{f['cover']}" alt="" loading="eager">{play}</span>
<span class="vfeat-text"><span class="pill">FEATURED · FREE COURSE</span><span class="vfeat-h">{e(f['title'])}</span>
<span style="color:#C9D0C6;font-size:17px">Start here: Odoo module development from scratch, step by step.</span>
<span class="tfeat-cta">Watch now ▶</span></span></a>"""
    cards = "".join(f"""<a class="vcard" href="{t['url']}" target="_blank" rel="noopener" data-video="{t['url'].rsplit('/', 1)[-1]}" data-title="{e(t['title'])}">
<span class="vthumb"><img src="{t['cover']}" alt="" loading="lazy">{play}</span>
<span class="mono muted" style="font-size:12px;letter-spacing:.06em">{i:02d} · YOUTUBE</span>
<span class="vcard-h">{e(t['title'])}</span></a>""" for i, t in enumerate(rest, 2))
    main = hero2("Media · Tutorials", "Watch &amp; <em>learn.</em>",
                 "Short video walkthroughs on Odoo development. Click any video to watch it right here.", "play.", ("/", "Back home")) + \
        f'<div class="wrap section">{feat}<div class="vgrid">{cards}</div></div>' + \
        cta_band("Want hands-on training for your team?", "I train teams on Odoo development, QWeb reporting and day-to-day use, so the system doesn’t depend on one person.")
    main += """<div class="vbox" hidden role="dialog" aria-modal="true" aria-label="Video player"><div class="vbox-in">
<div class="vbox-bar"><strong data-vtitle></strong><span style="display:flex;align-items:center;gap:16px"><a data-vlink target="_blank" rel="noopener">Open on YouTube ↗</a><button type="button" class="vbox-close" aria-label="Close video">×</button></span></div>
<div class="vbox-frame"></div></div></div>"""
    page("/tutorials/", "Tutorials — Saif Islam", "Free Odoo development video tutorials by Saif Islam.", main,
         scripts='<script src="/assets/js/pages.js" defer></script>\n')


# ---------------------------------------------------------------- blog: "the journal"
def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", html.unescape(re.sub(r"<[^>]+>", "", s)).lower()).strip("-")[:60]


def with_heading_ids(body):
    toc, seen = [], set()

    def rep(m):
        level, inner = m.group(1), m.group(2)
        sid = slugify(inner) or "section"
        while sid in seen:
            sid += "-2"
        seen.add(sid)
        if level == "2":
            toc.append((sid, html.unescape(re.sub(r"<[^>]+>", "", inner)).strip()))
        return f'<h{level} id="{sid}">{inner}</h{level}>'
    body = re.sub(r"<h([23])>(.*?)</h\1>", rep, body, flags=re.S)
    return body, toc


def blog():
    cats = {}
    for p in POSTS:
        cats[p["category"]] = cats.get(p["category"], 0) + 1
    chips = f'<button type="button" class="fchip" aria-pressed="true" data-cat="">All <span>{len(POSTS)}</span></button>' + "".join(
        f'<button type="button" class="fchip" aria-pressed="false" data-cat="{e(c)}">{e(c.replace("Odoo ", ""))} <span>{n}</span></button>'
        for c, n in sorted(cats.items()))
    f = POSTS[0]
    featured = f"""<a class="jfeat" href="/blog/{f['slug']}/" data-category="{e(f['category'])}" data-text="{e((f['title'] + ' ' + f['excerpt']).lower())}">
<div class="jfeat-text"><span class="mono" style="font-size:12px;color:#A9B3AB;letter-spacing:.06em">LATEST · {e(f['category'].upper())} · {f['minutes']} MIN READ</span>
<span class="jfeat-h">{e(f['title'])}</span><span style="font-size:17px;color:#C9D0C6">{e(f['excerpt'])}</span>
<span class="jfeat-cta">Read the note {ARROW}</span></div>
{f'<img src="{f["cover"]}" alt="" loading="eager">' if f.get('cover') else ''}</a>"""
    rows = "".join(f"""<a class="jrow" href="/blog/{p['slug']}/" data-category="{e(p['category'])}" data-text="{e((p['title'] + ' ' + p['excerpt']).lower())}">
<span class="jrow-date mono"><time datetime="{p['iso']}">{e(p['date'])}</time></span>
<span class="jrow-main"><span class="jrow-h">{e(p['title'])}</span><span class="jrow-x">{e(p['excerpt'])}</span></span>
<span class="jrow-meta mono">{e(p['category'].replace('Odoo ', ''))}<br>{p['minutes']} min</span>
{f'<img class="jrow-img" src="{p["cover"]}" alt="" loading="lazy">' if p.get('cover') else ''}
</a>""" for p in POSTS[1:])
    tools = f"""<div class="jbar"><div class="fchips" role="group" aria-label="Filter by category">{chips}</div>
<label class="jsearch"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-3.5-3.5"></path></svg><span class="sr">Search notes</span><input type="search" placeholder="Search notes…" data-jsearch></label></div>"""
    main = hero2("06 — Notes · The journal", "Things I <em>write.</em>",
                 "Practical notes on Odoo development and implementation, from real client work. No fluff, no filler.",
                 "notes.", ("/#notes", "Back home")) + \
        f"""<div class="wrap journal">{tools}{featured}<div class="jlist">{rows}</div>
<p class="jempty" hidden>No notes match that. Try another word or category.</p></div>""" + \
        cta_band("Want this done right on your Odoo?")
    page("/blog/", "Blog — Saif Islam", "Notes and essays on Odoo development and implementation by Saif Islam.", main,
         scripts='<script src="/assets/js/pages.js" defer></script>\n', priority="0.8")

    for i, p in enumerate(POSTS):
        newer = POSTS[i - 1] if i > 0 else None
        older = POSTS[i + 1] if i + 1 < len(POSTS) else None
        body, toc = with_heading_ids(p["body"])
        toc_html = ""
        if len(toc) >= 2:
            toc_html = '<nav class="toc" aria-label="On this page"><span class="toc-k mono">On this page</span><ol>' + \
                "".join(f'<li><a href="#{sid}">{e(t)}</a></li>' for sid, t in toc) + "</ol></nav>"
        nav = ""
        if older:
            nav += f'<a class="pnav" href="/blog/{older["slug"]}/"><span class="mono muted">← Older</span><span>{e(older["title"])}</span></a>'
        if newer:
            nav += f'<a class="pnav pnav-r" href="/blog/{newer["slug"]}/"><span class="mono muted">Newer →</span><span>{e(newer["title"])}</span></a>'
        url = f"{SITE['url']}/blog/{p['slug']}/"
        share = (f'<a href="https://www.linkedin.com/sharing/share-offsite/?url={url}" target="_blank" rel="noopener">LinkedIn</a>'
                 f'<a href="https://x.com/intent/post?url={url}&text={html.escape(p["title"])}" target="_blank" rel="noopener">X</a>'
                 f'<button type="button" data-copy-link="{url}">Copy link</button>')
        sub = f'<p class="lead">{e(p["subtitle"])}</p>' if p.get("subtitle") else ""
        cover = f'<img class="post-cover" src="{p["cover"]}" alt="">' if p.get("cover") else ""
        ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "datePublished": p["iso"],
              "author": {"@type": "Person", "name": SITE["name"], "url": SITE["url"]},
              "image": SITE["url"] + p["cover"] if p.get("cover") else None, "mainEntityOfPage": url}
        main = f"""<div class="progress" aria-hidden="true"><span></span></div>
<header class="wrap post-head"><a class="back" href="/blog/">← All notes</a>
<span class="eyebrow">{e(p['category'])} · {p['minutes']} min read</span>
<h1 class="post-h">{e(p['title'])}</h1>{sub}
<div class="byline"><span class="avatar" aria-hidden="true">SI</span><span><strong>Saif Islam</strong><br><span class="mono muted" style="font-size:13px"><time datetime="{p['iso']}">{e(p['date'])}</time> · Lead Consultant, Appsgate</span></span></div>
</header>
<div class="wrap">{cover}</div>
<div class="wrap post-grid{' no-toc' if not toc_html else ''}">
<aside class="post-aside">{toc_html}<div class="share"><span class="toc-k mono">Share</span>{share}</div></aside>
<article class="prose" data-article>{body}</article>
</div>
<div class="wrap post-end">
<div class="author"><span class="avatar avatar-lg" aria-hidden="true">SI</span><div><span class="mono muted" style="font-size:12px;letter-spacing:.06em">WRITTEN BY</span><strong style="display:block;font-size:22px">Saif Islam</strong><span class="muted">Lead Odoo consultant in Dubai. I implement Odoo by day and build products by night, and I write down what I learn.</span>
<div class="sec-links" style="padding-top:10px"><a href="/experience/">Experience →</a><a href="{SITE['linkedin']}" target="_blank" rel="noopener">LinkedIn ↗</a></div></div></div>
<div class="pnavs">{nav}</div></div>
<script type="application/ld+json">{json.dumps(ld)}</script>""" + cta_band("Want this done right on your Odoo?")
        page(f"/blog/{p['slug']}/", f"{p['title']} — Saif Islam", p["excerpt"], main, image=p.get("cover"),
             scripts='<script src="/assets/js/pages.js" defer></script>\n')


# ---------------------------------------------------------------- tools
TERMINAL = """<div class="term" aria-hidden="true"><div class="term-bar"><i></i><i></i><i></i><span>root@server: ~</span></div>
<pre class="term-body" data-typer>$ sudo bash install_odoo19.sh
<span class="t-c">==> Odoo 19 Production Docker Installer</span>
<span class="t-d">  OS ............ Ubuntu 24.04 LTS</span>
<span class="t-d">  Workers ....... 4 + 1 cron</span>
<span class="t-d">  shared_buffers  618MB</span>
<span class="t-d">  Nginx + SSL ... ready</span>
<span class="t-ok">✓ Odoo is live on :8069</span></pre></div>"""


def tools():
    soon = [("🧾", "QWeb report starter kit", "Clean invoice and statement templates to fork for your own reports."),
            ("⌨️", "Server action cheat sheet", "What works inside safe_eval, what doesn’t, and the batch-safe patterns."),
            ("✅", "Go-live readiness checklist", "The list I run before every Odoo cut-over, as a printable sheet.")]
    soon_html = "".join(f"""<div class="soon"><div style="display:flex;justify-content:space-between;align-items:center"><span class="soon-ic" aria-hidden="true">{ic}</span><span class="tag">COMING SOON</span></div>
<span class="card-title" style="font-size:20px">{e(t)}</span><span class="card-text">{e(d)}</span></div>""" for ic, t, d in soon)
    main = hero2("06 — Tools & downloads", "Things I make <em>free.</em>",
                 "Small, useful tools for the Odoo community. Everything runs in your browser: no sign-up, no email gate.",
                 "tools.", ("/#notes", "Back home")) + \
        f"""<div class="wrap section">
<a class="tfeat" href="/tools/odoo-install-script/">
<div class="tfeat-text"><span class="pill">LIVE · FREE</span><span class="tfeat-h">Odoo install script generator</span>
<span style="color:#C9D0C6;font-size:17px">A production Docker install script for Odoo 17, 18 or 19 on Ubuntu or Debian: workers, Postgres memory, swap, Nginx, optional free SSL and daily backups, pre-tuned for your server.</span>
<span class="tfeat-cta">Open the generator {ARROW}</span></div>
{TERMINAL}</a>
<div class="sec-head" style="padding-top:32px"><span class="eyebrow">In the workshop</span><h2 class="h2">Coming next.</h2></div>
<div class="soon-grid">{soon_html}</div>
</div>"""
    page("/tools/", "Tools — Saif Islam", "Free tools for the Odoo community, including a production Odoo install script generator.", main,
         scripts='<script src="/assets/js/pages.js" defer></script>\n')

    def seg(name, opts, checked):
        return "".join(f'<label class="seg"><input type="radio" name="{name}" value="{v}"{" checked" if v == checked else ""}><span>{t}</span></label>' for v, t in opts)
    main = hero2("Tools · Odoo install script", "Your server, <em>pre-tuned.</em>",
                 "Pick your OS, Odoo version and server size. The settings re-tune as you type. Everything runs in your browser.",
                 "bash", ("/tools/", "All tools")) + \
        f"""<div class="wrap section" data-install-tool>
<div class="cfg">
<form class="cfg-form" novalidate>
<fieldset class="cfg-step"><legend><span class="step-n">1</span>Operating system</legend><div class="segs">{seg("os", [("ubuntu_24_04", "Ubuntu 24.04"), ("ubuntu_22_04", "Ubuntu 22.04"), ("debian_12", "Debian 12"), ("debian_11", "Debian 11")], "ubuntu_24_04")}</div></fieldset>
<fieldset class="cfg-step"><legend><span class="step-n">2</span>Odoo version</legend><div class="segs">{seg("odoo_version", [("19", "Odoo 19"), ("18", "Odoo 18"), ("17", "Odoo 17")], "19")}</div></fieldset>
<fieldset class="cfg-step"><legend><span class="step-n">3</span>Server size</legend>
<div class="presets" role="group" aria-label="Presets"><button type="button" data-preset="2,4,40">Small<span>2 vCPU · 4 GB</span></button><button type="button" data-preset="4,8,80">Medium<span>4 vCPU · 8 GB</span></button><button type="button" data-preset="8,32,200">Large<span>8 vCPU · 32 GB</span></button></div>
<div class="fields">
<label class="field">CPU cores<input type="number" name="cpu_cores" min="1" max="128" step="1" value="2" required inputmode="numeric"></label>
<label class="field">RAM (GB)<input type="number" name="ram_gb" min="1" max="1024" step="1" value="4" required inputmode="numeric"></label>
<label class="field">Free storage (GB)<input type="number" name="storage_gb" min="5" max="10000" step="1" value="40" required inputmode="numeric"></label>
</div></fieldset>
<p data-error role="alert" hidden class="warn"></p>
</form>
<aside class="cfg-out" aria-live="polite">
<span class="mono" style="font-size:12px;color:#A9B3AB;letter-spacing:.06em">⚡ AUTO-TUNED FOR YOU</span>
<div class="tune" data-sum-out></div>
<div class="warn" data-warn hidden style="white-space:pre-line"></div>
<div class="cfg-actions"><button type="button" class="btn-accent" data-download>Download <span data-filename></span> {ARROW}</button><button type="button" class="btn-ghost on-dark" data-copy>Copy script</button></div>
<p class="mono" style="font-size:12px;color:#A9B3AB;margin:0" data-done hidden>✓ Downloaded. On your server run: <code>sudo bash <span data-filename></span></code></p>
</aside>
</div>
<div class="term term-lg"><div class="term-bar"><i></i><i></i><i></i><span data-filename></span><button type="button" class="term-toggle" data-expand aria-expanded="false">Show full script</button></div><pre class="term-code"><code data-code></code></pre></div>
</div>"""
    page("/tools/odoo-install-script/", "Odoo install script generator (Ubuntu, Debian) — Saif Islam",
         "Generate a production Docker install script for Odoo 17, 18 or 19 on Ubuntu or Debian, pre-tuned for your CPU, RAM and storage.",
         main, scripts='<script src="/assets/js/install-script.js" defer></script>\n', priority="0.8")


def not_found():
    links = "".join(f'<a class="lost-link" href="{h}"><span class="mono muted">{i:02d}</span>{t}<span aria-hidden="true">→</span></a>'
                    for i, (h, t) in enumerate([("/", "Home"), ("/projects/", "Case studies"), ("/experience/", "Experience"),
                                                ("/blog/", "Blog"), ("/tools/", "Free tools"), ("/#talk", "Discuss a project")], 1))
    main = hero2("Error 404", "This page took a <em>different route.</em>",
                 "The page you were looking for isn’t here. It may have moved when the site was rebuilt. Try one of these instead:",
                 "404") + f'<div class="wrap section"><nav class="lost" aria-label="Popular pages">{links}</nav></div>'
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
