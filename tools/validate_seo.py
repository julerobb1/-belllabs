#!/usr/bin/env python3
"""Check public HTML pages for one h1, JSON-LD, title/description length, sitemap, and llms.txt."""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from html import unescape
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://belllaboratories.net"
TITLE_MIN, TITLE_MAX = 45, 60
DESC_MIN, DESC_MAX = 120, 155
SKIP = {"lzk.html", "l-carrier-systems.html", "timelinepagebackup.html"}

H1_RE = re.compile(r"<h1\b", re.I)
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.I | re.S)
DESC_RE = re.compile(r'<meta\s+name=["\']description["\']\s+content=["\'](.*?)["\']', re.I | re.S)
CANON_RE = re.compile(r'<link\s+rel=["\']canonical["\']\s+href=["\'](.*?)["\']', re.I)
OG_RE = re.compile(r'<meta\s+property=["\']og:(title|description|url|image)["\']\s+content=["\'](.*?)["\']', re.I)
JSONLD_RE = re.compile(
    r'<script\s+type=["\']application/ld\+json["\']\s*>(.*?)</script>',
    re.I | re.S,
)
ROBOTS_RE = re.compile(r'<meta\s+name=["\']robots["\']\s+content=["\'](.*?)["\']', re.I)
IMG_RE = re.compile(r"<img\b([^>]*)>", re.I)


def text_len(value: str) -> int:
    return len(unescape(value).strip())


def public_pages() -> list[Path]:
    pages = []
    for path in sorted(ROOT.glob("*.html")):
        if path.name in SKIP:
            continue
        pages.append(path)
    return pages


def check_page(path: Path) -> list[str]:
    html = path.read_text(encoding="utf-8")
    errors = []
    robots = ROBOTS_RE.search(html)
    noindex = bool(robots and "noindex" in robots.group(1).lower())

    h1_count = len(H1_RE.findall(html))
    if h1_count != 1:
        errors.append(f"{path.name}: expected 1 <h1>, found {h1_count}")

    title_m = TITLE_RE.search(html)
    if not title_m:
        errors.append(f"{path.name}: missing <title>")
    else:
        n = text_len(title_m.group(1))
        if not noindex and not TITLE_MIN <= n <= TITLE_MAX:
            errors.append(f"{path.name}: title length {n} (target {TITLE_MIN}-{TITLE_MAX})")

    desc_m = DESC_RE.search(html)
    if not desc_m:
        errors.append(f"{path.name}: missing meta description")
    else:
        n = text_len(desc_m.group(1))
        if not noindex and not DESC_MIN <= n <= DESC_MAX:
            errors.append(f"{path.name}: description length {n} (target {DESC_MIN}-{DESC_MAX})")

    if not CANON_RE.search(html):
        errors.append(f"{path.name}: missing canonical")

    og = {m.group(1): m.group(2) for m in OG_RE.finditer(html)}
    for key in ("title", "description", "url", "image"):
        if key not in og:
            errors.append(f"{path.name}: missing og:{key}")

    blocks = JSONLD_RE.findall(html)
    if not blocks:
        errors.append(f"{path.name}: missing JSON-LD")
    else:
        try:
            data = json.loads(blocks[0])
        except json.JSONDecodeError as exc:
            errors.append(f"{path.name}: JSON-LD is not valid JSON ({exc})")
        else:
            graph = data.get("@graph", data if isinstance(data, list) else [data])
            types = []
            for node in graph:
                if not isinstance(node, dict):
                    continue
                t = node.get("@type")
                if isinstance(t, list):
                    types.extend(t)
                elif t:
                    types.append(t)
            if path.name == "index.html":
                if "WebSite" not in types or "Organization" not in types:
                    errors.append(f"{path.name}: homepage JSON-LD needs WebSite and Organization")
            elif not any(t in types for t in ("WebPage", "Article", "CollectionPage")):
                errors.append(f"{path.name}: JSON-LD needs WebPage, Article, or CollectionPage")

    for img in IMG_RE.finditer(html):
        attrs = img.group(1)
        if re.search(r"\bsrc\s*=", attrs, re.I) and not re.search(r"\balt\s*=", attrs, re.I):
            errors.append(f"{path.name}: image missing alt")
    return errors


def check_sitemap() -> list[str]:
    path = ROOT / "sitemap.xml"
    errors = []
    if not path.is_file():
        return ["sitemap.xml is missing"]
    tree = ET.parse(path)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = tree.findall("sm:url", ns)
    if not urls:
        errors.append("sitemap.xml has no <url> entries")
    seen = []
    for url in urls:
        loc = url.findtext("sm:loc", default="", namespaces=ns).strip()
        lastmod = url.findtext("sm:lastmod", default="", namespaces=ns).strip()
        if not loc.startswith(SITE):
            errors.append(f"sitemap loc outside site: {loc}")
            continue
        if not lastmod:
            errors.append(f"sitemap missing lastmod for {loc}")
        elif not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lastmod):
            errors.append(f"sitemap lastmod not YYYY-MM-DD for {loc}: {lastmod}")
        parsed = urlparse(loc)
        rel = parsed.path.rstrip("/")
        if rel in ("", "/"):
            page = ROOT / "index.html"
        else:
            page = ROOT / (rel.lstrip("/") + ".html")
        if not page.is_file():
            errors.append(f"sitemap URL has no page file: {loc} -> {page.name}")
        seen.append(loc)
    if len(seen) != len(set(seen)):
        errors.append("sitemap has duplicate URLs")
    return errors


def check_llms() -> list[str]:
    path = ROOT / "llms.txt"
    if not path.is_file():
        return ["llms.txt is missing"]
    text = path.read_text(encoding="utf-8")
    errors = []
    if "belllaboratories.net" not in text:
        errors.append("llms.txt does not name the site URL")
    if "# " not in text:
        errors.append("llms.txt is missing a markdown heading")
    linked = re.findall(r"https://belllaboratories\.net[^\s)]*", text)
    if len(linked) < 10:
        errors.append("llms.txt lists too few site URLs")
    return errors


def main() -> int:
    errors: list[str] = []
    for page in public_pages():
        errors.extend(check_page(page))
    errors.extend(check_sitemap())
    errors.extend(check_llms())
    if errors:
        print("SEO checks failed:")
        for item in errors:
            print(" -", item)
        return 1
    pages = public_pages()
    print(f"OK: {len(pages)} HTML pages, sitemap.xml, and llms.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
