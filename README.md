# moldtesters407.com: static site

The website as plain HTML, CSS and a small amount of JavaScript. There is no WordPress, database or PHP.
All URLs, page titles, meta descriptions, canonical tags, Open Graph tags and schema (JSON-LD) are the
same as on the old WordPress site.

## Folders

| Folder | What it is |
|---|---|
| `src/pages/` | One folder per URL. `src/pages/contact-us/index.html` becomes `https://moldtesters407.com/contact-us/`. |
| `src/partials/` | Shared pieces: `head.html` (CSS/JS/favicons), `header.html` (logo and menu), `footer.html`, `scripts.html` (tracking codes). |
| `static/` | Copied to the site unchanged: `assets/css`, `assets/js`, `assets/fonts`, the images in `wp-content/uploads` (same image URLs as before, which matters for Google Images), `.htaccess` and `robots.txt`. |
| `public/` | **Output. Upload the contents of this folder to the server.** It is regenerated on every build, so don't edit it. It is not stored in git: run `python build.py` after cloning to create it. |

## Build

Requires Python 3.8 or newer. No packages to install.

```
python build.py
```

The build:
- inserts the header, footer and head partials into every page
- highlights the current page in the menu
- adds `?v=` cache-busting to the CSS and JS links
- writes `sitemap.xml` and `sitemap_index.xml`

Pages with a `noindex` robots tag are left out of the sitemap.

To preview locally:

```
cd public
python -m http.server 8000
```

Then open http://localhost:8000.

## Editing a page

Open `src/pages/<url>/index.html` and edit the text. Page-specific SEO tags are at the top:
`<title>`, `<meta name="description">`, `<link rel="canonical">` and the `og:` tags.
Then run `python build.py` and upload.

To change the menu or the footer, edit `src/partials/header.html` or `footer.html` once and rebuild.
The menu appears twice in `header.html`: once for desktop and once for the mobile dropdown. Update both.

## Publishing a new landing page

1. Copy a page folder that is close to what you want.
   The city pages work well, e.g. `src/pages/mold-testing-removal-sanford/` → `src/pages/mold-testing-winter-park/`.
2. Edit the copy:
   - `<title>`, meta description, `og:title`, `og:description`
   - set `<link rel="canonical">` and `og:url` to the **new** URL
   - in the JSON-LD `<script>`, replace the old URL with the new one
   - edit the body text and images (put new images in `static/wp-content/uploads/...` or `static/assets/img/`)
3. Keep the `<link rel="stylesheet" href="/assets/css/pages/....css">` line pointing to the CSS of the page you copied.
   It holds that layout's styles.
4. For ad-only pages that Google shouldn't index, set `<meta name="robots" content="noindex, follow">`.
   The build then leaves the page out of the sitemap.
5. Run `python build.py` and upload `public/`.
   The build adds the `twitter:` tags from the `og:` tags and prints `SEO WARNING` lines
   when a page is missing a title, meta description, correct canonical or has more than one `<h1>`.

### Heading rules

- One `<h1>` per page (the main page title). Sections are `<h2>`, items inside a section `<h3>`. Don't skip levels.
- Small labels above a heading ("Stage 01", "Price Overview", dates, prices) are not headings: use `<p>`.
- To change a heading's level but keep its look, add `hx<original level>`, e.g. `<h2 class="hx3 ...">`
  looks like an `<h3>`. For a `<p>` that should look like a heading, add `hx hx6` (or `hx5` and so on).

### Internal links

Every page should link to 2–3 related pages from its body text (menu and footer links don't count).
Use descriptive link text such as "mold inspection and testing", not "click here" or "learn more".

### Page speed checklist

- **Images**: save photos as WebP, about 70–80 quality and no wider than they are shown (max 1920px).
  Existing images have optimized `*-opt.webp` copies next to the originals; use those in pages.
  Keep the original JPG/PNG for `og:image` and the JSON-LD (social networks prefer them).
- Add `loading="lazy"` to every image that is not visible without scrolling, and always keep `width`/`height`.
  Images in the first screen must **not** be lazy; the main one can get `fetchpriority="high"`.
- A hero background image in CSS: add `<link rel="preload" as="image" href="..." fetchpriority="high">` to the page.
- The build preloads the main fonts of each page automatically (no layout shift when fonts arrive).
- Check a page with PageSpeed Insights (https://pagespeed.web.dev/) after publishing.

## Contact form (action needed)

The contact form at `/contact-us/` sends submissions through [Web3Forms](https://web3forms.com).
There is a free plan and no server code is needed.

1. Go to web3forms.com and enter the email address that should receive leads. They email you an access key.
2. In `src/pages/contact-us/index.html`, replace `YOUR_WEB3FORMS_ACCESS_KEY` with that key.
3. Rebuild.

A hidden "botcheck" field blocks spam bots.

## Deploy to Bluehost

1. **Back up the current WordPress site first**: files plus database, using Bluehost's backup tool.
2. Move the WordPress files out of `public_html`, into a folder outside it such as `~/wordpress-backup/`.
3. Upload everything inside `public/` to `public_html/`, including the hidden `.htaccess` file.
4. Check a few URLs, `/sitemap_index.xml`, and a 404 (for example `/does-not-exist/`).
5. In Google Search Console, resubmit `https://moldtesters407.com/sitemap_index.xml`.
6. If Bluehost has a caching layer turned on for the site (Endurance or nginx cache), purge it once.

`.htaccess` handles:
- https and non-www redirects
- 301 redirects for old WordPress links (`?p=123`, `?page_id=123`, `/feed/`, `/page-sitemap.xml`, etc.)
- gzip compression, browser caching and security headers

## Third-party pieces still in use

- **Trustindex** Google reviews widget on `/` and `/our-reviews-and-testimonials/`.
  It loads from cdn.trustindex.io as before. The review HTML is saved in the page, so new reviews will not appear on their own.
- **Google Maps** embed in the footer, and the **YouTube** video on `/featured-in-the-media/` (privacy-enhanced youtube-nocookie.com).
- Fonts are self-hosted in `static/assets/fonts/`. There are no Google Fonts requests.

## Adding Google Analytics / Tag Manager

Paste the tracking snippet into `src/partials/scripts.html` (or `head.html` if the provider says it must go in
`<head>`), then rebuild. It is added to every page.
