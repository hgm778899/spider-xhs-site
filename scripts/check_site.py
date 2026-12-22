#!/usr/bin/env python3
"""Static self-check for the public landing page.

Runs with the Python standard library only, so it can be executed locally and
in GitHub Actions without installing dependencies.  It validates the things
that tend to break silently on a hand-written static site:

* every local asset (HTML + CSS references) exists and is non-empty;
* every in-page anchor resolves to a unique id;
* required sections, meta tags, contact entries and structured data exist;
* FAQPage JSON-LD questions match the visible FAQ items;
* sitemap / robots / .nojekyll are present and reference the public URL;
* no placeholder strings or private repository paths leak into the page.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://hgm778899.github.io/spider-xhs-site/"
REQUIRED_SECTIONS = [
    "top",
    "features",
    "screens",
    "versions",
    "scenarios",
    "architecture",
    "delivery",
    "compare",
    "faq",
    "contact",
]
REQUIRED_ASSETS = [
    "assets/images/wechat-qr.png",
    "assets/images/cross-publish.png",
    "assets/images/mobile-check.png",
    "assets/images/decision-closure.png",
    "assets/images/strategy-panel.png",
    "assets/images/strategy-ops.png",
    "assets/images/change-audit.png",
    "assets/images/api-keys-space.png",
    "assets/images/space-insights.png",
    "assets/images/planner.png",
    "assets/images/maintenance.png",
    "assets/images/demo-poster.webp",
    "assets/videos/demo.mp4",
]
REQUIRED_META = [
    ("name", "description"),
    ("name", "viewport"),
    ("property", "og:title"),
    ("property", "og:description"),
    ("property", "og:image"),
    ("property", "og:url"),
    ("name", "twitter:card"),
]
PLACEHOLDERS = ("TODO", "FIXME", "REPLACE_ME", "lorem ipsum", "example.com")


class SiteParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.anchors: list[str] = []
        self.local_refs: list[tuple[str, str]] = []
        self.images: list[dict[str, str | None]] = []
        self.meta: dict[tuple[str, str], str] = {}
        self.canonical: str | None = None
        self.json_ld: list[str] = []
        self.stylesheets: list[str] = []
        self.scripts: list[str] = []
        self._in_json_ld = False
        self._json_buf: list[str] = []
        self.external_blank: list[tuple[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if attr.get("id"):
            self.ids.append(attr["id"] or "")
        if tag == "img":
            self.images.append(attr)
        if tag == "meta":
            key = ("name", attr.get("name") or "") if attr.get("name") else ("property", attr.get("property") or "")
            if key[1]:
                self.meta[key] = attr.get("content") or ""
        if tag == "link" and attr.get("rel") == "canonical":
            self.canonical = attr.get("href")
        if tag == "link" and attr.get("rel") == "stylesheet" and attr.get("href"):
            self.stylesheets.append(attr["href"] or "")
        if tag == "script" and attr.get("src"):
            self.scripts.append(attr["src"] or "")
        if tag == "script" and (attr.get("type") or "").lower() == "application/ld+json":
            self._in_json_ld = True
            self._json_buf = []
        if tag == "a":
            href = (attr.get("href") or "").strip()
            if href.startswith("#"):
                self.anchors.append(href[1:])
            elif attr.get("target") == "_blank":
                self.external_blank.append((href, attr.get("rel")))
        for name in ("href", "src"):
            value = (attr.get(name) or "").strip()
            if not value:
                continue
            if value.startswith(("#", "http://", "https://", "mailto:", "tel:", "data:", "javascript:")):
                continue
            self.local_refs.append((tag, value))

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._in_json_ld:
            self.json_ld.append("".join(self._json_buf))
            self._in_json_ld = False
            self._json_buf = []

    def handle_data(self, data: str) -> None:
        if self._in_json_ld:
            self._json_buf.append(data)


def _local_path(ref: str) -> Path:
    clean = unquote(urlparse(ref).path)
    return ROOT / clean.lstrip("/")


def run_checks() -> list[str]:
    errors: list[str] = []
    index_path = ROOT / "index.html"
    if not index_path.is_file():
        return ["index.html not found"]
    html = index_path.read_text(encoding="utf-8")

    parser = SiteParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception as exc:  # noqa: BLE001 - report parser failures as check errors
        errors.append(f"HTML parse failed: {exc}")

    # Unique ids + required sections
    seen: set[str] = set()
    for item in parser.ids:
        if item in seen:
            errors.append(f"duplicate id: #{item}")
        seen.add(item)
    for section in REQUIRED_SECTIONS:
        if section not in seen:
            errors.append(f"missing section id: #{section}")

    # Internal anchors resolve
    for target in parser.anchors:
        if target not in seen:
            errors.append(f"broken in-page anchor: #{target}")

    # Local assets
    checked: set[str] = set()
    for tag, ref in parser.local_refs:
        if ref in checked:
            continue
        checked.add(ref)
        path = _local_path(ref)
        if not path.is_file():
            errors.append(f"missing local asset referenced by <{tag}>: {ref}")
        elif path.stat().st_size == 0:
            errors.append(f"empty local asset: {ref}")
    for css_ref in parser.stylesheets:
        path = _local_path(css_ref)
        if path.is_file():
            css = path.read_text(encoding="utf-8")
            for match in re.finditer(r"url\(\s*['\"]?([^'\")\s]+)", css):
                ref = match.group(1)
                if ref.startswith(("data:", "http://", "https://", "#")):
                    continue
                resolved = (path.parent / urlparse(ref).path).resolve()
                if not resolved.is_file():
                    errors.append(f"missing asset referenced by {css_ref}: {ref}")
    for script in parser.scripts:
        if not _local_path(script).is_file():
            errors.append(f"missing script: {script}")

    # Required media assets (WeChat QR + demo video/poster)
    for ref in REQUIRED_ASSETS:
        path = ROOT / ref
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"missing required asset: {ref}")
    if "assets/images/wechat-qr.png" not in html:
        errors.append("contact section does not embed the WeChat QR image")
    if 'src="assets/videos/demo.mp4"' not in html:
        errors.append("page does not embed the demo video")

    # Meta tags
    for key, value in REQUIRED_META:
        if not parser.meta.get((key, value), "").strip():
            errors.append(f"missing meta {key}={value}")
    if parser.canonical != SITE_URL:
        errors.append(f"canonical should be {SITE_URL}, got {parser.canonical!r}")
    if parser.meta.get(("property", "og:url")) != SITE_URL:
        errors.append("og:url does not match canonical site URL")
    og_image = parser.meta.get(("property", "og:image"), "")
    if not og_image.startswith(SITE_URL):
        errors.append("og:image should be an absolute URL under the site URL")
    elif not _local_path(og_image[len(SITE_URL):]).is_file():
        errors.append(f"og:image file is missing: {og_image}")

    # Images need alt + existing local src (except the dynamic lightbox img)
    for img in parser.images:
        if "alt" not in img:
            errors.append(f"img without alt: {img.get('src')!r}")
        src = (img.get("src") or "").strip()
        if not src:
            if img.get("id") != "lightbox-img":
                errors.append("img with empty src")
            continue
        if src.startswith(("http://", "https://", "data:")):
            continue
        if not _local_path(src).is_file():
            errors.append(f"missing image: {src}")

    # External links opened in new tab must use rel="noopener"
    for href, rel in parser.external_blank:
        if "noopener" not in (rel or ""):
            errors.append(f'target="_blank" without rel="noopener": {href}')

    # JSON-LD validity
    types: set[str] = set()
    faq_ld: list[dict] = []
    for raw in parser.json_ld:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append(f"invalid JSON-LD: {exc}")
            continue
        kind = data.get("@type")
        types.add(kind)
        if kind == "FAQPage":
            faq_ld = data.get("mainEntity") or []
    for required in ("SoftwareApplication", "FAQPage"):
        if required not in types:
            errors.append(f"missing JSON-LD type: {required}")

    # Visible FAQ questions vs FAQPage structured data
    visible_faqs = [
        re.sub(r"<[^>]+>", "", q).strip()
        for q in re.findall(
            r'<details class="faq-item"[^>]*>.*?<summary>\s*<span>(.*?)</span>',
            html,
            flags=re.S,
        )
    ]
    ld_questions = [item.get("name", "") for item in faq_ld]
    if len(visible_faqs) < 5:
        errors.append(f"expected at least 5 visible FAQ items, found {len(visible_faqs)}")
    if visible_faqs != ld_questions:
        errors.append(
            "FAQPage JSON-LD questions do not match visible FAQ items "
            f"({len(ld_questions)} vs {len(visible_faqs)})"
        )
    for item in faq_ld:
        answer = (item.get("acceptedAnswer") or {}).get("text", "")
        if not answer.strip():
            errors.append(f"empty FAQ answer: {item.get('name')!r}")

    # Contact entries (public details must stay intact)
    for needle in ("18205592320", "mailto:953133774@qq.com", "https://github.com/hgm778899"):
        if needle not in html:
            errors.append(f"missing contact entry: {needle}")

    # Placeholders / private repo / local paths
    lowered = html.lower()
    for marker in PLACEHOLDERS:
        if marker.lower() in lowered:
            errors.append(f"placeholder text found: {marker}")
    if re.search(r"github\.com/hgm778899/spider-xhs(?!-site)", html):
        errors.append("page links to the private main repository")
    if re.search(r"(?:/Users/|/home/|file://)", html):
        errors.append("page contains an absolute local filesystem path")

    # Nav / footer consistency: each nav anchor target exists (already checked)
    # and the nav includes the key sections.
    nav_match = re.search(r'<nav class="nav-links" id="nav-links".*?</nav>', html, flags=re.S)
    if not nav_match:
        errors.append("missing primary nav")
    else:
        for section in ("features", "screens", "scenarios", "delivery", "faq", "compare"):
            if f'href="#{section}"' not in nav_match.group(0):
                errors.append(f"nav missing link to #{section}")

    # robots.txt
    robots = ROOT / "robots.txt"
    if not robots.is_file():
        errors.append("robots.txt missing")
    else:
        text = robots.read_text(encoding="utf-8")
        if f"Sitemap: {SITE_URL}sitemap.xml" not in text:
            errors.append("robots.txt does not point to the sitemap")

    # sitemap.xml
    sitemap = ROOT / "sitemap.xml"
    if not sitemap.is_file():
        errors.append("sitemap.xml missing")
    else:
        text = sitemap.read_text(encoding="utf-8")
        if f"<loc>{SITE_URL}</loc>" not in text:
            errors.append("sitemap.xml does not list the canonical URL")
        dates = re.findall(r"<lastmod>(\d{4}-\d{2}-\d{2})</lastmod>", text)
        if not dates:
            errors.append("sitemap.xml has no lastmod date")
        for raw_date in dates:
            try:
                date.fromisoformat(raw_date)
            except ValueError:
                errors.append(f"invalid sitemap lastmod: {raw_date}")
            if raw_date > date.today().isoformat():
                errors.append(f"sitemap lastmod is in the future: {raw_date}")

    # GitHub Pages files
    if not (ROOT / ".nojekyll").is_file():
        errors.append(".nojekyll missing (GitHub Pages would run Jekyll)")

    return errors


def main() -> int:
    errors = run_checks()
    if errors:
        print(f"site check failed ({len(errors)} issue(s)):")
        for err in errors:
            print(f"  - {err}")
        return 1
    assets = len(list((ROOT / "assets").rglob("*")))
    print(f"site check passed: index.html, assets ({assets} entries), sitemap, robots, JSON-LD, FAQ sync OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
