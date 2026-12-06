#!/usr/bin/env python3
"""Generate static Atom endpoints from public research metadata."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = re.compile(r"/research/(?:[a-z0-9-]+/)*\Z")

def scopes(catalog):
    yield ("/research/", "Research", "all", "")
    yield ("/research/publications/", "Research publications", "kind", "publication")
    yield ("/research/notes/", "Research notes", "kind", "note")
    for category in catalog["categories"]:
        yield (category["url"], category["title"], "category", category["id"])
    for project in catalog["records"]:
        if project["kind"] == "project" and project["visibility"] == "public":
            yield (project["url"], project["title"], "project", project["id"])

def render(home, title, mode, key):
    if not URL.fullmatch(home):
        raise ValueError(f"Unsafe feed home: {home}")
    quote = lambda value: json.dumps(value, ensure_ascii=False)
    return "\n".join(["---", "layout: none", "permalink: " + home + "feed.xml", "sitemap: false",
                      "feed_title: " + quote(title), "feed_mode: " + mode,
                      "feed_key: " + quote(key), "feed_home: " + home,
                      "---", "{% include research-portal/feed.xml %}", ""])

def generate(catalog, root=ROOT, check=False):
    planned = {}
    for scope in scopes(catalog):
        text = render(*scope)
        path = root / scope[0].lstrip("/") / "feed.xml"
        if path in planned:
            raise ValueError(f"Duplicate feed: {path}")
        planned[path] = text
    for path, expected in planned.items():
        if path.exists():
            old = path.read_text(encoding="utf-8")
            if old == expected:
                continue
            if "{% include research-portal/feed.xml %}" not in old:
                raise ValueError(f"Refusing to replace authored feed: {path}")
        if check:
            raise ValueError(f"Missing or stale feed: {path}")
    for path in (root / "research").rglob("feed.xml"):
        if path not in planned and "{% include research-portal/feed.xml %}" in path.read_text(encoding="utf-8"):
            raise ValueError(f"Orphan generated feed; review before removing: {path}")
    if not check:
        for path, expected in planned.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or path.read_text(encoding="utf-8") != expected:
                path.write_text(expected, encoding="utf-8")
    return len(planned)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    catalog = json.loads((ROOT / "_data/research_portal.json").read_text(encoding="utf-8"))
    print(f"{generate(catalog, check=args.check)} research feed endpoints {'verified' if args.check else 'generated'}.")
