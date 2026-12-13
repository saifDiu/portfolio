# saifislam.online

Personal portfolio of Saif Islam: Odoo ERP & automation. A static site built with a small Python script (standard library only) and deployed to GitHub Pages by GitHub Actions on every push to `main`.

## Preview locally

```bash
python3 build.py --serve     # http://127.0.0.1:4321  (PORT=5000 python3 build.py --serve to change)
```

## Where things live

| What | File |
| --- | --- |
| Home page (the design template) | `content/home.html` |
| Contact details, social links, Cal.com link, Analytics ID | `content/data/site.json` |
| Case studies | `content/data/projects.json` |
| Work history | `content/data/experience.json` |
| Certifications (add a `url` to show a Verify link) | `content/data/certifications.json` |
| YouTube tutorials | `content/data/tutorials.json` |
| Blog posts | `content/blog/*.html` |
| Styles, scripts, fonts, images | `static/assets/` |
| Odoo install-script generator | `static/assets/js/install-script.js` + `static/assets/tools/odoo-install-template.sh` |
| Page templates and build | `build.py` |

### Add a blog post

Create `content/blog/<slug>.html`. Start it with a JSON header in an HTML comment, then the post body as HTML:

```html
<!--
{
  "slug": "my-new-post",
  "category": "Odoo Technical",
  "title": "My new post",
  "subtitle": "One-line summary shown under the title.",
  "date": "15 Dec 2026",
  "cover": "/assets/img/blog/my-cover.webp"
}
-->
<p>First paragraph…</p>
<h2>A heading</h2>
<pre>code block</pre>
```

Put images in `static/assets/img/blog/`. Read time, the blog index, the home page "Notes" block and the sitemap update automatically.

## Deployment

- **GitHub Pages:** Settings → Pages → Source: **GitHub Actions**. The workflow detects whether the site is served from a sub-folder (`username.github.io/portfolio/`) or a custom domain, and builds links to match. To test a sub-folder build locally: `BASE_PATH=/portfolio python3 build.py`.
- **Custom domain:** `build.py` writes `CNAME` (`saifislam.online`). Set the same domain under Settings → Pages, then tick **Enforce HTTPS** once the certificate is issued.
- **Old URLs:** links from the previous Odoo site (`/portfolio/...`, `/blog/<category>/<post>-N`) redirect to the new pages.
