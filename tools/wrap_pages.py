#!/usr/bin/env python3
"""Rebuild every public HTML page onto shared chrome, meta tags, and image markup."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from html import escape, unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = Path(__file__).resolve().parent / "content"
MANIFEST_PATH = ROOT / "img" / "image-sizes.json"
SITE = "https://belllaboratories.net"
OG_IMAGE = SITE + "/img/map1.jpg"
OG_IMAGE_WIDTH = 1920
OG_IMAGE_HEIGHT = 1179
ORG_ID = SITE + "/#organization"
WEBSITE_ID = SITE + "/#website"

CSS_HREF = "css/site.css"
JS_HREF = "js/site.js"

COLLECTION_PAGES = {
    "gallery.html",
    "educational-resources.html",
    "research-archives.html",
    "technical-archives.html",
    "timeline.html",
    "interactive-timeline.html",
}
ARTICLE_PAGES = {
    "amps.html",
    "bell-labs.html",
    "blit.html",
    "bob-lucky.html",
    "ccd.html",
    "coaxial-cable-systems.html",
    "ess.html",
    "history-att-longlines.html",
    "history-bell-labs.html",
    "l-carrier.html",
    "longlines-facilities.html",
    "microwave-relay.html",
    "microwave-relay-towers.html",
    "noc.html",
    "optical-maser.html",
    "photovoltaic-cell.html",
    "plan9.html",
    "preservation-efforts.html",
    "repeater-stations.html",
    "switching-systems.html",
    "technology.html",
    "telstar.html",
    "transistor.html",
    "unix.html",
    "international-locations.html",
}
PROMOTE_H2 = {
    "ccd.html",
    "coaxial-cable-systems.html",
    "im-beta.html",
    "llmap-int.html",
    "microwave-relay-towers.html",
    "optical-maser.html",
    "photovoltaic-cell.html",
    "repeater-stations.html",
    "switching-systems.html",
    "timeline.html",
    "transistor.html",
    "unix.html",
}
GALLERY_ALTS = {
    "20250304_145346": "Collapsed microwave horn-reflector antenna near a fenced area",
    "20250304_145429": "Damaged microwave relay equipment on the ground",
    "20250309_172527": "Microwave relay tower under a clear sky",
    "dhtspll1_far": "Distant view of a microwave relay tower in a field",
    "dhtspll2": "Microwave relay tower structure",
    "dhtspll3": "Framework of a microwave relay tower",
    "dhtspll4": "Microwave relay tower beside its equipment building",
    "dhtspll_Reflector_HI": "Close-up of a KS-style horn-reflector antenna",
    "dhtspll_TB": "Top of a microwave relay tower with antennas",
    "dhtspll_base": "Base of a microwave relay tower",
    "dhtspll_out": "Microwave relay tower and equipment building",
    "dhtspll_vents1": "Ventilation louvers on a Long Lines equipment building",
    "ll1": "AT&T Long Lines facility and tower",
    "transistor": "Replica or exhibit related to the Bell Labs transistor",
    "map1": "Historical AT&T Long Lines network map",
}

MANIFEST = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.exists() else {}

SKIP_WRAP = {"lzk.html", "l-carrier-systems.html", "timelinepagebackup.html"}

REMAP_SRC = {
    "images/att-longlines-network-map.jpg": "img/map1.jpg",
    "img/long-lines-facility.jpg": "img/ll1.jpg",
    "img/timeline/transistor.jpg": "img/transistor.jpg",
    "img/timeline/bell-labs-founding.jpg": "img/map1.jpg",
    "img/att truck.png": "img/att truck.jpg",
}

DROP_SRC = {
    "img/bell-labs-logo.png",
    "img/switching-hierarchy.jpg",
    "img/coaxial-diagram.jpg",
    "img/tower-diagram.jpg",
    "img/timeline/shannon-info-theory.jpg",
}

PAGES = {
    "index.html": {
        "title": "Bell Labs inventions and AT&T Long Lines history",
        "description": "Independent history of AT&T Long Lines and Bell Labs: microwave radio, L-carrier, ESS, Telstar, UNIX, and the transistor.",
        "subtitle": "Pioneering innovations in telecommunications",
        "headline": "AT&T Long Lines and Bell Labs",
        "canonical": "/",
        "fragment": "index.html",
        "discord": True,
        "csp_frame": "https://discord.com",
    },
    "404.html": {
        "title": "Page not found on this history site",
        "description": "That address is not a page on this AT&T Long Lines and Bell Labs historical site. Open the home page, gallery, or another topic from the menu.",
        "subtitle": "Page not found",
        "headline": "Page not found",
        "canonical": "/404",
        "fragment": "404.html",
        "body_class": "page-404",
        "noindex": True,
    },
    "admin.html": {
        "title": "Gallery admin for this history site",
        "description": "Owner gallery moderation for community photographs. Requires the L5_GALLERY_TOKEN secret. This page is not part of the public site.",
        "subtitle": "Administration",
        "headline": "Gallery admin",
        "canonical": "/admin",
        "fragment": "admin.html",
        "noindex": True,
        "extra_js": ["js/gallery-admin.js"],
    },
    "amps.html": {
        "title": "AMPS: Bell Labs analog cellular telephone system",
        "description": "AMPS was Bell Labs' analog cellular telephone system, the first U.S. commercial cellular service, opened in Chicago on 13 October 1983.",
        "subtitle": "Advanced Mobile Phone System",
        "headline": "AMPS",
        "canonical": "/amps",
        "fragment": "amps.html",
    },
    "bell-labs.html": {
        "title": "Bell Labs: Bell Telephone Laboratories history",
        "description": "Bell Labs, founded in 1925, was the Bell System research lab behind the transistor, UNIX, Telstar, ESS, information theory, and the CCD.",
        "subtitle": "Bell Telephone Laboratories",
        "headline": "Bell Labs",
        "canonical": "/bell-labs",
        "fragment": "bell-labs.html",
    },
    "blit.html": {
        "title": "Blit terminal from Bell Labs, the UNIX display",
        "description": "The Blit was a programmable bitmap graphics terminal designed at Bell Labs in the early 1980s for UNIX research systems, later known as the Jerq.",
        "subtitle": "Bitmap terminal",
        "headline": "Blit",
        "canonical": "/blit",
        "fragment": "blit.html",
    },
    "bob-lucky.html": {
        "title": "Robert W. Lucky: Bell Labs adaptive equalization",
        "description": "Robert W. Lucky is the Bell Labs engineer known for adaptive equalization, which made high-speed data practical on ordinary telephone channels.",
        "subtitle": "Engineer and author",
        "headline": "Robert W. Lucky",
        "canonical": "/bob-lucky",
        "fragment": "bob-lucky.html",
    },
    "ccd.html": {
        "title": "Charge-coupled device (CCD) at Bell Labs, 1969",
        "description": "The charge-coupled device was invented at Bell Labs in 1969 by Willard Boyle and George E. Smith. Their work later received a Nobel Prize in Physics.",
        "subtitle": "Digital imaging",
        "headline": "Charge-coupled device (CCD)",
        "canonical": "/ccd",
    },
    "coaxial-cable-systems.html": {
        "title": "AT&T Long Lines coaxial cable L-carrier routes",
        "description": "AT&T Long Lines coaxial cable routes carried L-carrier analog telephone and television circuits underground across the United States.",
        "subtitle": "Underground long-distance plant",
        "headline": "Coaxial cable systems",
        "canonical": "/coaxial-cable-systems",
    },
    "contribute.html": {
        "title": "Contribute photographs and documents to this site",
        "description": "How to contribute photographs of Long Lines sites, documents, or corrections to this independent historical site about Bell Labs and AT&T Long Lines.",
        "subtitle": "Help document the network",
        "headline": "Contribute",
        "canonical": "/contribute",
        "fragment": "contribute.html",
    },
    "educational-resources.html": {
        "title": "Educational resources for Bell Labs and Long Lines",
        "description": "Reading paths and primary sources for Bell Labs inventions and AT&T Long Lines technology, including BSTJ papers, timelines, and remaining field sites.",
        "subtitle": "For students and teachers",
        "headline": "Educational resources",
        "canonical": "/educational-resources",
        "fragment": "educational-resources.html",
    },
    "ess.html": {
        "title": "Electronic Switching System (ESS) at Bell Labs",
        "description": "The No. 1 ESS, first in commercial service at Succasunna, New Jersey, on 30 May 1965, brought stored-program control to Bell System switching.",
        "subtitle": "Stored-program telephone switching",
        "headline": "Electronic Switching System (ESS)",
        "canonical": "/ess",
        "fragment": "ess.html",
    },
    "gallery.html": {
        "title": "Gallery of AT&T Long Lines towers and stations",
        "description": "Photographs of remaining AT&T Long Lines microwave towers, horn-reflector antennas, and equipment buildings, including community submissions.",
        "subtitle": "Photographs of the plant",
        "headline": "Gallery",
        "canonical": "/gallery",
        "gallery": True,
        "extra_js": ["js/gallery.js"],
    },
    "history-att-longlines.html": {
        "title": "History of AT&T Long Lines, U.S. long-distance",
        "description": "How AT&T Long Lines built the United States long-distance telephone and television network from open wire and coaxial cable to microwave and fiber.",
        "subtitle": "Long-distance history",
        "headline": "History of AT&T Long Lines",
        "canonical": "/history-att-longlines",
    },
    "history-bell-labs.html": {
        "title": "Bell Telephone Laboratories history since 1925",
        "description": "Bell Telephone Laboratories from its founding in 1925 through corporate successors, including the transistor, UNIX, Telstar, and several Nobel Prizes.",
        "subtitle": "History of the laboratory",
        "headline": "History of Bell Labs",
        "canonical": "/history-bell-labs",
    },
    "im-beta.html": {
        "title": "Interactive map (archived) of AT&T Long Lines",
        "description": "Archived beta of an interactive Long Lines map once hosted here. Current independent mapping of microwave stations is at long-lines.com.",
        "subtitle": "Archived map experiment",
        "headline": "Interactive map (archived)",
        "canonical": "/im-beta",
    },
    "interactive-timeline.html": {
        "title": "Interactive timeline - Bell Labs and Long Lines",
        "description": "A clickable timeline of Bell Labs and AT&T Long Lines milestones from 1925 onward, covering switching, radio, satellites, and computing.",
        "subtitle": "Click a year to read the event",
        "headline": "Interactive Telecommunications History Timeline",
        "canonical": "/interactive-timeline",
        "extra_js": ["js/interactive-timeline.js"],
    },
    "international-locations.html": {
        "title": "Bell Labs locations and work outside the U.S.",
        "description": "Notes on Bell Labs and Bell System work beyond the United States, including laboratories and projects that sat outside the domestic Long Lines plant.",
        "subtitle": "Beyond the U.S. plant",
        "headline": "Bell Labs Around the World",
        "canonical": "/international-locations",
    },
    "l-carrier.html": {
        "title": "The L-carrier coaxial systems of AT&T Long Lines",
        "description": "L-carrier was the Bell System analog coaxial-cable family (L1, L3, L4, L5) that carried thousands of telephone circuits underground on Long Lines routes.",
        "subtitle": "Analog coaxial carrier",
        "headline": "L-carrier",
        "canonical": "/l-carrier",
        "fragment": "l-carrier.html",
    },
    "llmap-int.html": {
        "title": "Historical map of the AT&T Long Lines network",
        "description": "A static reference to the historical AT&T Long Lines microwave and coaxial network, with links to independent maps of remaining stations.",
        "subtitle": "Network map reference",
        "headline": "Network map reference",
        "canonical": "/llmap-int",
    },
    "longlines-facilities.html": {
        "title": "AT&T Long Lines facilities, towers and stations",
        "description": "Buildings, towers, and stations that made up the AT&T Long Lines plant, from microwave relays and coaxial huts to regional operating centers.",
        "subtitle": "Stations and buildings",
        "headline": "AT&T Long Lines Facilities",
        "canonical": "/longlines-facilities",
    },
    "microwave-relay.html": {
        "title": "TD-2 microwave radio relay on AT&T Long Lines",
        "description": "AT&T Long Lines microwave radio, including the TD-2 4 GHz system and the 1951 transcontinental route that carried telephone and television.",
        "subtitle": "TD-2 and the radio backbone",
        "headline": "Microwave radio relay",
        "canonical": "/microwave-relay",
        "fragment": "microwave-relay.html",
    },
    "microwave-relay-towers.html": {
        "title": "Microwave towers and horns of AT&T Long Lines",
        "description": "Horn-reflector antennas, tower spacing, and equipment buildings of the AT&T Long Lines microwave network that once spanned the United States.",
        "subtitle": "Towers and horn-reflector antennas",
        "headline": "Microwave relay towers",
        "canonical": "/microwave-relay-towers",
    },
    "museum-project.html": {
        "title": "A museum project for Bell Labs and Long Lines",
        "description": "Early planning for a museum dedicated to Bell Labs inventions and AT&T Long Lines hardware, documents, and the people who built the network.",
        "subtitle": "A place for the hardware and the story",
        "headline": "Bell Labs Museum Project",
        "canonical": "/museum-project",
    },
    "noc.html": {
        "title": "AT&T Network Operations Center, Bedminster NJ",
        "description": "The AT&T Network Operations Center at Bedminster, New Jersey, watched the long-distance network from 1977 onward, including the remaining Long Lines plant.",
        "subtitle": "Watching the long-distance network",
        "headline": "AT&T Network Operations Center",
        "canonical": "/noc",
        "fragment": "noc.html",
    },
    "optical-maser.html": {
        "title": "Bell Labs and the optical maser, later the laser",
        "description": "Bell Labs' role in the optical maser: the Townes and Schawlow proposal that led to the laser, and later work on light in communications.",
        "subtitle": "Light amplification",
        "headline": "Optical maser and the laser",
        "canonical": "/optical-maser",
    },
    "photovoltaic-cell.html": {
        "title": "Silicon photovoltaic cell invented at Bell Labs",
        "description": "The practical silicon solar cell demonstrated at Bell Labs in 1954 by Daryl Chapin, Calvin Fuller, and Gerald Pearson, the first useful photovoltaic cell.",
        "subtitle": "The silicon solar cell",
        "headline": "Silicon photovoltaic cell",
        "canonical": "/photovoltaic-cell",
    },
    "plan9.html": {
        "title": "Plan 9 from Bell Labs, UNIX's research successor",
        "description": "Plan 9 is the distributed operating system Bell Labs developed as a research successor to UNIX. It introduced UTF-8, 9P, and per-process namespaces.",
        "subtitle": "A distributed operating system",
        "headline": "Plan 9 from Bell Labs",
        "canonical": "/plan9",
        "csp_frame": "https://9p.io https://cat-v.org",
    },
    "plan9-emulator.html": {
        "title": "Plan 9 emulator in the browser, from Bell Labs",
        "description": "Try a browser-based Plan 9 environment linked from this historical site. The emulator is a way to look at the research successor to UNIX.",
        "subtitle": "Run Plan 9 in the browser",
        "headline": "Plan 9 emulator",
        "canonical": "/plan9-emulator",
        "extra_js": ["js/plan9-emulator.js"],
        "csp_frame": "https://cat-v.org https://9p.io",
    },
    "preservation-efforts.html": {
        "title": "Preservation of remaining AT&T Long Lines sites",
        "description": "How volunteers document remaining Long Lines towers, horns, and buildings. Do not trespass on active or private sites; photograph from public ground.",
        "subtitle": "Documenting what is left",
        "headline": "Preservation efforts",
        "canonical": "/preservation-efforts",
        "fragment": "preservation-efforts.html",
    },
    "repeater-stations.html": {
        "title": "Repeater stations along AT&T Long Lines routes",
        "description": "Repeater stations amplified microwave and coaxial signals so AT&T Long Lines circuits could cross the country. Many of the buildings still stand.",
        "subtitle": "Keeping the signal alive",
        "headline": "Repeater stations",
        "canonical": "/repeater-stations",
    },
    "research-archives.html": {
        "title": "Bell Labs research archives and primary papers",
        "description": "Public collections and on-site articles for Bell Labs research: the Bell System Technical Journal, Nobel citations, UNIX, Telstar, and patents.",
        "subtitle": "Papers and collections",
        "headline": "Research archives",
        "canonical": "/research-archives",
        "fragment": "research-archives.html",
    },
    "rss-helper.html": {
        "title": "RSS feed of AT&T Long Lines and Bell Labs updates",
        "description": "How to subscribe to the RSS feed for this independent historical site about AT&T Long Lines, Bell Labs inventions, and remaining field sites.",
        "subtitle": "Site updates by RSS",
        "headline": "RSS feed",
        "canonical": "/rss-helper",
        "fragment": "rss-helper.html",
        "extra_js": ["js/rss-helper.js"],
    },
    "switching-systems.html": {
        "title": "AT&T Long Lines switching from toll boards to ESS",
        "description": "From toll boards and crossbar to No. 4 ESS: how AT&T switched long-distance calls on the Long Lines network and what replaced those machines.",
        "subtitle": "The intelligence of the network",
        "headline": "Switching systems",
        "canonical": "/switching-systems",
    },
    "technical-archives.html": {
        "title": "Bell System technical archives and documents online",
        "description": "Where to read the Bell System Technical Journal and other primary Long Lines and Bell Labs documents, plus related articles on this historical site.",
        "subtitle": "Primary sources",
        "headline": "Technical archives",
        "canonical": "/technical-archives",
        "fragment": "technical-archives.html",
    },
    "technology.html": {
        "title": "Technology behind AT&T Long Lines and Bell Labs",
        "description": "Overview of Long Lines transmission technology and Bell Labs inventions, with links to microwave radio, L-carrier, ESS, UNIX, and the transistor.",
        "subtitle": "A closer look at the technology",
        "headline": "Technology",
        "canonical": "/technology",
    },
    "telstar.html": {
        "title": "Telstar 1, the Bell Labs communications satellite",
        "description": "Telstar 1, launched 10 July 1962, was the first active satellite to relay live transatlantic television. Bell Labs built it; NASA launched it.",
        "subtitle": "The 1962 communications satellite",
        "headline": "Telstar",
        "canonical": "/telstar",
        "fragment": "telstar.html",
    },
    "timeline.html": {
        "title": "Timeline of Bell Labs and AT&T Long Lines events",
        "description": "A chronological list of major Bell Labs inventions and AT&T Long Lines network milestones, from the laboratory's founding through fiber optics.",
        "subtitle": "Dates and events",
        "headline": "Timeline",
        "canonical": "/timeline",
    },
    "transistor.html": {
        "title": "The transistor, invented at Bell Labs in 1947",
        "description": "The point-contact transistor was demonstrated at Bell Labs on 23 December 1947 by John Bardeen, Walter Brattain, and William Shockley.",
        "subtitle": "1947, Murray Hill",
        "headline": "The transistor",
        "canonical": "/transistor",
    },
    "unix.html": {
        "title": "The UNIX operating system developed at Bell Labs",
        "description": "UNIX was developed at Bell Labs from 1969 by Ken Thompson, Dennis Ritchie, and colleagues, then rewritten in C in the early 1970s.",
        "subtitle": "The operating system from Murray Hill",
        "headline": "UNIX",
        "canonical": "/unix",
    },
    "unix-emulator.html": {
        "title": "A UNIX emulator in the browser, from Bell Labs",
        "description": "Browser emulators for historical UNIX versions, linked from this Bell Labs historical site so you can try research UNIX without installing it.",
        "subtitle": "Try UNIX in the browser",
        "headline": "UNIX emulator",
        "canonical": "/unix-emulator",
        "extra_js": ["js/unix-emulator.js"],
        "csp_frame": "https://bellard.org https://copy.sh https://www.pcjs.org https://jslinux.org",
        "csp_script": "https://bellard.org https://copy.sh https://www.pcjs.org",
    },
}


def canonical_url(meta: dict) -> str:
    path = meta.get("canonical", "/")
    if path == "/":
        return SITE + "/"
    return SITE + path


def hashed_asset(rel: str) -> str:
    path = ROOT / rel.split("?")[0]
    if not path.is_file():
        return rel
    digest = hashlib.md5(path.read_bytes()).hexdigest()[:10]
    return f"{rel}?v={digest}"


def git_date(path: Path) -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%cs", "--", str(path)],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return out or None
    except (subprocess.CalledProcessError, OSError):
        return None


def lastmod_for(filename: str, meta: dict) -> str:
    dates = []
    for path in (
        ROOT / filename,
        CONTENT / meta["fragment"] if meta.get("fragment") else None,
        ROOT / "css" / "site.css",
        ROOT / "js" / "site.js",
        Path(__file__),
    ):
        if path is None:
            continue
        stamp = git_date(path)
        if stamp:
            dates.append(stamp)
        elif path.is_file():
            dates.append(
                datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d")
            )
    dates.append(datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    return max(dates)


def schema_type(filename: str) -> str:
    if filename == "index.html":
        return "WebPage"
    if filename in COLLECTION_PAGES:
        return "CollectionPage"
    if filename in ARTICLE_PAGES:
        return "Article"
    return "WebPage"


def extract_h1_text(html: str) -> str | None:
    match = re.search(r"<h1\b[^>]*>(.*?)</h1>", html, flags=re.I | re.S)
    if not match:
        return None
    text = re.sub(r"<[^>]+>", "", match.group(1))
    return unescape(text).strip() or None


def demote_extra_h1s(html: str) -> str:
    seen = {"n": 0}

    def open_tag(match: re.Match) -> str:
        seen["n"] += 1
        if seen["n"] == 1:
            return match.group(0)
        return "<h2" + (match.group(1) or "") + ">"

    html = re.sub(r"<h1(\s[^>]*)?>", open_tag, html, flags=re.I)
    seen["n"] = 0

    def close_tag(match: re.Match) -> str:
        seen["n"] += 1
        if seen["n"] == 1:
            return match.group(0)
        return "</h2>"

    return re.sub(r"</h1>", close_tag, html, flags=re.I)


def promote_first_h2(html: str) -> str | None:
    opened = {"done": False}

    def open_tag(match: re.Match) -> str:
        if opened["done"]:
            return match.group(0)
        opened["done"] = True
        return "<h1" + (match.group(1) or "") + ">"

    updated = re.sub(r"<h2(\s[^>]*)?>", open_tag, html, count=1, flags=re.I)
    if not opened["done"]:
        return None
    closed = {"done": False}

    def close_tag(match: re.Match) -> str:
        if closed["done"]:
            return match.group(0)
        closed["done"] = True
        return "</h1>"

    return re.sub(r"</h2>", close_tag, updated, count=1, flags=re.I)


def ensure_single_h1(filename: str, meta: dict, main: str) -> str:
    count = len(re.findall(r"<h1\b", main, flags=re.I))
    if count > 1:
        main = demote_extra_h1s(main)
        count = 1
    if count == 1:
        return main
    if filename in PROMOTE_H2:
        promoted = promote_first_h2(main)
        if promoted:
            return promoted
    headline = meta.get("headline") or meta["title"]
    return f"<h1>{escape(headline)}</h1>\n" + main


def organization_node() -> dict:
    return {
        "@type": "Organization",
        "@id": ORG_ID,
        "name": "AT&T Long Lines & Bell Labs Community",
        "url": SITE + "/",
        "description": (
            "Independent historical tribute to AT&T Long Lines and Bell Telephone "
            "Laboratories. Not affiliated with AT&T Inc. or Nokia Bell Labs."
        ),
        "logo": {
            "@type": "ImageObject",
            "url": SITE + "/img/favicon.ico",
        },
    }


def website_node() -> dict:
    home = PAGES["index.html"]
    return {
        "@type": "WebSite",
        "@id": WEBSITE_ID,
        "url": SITE + "/",
        "name": "AT&T Long Lines & Bell Labs",
        "description": home["description"],
        "inLanguage": "en",
        "publisher": {"@id": ORG_ID},
    }


def json_ld_for(filename: str, meta: dict, url: str, lastmod: str, headline: str) -> str:
    page_type = schema_type(filename)
    image = {
        "@type": "ImageObject",
        "url": OG_IMAGE,
        "width": OG_IMAGE_WIDTH,
        "height": OG_IMAGE_HEIGHT,
    }
    page = {
        "@type": page_type,
        "@id": url + "#webpage",
        "url": url,
        "name": meta["title"],
        "headline": headline,
        "description": meta["description"],
        "inLanguage": "en",
        "isPartOf": {"@id": WEBSITE_ID},
        "dateModified": lastmod,
        "image": image,
        "publisher": {"@id": ORG_ID},
    }
    if page_type == "Article":
        page["author"] = {"@id": ORG_ID}
        page["mainEntityOfPage"] = url
    graph: list[dict] = [organization_node()]
    if filename == "index.html":
        graph.append(website_node())
    graph.append(page)
    payload = {"@context": "https://schema.org", "@graph": graph}
    dumped = json.dumps(payload, ensure_ascii=True, indent=2)
    return f'    <script type="application/ld+json">\n{dumped}\n    </script>'


def extract_main(html: str) -> str:
    match = re.search(r"<main\b[^>]*>(.*)</main>", html, flags=re.I | re.S)
    if match:
        return match.group(1).strip()
    body = re.search(r"<body\b[^>]*>(.*)</body>", html, flags=re.I | re.S)
    if not body:
        return html
    text = body.group(1)
    text = re.sub(r"<header\b[^>]*>.*?</header>", "", text, flags=re.I | re.S)
    text = re.sub(r"<nav\b[^>]*>.*?</nav>", "", text, flags=re.I | re.S)
    text = re.sub(r"<footer\b[^>]*>.*?</footer>", "", text, flags=re.I | re.S)
    text = re.sub(r"<script\b[^>]*>.*?</script>", "", text, flags=re.I | re.S)
    return text.strip()


def image_size(path: Path) -> tuple[int | None, int | None]:
    try:
        from PIL import Image

        with Image.open(path) as im:
            return int(im.size[0]), int(im.size[1])
    except Exception:
        pass
    try:
        data = path.read_bytes()
    except OSError:
        return None, None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                break
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3):
                height = int.from_bytes(data[i + 5 : i + 7], "big")
                width = int.from_bytes(data[i + 7 : i + 9], "big")
                return width, height
            if marker in (0xD8, 0xD9) or marker == 0x01:
                i += 2
                continue
            length = int.from_bytes(data[i + 2 : i + 4], "big")
            i += 2 + length
    return None, None


def lookup_image(src: str) -> dict | None:
    src = src.strip()
    src = REMAP_SRC.get(src, src)
    if src in DROP_SRC:
        return None
    info = MANIFEST.get(src)
    if info:
        return dict(info)
    path = ROOT / src
    if not path.is_file():
        return None
    webp_path = path.with_suffix(".webp")
    webp = str(webp_path.relative_to(ROOT)).replace("\\", "/") if webp_path.is_file() else None
    width, height = image_size(path)
    return {"src": src, "webp": webp, "width": width, "height": height}


def picture_tag(info: dict, alt: str, extra_attrs: str, eager: bool = False) -> str:
    attrs = []
    if extra_attrs.strip():
        cleaned = re.sub(
            r'\s*(src|srcset|width|height|loading|fetchpriority|decoding)\s*=\s*("[^"]*"|\'[^\']*\')',
            "",
            extra_attrs,
            flags=re.I,
        )
        cleaned = re.sub(r"\s+onerror\s*=\s*(\"[^\"]*\"|'[^']*')", "", cleaned, flags=re.I)
        if cleaned.strip():
            attrs.append(cleaned.strip())
    attrs.append(f'src="{escape(info["src"], quote=True)}"')
    if alt is not None:
        attrs.append(f'alt="{escape(alt, quote=True)}"')
    if info.get("width"):
        attrs.append(f'width="{info["width"]}"')
    if info.get("height"):
        attrs.append(f'height="{info["height"]}"')
    if eager:
        attrs.append('fetchpriority="high"')
    else:
        attrs.append('loading="lazy"')
    attrs.append('decoding="async"')
    img = "<img " + " ".join(attrs) + ">"
    webp = info.get("webp")
    if webp and (ROOT / webp).is_file():
        return (
            "<picture>\n"
            f'  <source srcset="{escape(webp, quote=True)}" type="image/webp">\n'
            f"  {img}\n"
            "</picture>"
        )
    return img


IMG_TAG = re.compile(r"<img\b([^>]*?)(/?)>", flags=re.I | re.S)
PICTURE_WRAP = re.compile(
    r"<picture>\s*(?:<source\b[^>]*>\s*)*(<img\b[^>]*>)\s*</picture>",
    flags=re.I | re.S,
)


def rewrite_images(html: str) -> str:
    previous = None
    while previous != html:
        previous = html
        html = PICTURE_WRAP.sub(r"\1", html)
    first = {"done": False}

    def repl(match: re.Match) -> str:
        raw_attrs = match.group(1)
        src_m = re.search(r'\bsrc\s*=\s*["\']([^"\']+)["\']', raw_attrs, flags=re.I)
        if not src_m:
            return match.group(0)
        src = src_m.group(1)
        if src.startswith("data:") or src.startswith("http"):
            return match.group(0)
        alt_m = re.search(r'\balt\s*=\s*["\']([^"]*)["\']', raw_attrs, flags=re.I)
        alt = alt_m.group(1) if alt_m else ""
        for _ in range(3):
            unescaped = unescape(alt)
            if unescaped == alt:
                break
            alt = unescaped
        info = lookup_image(src)
        if info is None:
            return ""
        eager = not first["done"]
        first["done"] = True
        extra = re.sub(r'\s*alt\s*=\s*("[^"]*"|\'[^\']*\')', "", raw_attrs, flags=re.I)
        extra = re.sub(r'\s*src\s*=\s*("[^"]*"|\'[^\']*\')', "", extra, flags=re.I)
        extra = re.sub(r"\s*/\s*$", "", extra)
        return picture_tag(info, alt, extra, eager=eager)

    return IMG_TAG.sub(repl, html)


def build_gallery_main() -> str:
    files = sorted((ROOT / "img" / "gallery").glob("*.jpg"))
    items = []
    for path in files:
        rel = str(path.relative_to(ROOT)).replace("\\", "/")
        info = lookup_image(rel) or {"src": rel, "webp": rel.replace(".jpg", ".webp")}
        alt = GALLERY_ALTS.get(path.stem, path.stem.replace("_", " "))
        items.append("<figure class=\"figure\">" + picture_tag(info, alt, "", eager=False) + f"<figcaption>{escape(alt)}</figcaption></figure>")
    extra = []
    for rel in ("img/ll1.jpg", "img/transistor.jpg", "img/map1.jpg"):
        info = lookup_image(rel)
        if info:
            alt = GALLERY_ALTS.get(Path(rel).stem, Path(rel).stem)
            extra.append("<figure class=\"figure\">" + picture_tag(info, alt, "", eager=False) + f"<figcaption>{escape(alt)}</figcaption></figure>")
    return f"""
<section class="section">
    <h1>Gallery</h1>
    <p>Photographs of former Long Lines microwave stations, horn-reflector antennas, and equipment buildings. Locations are volunteer-documented field sites, not an official AT&amp;T collection.</p>
</section>
<section class="section">
    <h2>Community photographs</h2>
    <p>Submitted from Discord by the L5 bot. Each image is credited as <strong>Photo: name</strong>. Approved pictures go live a few per hour instead of all at once.</p>
    <p id="community-gallery-status">Loading community photographs…</p>
    <div id="community-gallery" class="image-gallery"></div>
</section>
<section class="section">
    <h2>Site collection</h2>
    <div class="image-gallery">
        {"".join(items + extra)}
    </div>
    <p>If you have additional photographs, see <a href="contribute.html">Contribute</a>.</p>
</section>
"""


def nav_html(current: str) -> str:
    def link(href: str, label: str) -> str:
        cls = ' class="active"' if href == current else ""
        return f'<a href="{href}"{cls}>{label}</a>'

    return f"""
<nav class="site-nav" aria-label="Main">
    <button type="button" class="nav-toggle" aria-controls="nav-menu" aria-expanded="false">Menu</button>
    <div id="nav-menu" class="nav-menu">
        {link("index.html", "Home")}
        <div class="dropdown">
            <button type="button" class="drop-toggle" aria-expanded="false">Technology</button>
            <div class="dropdown-content">
                {link("technology.html", "Tech overview")}
                {link("transistor.html", "Transistor")}
                {link("optical-maser.html", "Lasers")}
                {link("ccd.html", "CCD imaging")}
                {link("photovoltaic-cell.html", "Solar cell")}
                {link("unix.html", "UNIX")}
                {link("plan9.html", "Plan 9")}
                {link("blit.html", "Blit")}
                {link("amps.html", "AMPS")}
                {link("ess.html", "ESS")}
                {link("telstar.html", "Telstar")}
            </div>
        </div>
        <div class="dropdown">
            <button type="button" class="drop-toggle" aria-expanded="false">Long Lines</button>
            <div class="dropdown-content">
                {link("history-att-longlines.html", "History")}
                {link("microwave-relay.html", "Microwave relay")}
                {link("microwave-relay-towers.html", "Relay towers")}
                {link("l-carrier.html", "L-carrier")}
                {link("coaxial-cable-systems.html", "Coaxial cable")}
                {link("switching-systems.html", "Switching")}
                {link("repeater-stations.html", "Repeaters")}
                {link("longlines-facilities.html", "Facilities")}
                {link("noc.html", "Network Operations Center")}
                {link("llmap-int.html", "Network map")}
            </div>
        </div>
        <div class="dropdown">
            <button type="button" class="drop-toggle" aria-expanded="false">Bell Labs</button>
            <div class="dropdown-content">
                {link("bell-labs.html", "Overview")}
                {link("history-bell-labs.html", "History")}
                {link("bob-lucky.html", "Bob Lucky")}
                {link("unix-emulator.html", "UNIX emulator")}
                {link("plan9-emulator.html", "Plan 9 emulator")}
            </div>
        </div>
        {link("timeline.html", "Timeline")}
        {link("gallery.html", "Gallery")}
        <div class="dropdown">
            <button type="button" class="drop-toggle" aria-expanded="false">More</button>
            <div class="dropdown-content">
                {link("technical-archives.html", "Technical archives")}
                {link("research-archives.html", "Research archives")}
                {link("educational-resources.html", "Educational resources")}
                {link("preservation-efforts.html", "Preservation")}
                {link("museum-project.html", "Museum project")}
                {link("contribute.html", "Contribute")}
                {link("rss-helper.html", "RSS")}
                {link("interactive-timeline.html", "Interactive timeline")}
            </div>
        </div>
        <a href="rss.xml" class="rss-button" title="RSS feed">
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" width="16" height="16">
                <circle cx="6.18" cy="17.82" r="2.18"/>
                <path d="M4 4.44v2.83c7.03 0 12.73 5.7 12.73 12.73h2.83c0-8.59-6.97-15.56-15.56-15.56zm0 5.66v2.83c3.9 0 7.07 3.17 7.07 7.07h2.83c0-5.47-4.43-9.9-9.9-9.9z"/>
            </svg>
            <span class="sr-only">RSS</span>
        </a>
    </div>
    <button type="button" id="theme-toggle" class="theme-toggle" aria-pressed="false">Dark mode</button>
</nav>
"""


def csp_for(meta: dict) -> str:
    frames = meta.get("csp_frame", "")
    scripts = meta.get("csp_script", "")
    frame_src = f"frame-src {frames};" if frames else "frame-src 'none';"
    script_src = "'self' 'unsafe-inline'" + (f" {scripts}" if scripts else "")
    return (
        "default-src 'self'; "
        f"script-src {script_src}; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "connect-src 'self'; "
        f"{frame_src} "
        "base-uri 'self'; "
        "form-action 'self'"
    )


def render(filename: str, meta: dict, main: str) -> str:
    url = canonical_url(meta)
    title = meta["title"]
    description = meta["description"]
    subtitle = meta.get("subtitle", "Innovations in communication")
    lastmod = lastmod_for(filename, meta)
    headline = extract_h1_text(main) or meta.get("headline") or title
    extra_js = "\n".join(
        f'    <script src="{hashed_asset(src)}" defer></script>' for src in meta.get("extra_js", [])
    )
    robots = "noindex, nofollow" if meta.get("noindex") else "index, follow"
    body_class = meta.get("body_class", "")
    body_attr = f' class="{body_class}"' if body_class else ""
    og_type = "article" if schema_type(filename) == "Article" else "website"
    preload = ""
    if filename == "index.html":
        preload = '    <link rel="preload" as="image" href="img/map1.webp" type="image/webp">\n'
    discord = ""
    if meta.get("discord"):
        discord = """
    <div id="discord-widget-container" class="collapsible collapsed">
        <button type="button" id="collapse-button" aria-expanded="false" aria-controls="discord-widget-frame">+</button>
        <iframe id="discord-widget-frame" src="https://discord.com/widget?id=807000904397094913&amp;theme=dark" width="350" height="500" allowtransparency="true" title="Discord community" loading="lazy" referrerpolicy="no-referrer"></iframe>
    </div>
"""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escape(title)}</title>
    <meta name="description" content="{escape(description, quote=True)}">
    <meta name="robots" content="{robots}">
    <link rel="canonical" href="{url}">
    <meta property="og:type" content="{og_type}">
    <meta property="og:locale" content="en_US">
    <meta property="og:site_name" content="AT&amp;T Long Lines &amp; Bell Labs">
    <meta property="og:title" content="{escape(title)}">
    <meta property="og:description" content="{escape(description, quote=True)}">
    <meta property="og:url" content="{url}">
    <meta property="og:image" content="{OG_IMAGE}">
    <meta property="og:image:alt" content="Historical AT&amp;T Long Lines network map">
    <meta property="og:image:width" content="{OG_IMAGE_WIDTH}">
    <meta property="og:image:height" content="{OG_IMAGE_HEIGHT}">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{escape(title)}">
    <meta name="twitter:description" content="{escape(description, quote=True)}">
    <meta name="twitter:image" content="{OG_IMAGE}">
    <meta name="twitter:image:alt" content="Historical AT&amp;T Long Lines network map">
    <meta http-equiv="Content-Security-Policy" content="{csp_for(meta)}">
    <link rel="icon" href="favicon.ico" type="image/x-icon">
    <link rel="icon" href="img/favicon.ico" type="image/x-icon">
    <link rel="alternate" type="application/rss+xml" title="AT&amp;T Long Lines &amp; Bell Labs updates" href="rss.xml">
    <script>
        (function () {{
            try {{
                var theme = localStorage.getItem("theme");
                if (!theme) {{
                    var legacy = localStorage.getItem("darkMode");
                    if (legacy === "enabled" || legacy === "true") theme = "dark";
                    else if (legacy === "disabled" || legacy === "false") theme = "light";
                }}
                if (theme === "dark" || (!theme && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches)) {{
                    document.documentElement.classList.add("dark-mode");
                }}
            }} catch (e) {{}}
        }})();
    </script>
    <link rel="stylesheet" href="{hashed_asset(CSS_HREF)}">
{preload}    <script src="{hashed_asset(JS_HREF)}" defer></script>
{extra_js}
{json_ld_for(filename, meta, url, lastmod, headline)}
</head>
<body{body_attr}>
    <header class="site-header">
        <p class="site-brand"><a href="index.html">AT&amp;T Long Lines &amp; Bell Labs</a></p>
        <p class="tagline">{escape(subtitle)}</p>
    </header>
    {nav_html(filename)}
    <main>
        {main}
    </main>
    <footer class="site-footer">
        <p><small>This is an independent historical tribute. It is not affiliated with AT&amp;T Inc. or Nokia Bell Labs. We do not use advertising trackers.</small></p>
        <p>&copy; <span id="year"></span> AT&amp;T Long Lines &amp; Bell Labs Community. <small>Site by juler#5461.</small></p>
    </footer>
    {discord}
</body>
</html>
"""


def write_redirect() -> None:
    (ROOT / "l-carrier-systems.html").write_text(
        """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>L-carrier systems have moved</title>
    <link rel="canonical" href="https://belllaboratories.net/l-carrier">
    <meta http-equiv="refresh" content="0; url=l-carrier.html">
    <script>location.replace("l-carrier.html");</script>
</head>
<body>
    <p>L-carrier systems now live at <a href="l-carrier.html">l-carrier.html</a>.</p>
</body>
</html>
""",
        encoding="utf-8",
    )


def patch_lzk() -> None:
    path = ROOT / "lzk.html"
    text = path.read_text(encoding="utf-8")
    if "Back to site" not in text:
        text = text.replace(
            "<body>",
            '<body>\n<a href="index.html" style="position:fixed;z-index:9;top:8px;left:8px;color:#fff;background:#005a9c;padding:6px 10px;border-radius:4px;text-decoration:none;font-family:sans-serif;">Back to site</a>\n',
            1,
        )
    path.write_text(text, encoding="utf-8")


def write_robots_and_sitemap() -> None:
    (ROOT / "robots.txt").write_text(
        f"""User-agent: *
Allow: /
Disallow: /admin.html
Disallow: /admin
Disallow: /timelinepagebackup.html
Disallow: /lzk.html
Disallow: /lzk

Sitemap: {SITE}/sitemap.xml
""",
        encoding="utf-8",
    )
    urls = []
    for name, meta in PAGES.items():
        if meta.get("noindex"):
            continue
        loc = canonical_url(meta)
        lastmod = lastmod_for(name, meta)
        urls.append(
            "  <url>\n"
            f"    <loc>{escape(loc)}</loc>\n"
            f"    <lastmod>{lastmod}</lastmod>\n"
            "    <changefreq>monthly</changefreq>\n"
            "  </url>"
        )
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n",
        encoding="utf-8",
    )
    llms_lines = [
        "# AT&T Long Lines & Bell Labs",
        "",
        "> Independent historical site about AT&T Long Lines and Bell Telephone Laboratories. Not affiliated with AT&T Inc. or Nokia Bell Labs.",
        "",
        "The site documents the AT&T Long Lines long-distance plant and Bell Labs inventions with articles, photographs, timelines, and pointers to primary sources such as the Bell System Technical Journal.",
        "",
        "## Pages",
        "",
    ]
    for name, meta in PAGES.items():
        if meta.get("noindex"):
            continue
        llms_lines.append(f"- [{meta['title']}]({canonical_url(meta)}): {meta['description']}")
    llms_lines.extend(
        [
            "",
            "## Optional",
            "",
            f"- [RSS feed]({SITE}/rss.xml)",
            f"- [Sitemap]({SITE}/sitemap.xml)",
            f"- [GitHub repository](https://github.com/julerobb1/-belllabs)",
            "",
        ]
    )
    (ROOT / "llms.txt").write_text("\n".join(llms_lines), encoding="utf-8")
    (ROOT / "_redirects").write_text(
        """/l-carrier-systems /l-carrier 301
/l-carrier-systems.html /l-carrier.html 301
/recipes/* / 301
/recipes / 301
""",
        encoding="utf-8",
    )
    (ROOT / "_headers").write_text(
        """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: no-referrer
  Cache-Control: public, max-age=0, must-revalidate

/img/*
  Cache-Control: public, max-age=31536000, immutable

/css/*
  Cache-Control: public, max-age=31536000, immutable

/js/*
  Cache-Control: public, max-age=31536000, immutable

/favicon.ico
  Cache-Control: public, max-age=31536000, immutable

/img/favicon.ico
  Cache-Control: public, max-age=31536000, immutable
""",
        encoding="utf-8",
    )


def copy_favicon() -> None:
    src = ROOT / "img" / "favico.ico"
    if src.is_file():
        shutil.copy2(src, ROOT / "img" / "favicon.ico")
        shutil.copy2(src, ROOT / "favicon.ico")


def update_rss() -> None:
    path = ROOT / "rss.xml"
    text = path.read_text(encoding="utf-8")
    text = text.replace("https://belllabs.example.com", SITE)
    path.write_text(text, encoding="utf-8")


def patch_site_js_gallery() -> None:
    js_path = ROOT / "js" / "site.js"
    text = js_path.read_text(encoding="utf-8")

    def dim_for(src: str, default_w: int, default_h: int) -> tuple[int, int]:
        info = lookup_image(src) or {}
        return int(info.get("width") or default_w), int(info.get("height") or default_h)

    replacements = [
        ("img/gallery/20250304_145346.jpg", 1920, 1080),
        ("img/gallery/20250304_145429.jpg", 1920, 1080),
        ("img/gallery/20250309_172527.jpg", 1920, 1080),
        ("img/gallery/dhtspll_base.jpg", 1920, 1080),
        ("img/gallery/dhtspll_out.jpg", 1920, 1080),
        ("img/gallery/dhtspll_Reflector_HI.jpg", 1920, 1080),
        ("img/gallery/dhtspll_TB.jpg", 1920, 1080),
        ("img/gallery/dhtspll_vents1.jpg", 1920, 1080),
        ("img/gallery/dhtspll1_far.jpg", 1920, 1080),
        ("img/gallery/dhtspll2.jpg", 1920, 1080),
        ("img/gallery/dhtspll3.jpg", 1920, 1080),
        ("img/gallery/dhtspll4.jpg", 1920, 1080),
    ]
    for src, dw, dh in replacements:
        w, h = dim_for(src, dw, dh)
        text = re.sub(
            rf'(src: "{re.escape(src)}".*?width: )\d+(, height: )\d+',
            rf"\g<1>{w}\g<2>{h}",
            text,
        )
    js_path.write_text(text, encoding="utf-8")


def main() -> None:
    copy_favicon()
    patch_site_js_gallery()
    for filename, meta in PAGES.items():
        if meta.get("gallery"):
            main_html = build_gallery_main()
        elif meta.get("fragment"):
            main_html = (CONTENT / meta["fragment"]).read_text(encoding="utf-8")
        else:
            original = (ROOT / filename).read_text(encoding="utf-8", errors="replace")
            main_html = extract_main(original)
            if filename == "history-bell-labs.html" and "bell-labs.html" not in main_html:
                main_html += '<p class="related"><a href="bell-labs.html">Bell Labs overview</a> · <a href="telstar.html">Telstar</a></p>'
            if filename == "history-att-longlines.html" and "microwave-relay.html" not in main_html:
                main_html += (
                    '<p class="related"><a href="microwave-relay.html">Microwave relay</a> · '
                    '<a href="l-carrier.html">L-carrier</a> · '
                    '<a href="ess.html">ESS</a></p>'
                )
            if filename == "technology.html" and "ess.html" not in main_html:
                main_html += (
                    '<section class="section"><h2>Long Lines plant on this site</h2><ul>'
                    '<li><a href="microwave-relay.html">Microwave radio relay (TD-2)</a></li>'
                    '<li><a href="l-carrier.html">L-carrier coaxial systems</a></li>'
                    '<li><a href="ess.html">Electronic Switching System</a></li>'
                    '<li><a href="telstar.html">Telstar</a></li>'
                    "</ul></section>"
                )
        main_html = rewrite_images(main_html)
        main_html = ensure_single_h1(filename, meta, main_html)
        (ROOT / filename).write_text(render(filename, meta, main_html), encoding="utf-8")
        print("wrote", filename)
    write_redirect()
    patch_lzk()
    write_robots_and_sitemap()
    update_rss()
    print("done")


if __name__ == "__main__":
    main()
