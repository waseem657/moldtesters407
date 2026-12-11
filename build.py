#!/usr/bin/env python3
"""Build the static site:  python build.py

  src/pages/**.html   page sources (one folder per URL, e.g. src/pages/contact-us/index.html -> /contact-us/)
  src/partials/*.html shared pieces, inserted where a page says  <!-- @include name -->
  static/             copied as-is (css, js, fonts, images, .htaccess, robots.txt)
  public/             OUTPUT - upload the contents of this folder to the web server

Also: highlights the current page in the menu, adds ?v=<hash> cache-busting to
/assets/ files, and writes sitemap.xml + sitemap_index.xml.
No third-party packages needed (Python 3.8+).
"""
import hashlib
import os
import re
import shutil
import sys
from datetime import date
from html import escape

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
PAGES = os.path.join(SRC, 'pages')
PARTIALS = os.path.join(SRC, 'partials')
STATIC = os.path.join(ROOT, 'static')
OUT = os.path.join(ROOT, 'public')
SITE = 'https://moldtesters407.com'


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def url_for(rel):
    """src/pages relative path -> public URL path."""
    rel = rel.replace(os.sep, '/')
    if rel == 'index.html':
        return '/'
    if rel.endswith('/index.html'):
        return '/' + rel[:-len('index.html')]
    return '/' + rel


def include_partials(html, partials, name):
    def sub(m):
        key = m.group(1)
        if key not in partials:
            sys.exit('ERROR %s: unknown partial "%s"' % (name, key))
        return partials[key].rstrip('\n')
    # partials may include other partials (one level)
    for _ in range(2):
        html = re.sub(r'<!--\s*@include\s+([\w-]+)\s*-->', sub, html)
    return html


def mark_current(html, url):
    """Highlight the menu link(s) pointing to this page, like WordPress did."""
    def sub(m):
        li_attrs, a_cls, rest = m.group(1), m.group(2), m.group(3)
        active = 'el-sub-item-active' if 'el-sub-item' in a_cls.split() else 'el-item-active'
        if 'class="' in li_attrs:
            li_attrs = li_attrs.replace('class="', 'class="current-menu-item ', 1)
        else:
            li_attrs += ' class="current-menu-item"'
        return '<li%s><a aria-current="page" class="%s %s" href="%s"%s' % (li_attrs, a_cls, active, url, rest)
    pattern = r'<li([^>]*)><a class="([^"]*)" href="%s"([^>]*>)' % re.escape(url)
    return re.sub(pattern, sub, html)


_hashes = {}


def bust(html):
    """/assets/x.css -> /assets/x.css?v=abcd1234 so browsers fetch fresh copies after changes."""
    def sub(m):
        attr, path = m.group(1), m.group(2)
        f = os.path.join(STATIC, path.lstrip('/'))
        if not os.path.isfile(f):
            print('  WARNING missing asset', path)
            return m.group(0)
        if path not in _hashes:
            with open(f, 'rb') as fh:
                _hashes[path] = hashlib.md5(fh.read()).hexdigest()[:8]
        return '%s="%s?v=%s"' % (attr, path, _hashes[path])
    return re.sub(r'(href|src)="(/assets/[^"?#]+\.(?:css|js))"', sub, html)


def lastmod_of(html, src_file):
    m = re.search(r'property="article:modified_time"[^>]*content="(\d{4}-\d{2}-\d{2})|'
                  r'content="(\d{4}-\d{2}-\d{2})[^"]*"\s+property="article:modified_time"', html)
    if m:
        return m.group(1) or m.group(2)
    return date.fromtimestamp(os.path.getmtime(src_file)).isoformat()


# Font to preload: the main heading font of the page (1 file; more would compete with images on mobile).
FONT_PRIORITY = [('Playfair Display', 'playfair-display'), ('Plus Jakarta Sans', 'plus-jakarta-sans'),
                 ('Inter', 'inter'), ('Roboto', 'roboto')]


def preload_fonts(html):
    """Preload the upright woff2 of the main fonts the page's own CSS uses, so text doesn't
    re-flow when the web font arrives (layout shift)."""
    m = re.search(r'href="(/assets/css/pages/[^"?]+\.css)', html)
    if not m or 'as="font"' in html:
        return html
    css = read(os.path.join(STATIC, m.group(1).lstrip('/')))
    css = re.sub(r'@font-face\{[^}]*\}', '', css)
    used = []
    for family, file in FONT_PRIORITY:
        if re.search(r'font-family:\s*["\']?%s["\']?\s*[,;}]' % re.escape(family), css):
            used.append(file)
    links = ''.join('<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/%s-normal.woff2" crossorigin>\n' % f
                    for f in used[:1])
    return html.replace('<link rel="stylesheet" href="/assets/css/site.css', links + '<link rel="stylesheet" href="/assets/css/site.css', 1)


def meta(html, key):
    m = re.search(r'<meta content="([^"]*)" (?:name|property)="%s">' % re.escape(key), html) or \
        re.search(r'<meta (?:name|property)="%s" content="([^"]*)">' % re.escape(key), html)
    return m.group(1) if m else None


def seo_fill(html, url, warnings):
    """Add twitter:* tags from the Open Graph tags and flag missing SEO basics."""
    if 'name="robots"' in html and 'noindex' in (meta(html, 'robots') or ''):
        return html
    add = []
    for tw, og in (('twitter:title', 'og:title'), ('twitter:description', 'og:description'),
                   ('twitter:image', 'og:image')):
        if meta(html, tw) is None and meta(html, og) is not None:
            add.append('<meta content="%s" name="%s">' % (meta(html, og), tw))
    if meta(html, 'twitter:card') is None:
        add.insert(0, '<meta content="summary_large_image" name="twitter:card">')
    if add:
        html = html.replace('</head>', '\n'.join(add) + '\n</head>', 1)
    canon = re.search(r'<link rel="canonical" href="([^"]*)"', html)
    checks = [('title', re.search(r'<title>[^<]+</title>', html)),
              ('meta description', meta(html, 'description')),
              ('canonical = %s%s' % (SITE, url), canon and canon.group(1) == SITE + url),
              ('exactly one <h1>', len(re.findall(r'<h1[\s>]', html)) == 1)]
    for what, ok in checks:
        if not ok:
            warnings.append('%s: missing/incorrect %s' % (url, what))
    return html


def main():
    # empty public/ (keep the folder itself, a preview server may be running in it)
    os.makedirs(OUT, exist_ok=True)
    for name in os.listdir(OUT):
        p = os.path.join(OUT, name)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    shutil.copytree(STATIC, OUT, dirs_exist_ok=True)

    partials = {os.path.splitext(f)[0]: read(os.path.join(PARTIALS, f))
                for f in os.listdir(PARTIALS) if f.endswith('.html')}

    sitemap = []
    warnings = []
    count = 0
    for dirpath, _, files in os.walk(PAGES):
        for fn in sorted(files):
            if not fn.endswith('.html'):
                continue
            src_file = os.path.join(dirpath, fn)
            rel = os.path.relpath(src_file, PAGES)
            url = url_for(rel)
            html = include_partials(read(src_file), partials, rel)
            html = mark_current(html, url)
            html = preload_fonts(html)
            html = bust(html)
            if fn != '404.html':
                html = seo_fill(html, url, warnings)
            write(os.path.join(OUT, rel), html)
            count += 1
            noindex = re.search(r'<meta[^>]*name="robots"[^>]*content="[^"]*noindex', html) or \
                re.search(r'<meta[^>]*content="[^"]*noindex[^"]*"[^>]*name="robots"', html)
            if fn == '404.html' or noindex:
                continue
            sitemap.append((url, lastmod_of(html, src_file)))

    sitemap.sort(key=lambda x: (x[0] != '/', x[0]))
    urls = '\n'.join('  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>\n  </url>' % (SITE, escape(u), d)
                     for u, d in sitemap)
    write(os.path.join(OUT, 'sitemap.xml'),
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n' % urls)
    newest = max(d for _, d in sitemap)
    write(os.path.join(OUT, 'sitemap_index.xml'),
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          '  <sitemap>\n    <loc>%s/sitemap.xml</loc>\n    <lastmod>%s</lastmod>\n  </sitemap>\n'
          '</sitemapindex>\n' % (SITE, newest))
    for w in warnings:
        print('  SEO WARNING', w)
    print('Built %d pages, %d in sitemap -> %s' % (count, len(sitemap), OUT))


if __name__ == '__main__':
    main()
