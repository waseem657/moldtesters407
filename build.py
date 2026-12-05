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
            html = bust(html)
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
    print('Built %d pages, %d in sitemap -> %s' % (count, len(sitemap), OUT))


if __name__ == '__main__':
    main()
