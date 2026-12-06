#!/usr/bin/env python3
"""Inspect rendered research routes, canonical links, sitemap and Atom XML."""
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = "https://sanskarin.github.io"

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.canonical = []
        self.ids = set()
        self.duplicate_ids = set()
        self.h1 = 0
        self.math = 0
        self.lang = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            if a["id"] in self.ids:
                self.duplicate_ids.add(a["id"])
            self.ids.add(a["id"])
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "h1":
            self.h1 += 1
        if tag == "math":
            self.math += 1
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical.append(a.get("href"))
        if tag == "a" and "href" in a:
            self.links.append(a["href"])

def demand(condition, message):
    if not condition:
        raise ValueError(message)

def output_path(build, route):
    path = build / route.lstrip("/")
    return path / "index.html" if route.endswith("/") else path

def audit(build, catalog):
    routes = ["/research/"] + [x["url"] for group in ("categories", "sections", "records") for x in catalog[group]]
    pages = {}
    for route in routes:
        path = output_path(build, route)
        demand(path.is_file(), f"Missing rendered route: {route}")
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        demand(page.canonical == [ORIGIN + route], f"Incorrect canonical: {route}")
        demand(page.h1 == 1 and page.lang, f"Missing page heading or language: {route}")
        demand(not page.duplicate_ids, f"Duplicate HTML identifiers: {route}: {page.duplicate_ids}")
        pages[route] = page
    for route, page in pages.items():
        for href in page.links:
            target = urlsplit(href)
            if target.netloc or target.scheme or not target.path.startswith("/research/"):
                continue
            path = output_path(build, unquote(target.path))
            demand(path.is_file(), f"Broken research link: {route} -> {href}")
            if target.fragment and target.path in pages:
                demand(unquote(target.fragment) in pages[target.path].ids, f"Broken research anchor: {href}")
    for route in ("/research/lab/prime-gap-demo/", "/research/lab/binary-entropy-demo/", "/research/lab/primorial-wheel-demo/", "/research/lab/logistic-map-demo/"):
        demand(pages[route].math >= 1, f"Missing rendered MathML: {route}")
    references = {entry["id"] for entry in catalog["references"]}
    demand(all("ref-" + ident in pages["/research/references/"].ids for ident in references), "Missing bibliography anchors")
    for route in ("/", "/about/", "/blog/", "/articles/", "/contact/", "/assets/research/portal.js", "/assets/research/portal.css"):
        demand(output_path(build, route).is_file(), f"Existing route or asset missing: {route}")
    sitemap = ET.parse(build / "sitemap.xml").getroot()
    locations = {node.text for node in sitemap.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
    demand(all(ORIGIN + route in locations for route in routes), "Research routes missing from sitemap")
    feed_routes = ["/research/feed.xml", "/research/publications/feed.xml", "/research/notes/feed.xml"]
    feed_routes += [item["url"] + "feed.xml" for item in catalog["categories"]]
    feed_routes += [item["url"] + "feed.xml" for item in catalog["records"] if item["kind"] == "project"]
    atom_ns = "{http://www.w3.org/2005/Atom}"
    for feed_route in feed_routes:
        scoped_feed = ET.parse(output_path(build, feed_route)).getroot()
        demand(scoped_feed.tag == atom_ns + "feed", f"Malformed feed: {feed_route}")
        demand(scoped_feed.findtext(atom_ns + "id") == ORIGIN + feed_route, f"Wrong feed identity: {feed_route}")
        self_links = [node.get("href") for node in scoped_feed.findall(atom_ns + "link") if node.get("rel") == "self"]
        demand(self_links == [ORIGIN + feed_route], f"Wrong feed self link: {feed_route}")
        ids = [node.findtext(atom_ns + "id") for node in scoped_feed.findall(atom_ns + "entry")]
        demand(all(ids) and len(ids) == len(set(ids)), f"Invalid feed entries: {feed_route}")
    for project in ("/research/projects/primedynamics/", "/research/projects/complexitydynamics/"):
        demand(pages[project].math >= 2, f"Missing structured equations: {project}")
    print(f"Verified {len(feed_routes)} scoped Atom feeds and structured project equations.")
    feed = ET.parse(build / "research/feed.xml").getroot()
    atom = "{http://www.w3.org/2005/Atom}"
    demand(feed.tag == atom + "feed" and feed.find(atom + "updated") is not None, "Invalid research feed")
    entries = feed.findall(atom + "entry")
    ids = [entry.findtext(atom + "id") for entry in entries]
    demand(all(ids) and len(ids) == len(set(ids)), "Duplicate or missing feed IDs")
    index = json.loads((build / "search.json").read_text(encoding="utf-8"))
    search_urls = {entry["url"] for entry in index}
    demand(set(routes) <= search_urls, "Research routes missing from global search index")
    print(f"Verified {len(routes)} rendered research pages, internal links, MathML, sitemap, Atom ({len(entries)} entries) and search integration.")

if __name__ == "__main__":
    audit(ROOT / "_site", json.loads((ROOT / "_data/research_portal.json").read_text(encoding="utf-8")))
