#!/usr/bin/env python3
"""Generate only the small Jekyll route stubs from the approved public catalog."""
import argparse
import json
import re
from pathlib import Path

from check_research_portal import ROOT, validate

def render(item, view):
    quote = lambda text: json.dumps(text, ensure_ascii=False)
    return "\n".join([
        "---", "layout: research-portal",
        "title: " + quote(item["title"]),
        "description: " + quote(item["description"]),
        "lead: " + quote(item["description"]),
        "body_class: page-research", "permalink: " + item["url"],
        "schema_type: CollectionPage", "research_view: " + view,
        "research_key: " + quote(item["id"]), "---", ""
    ])

def planned_routes(data, root=ROOT):
    routes = {}
    for group, view in (("categories", "category"), ("sections", "directory"), ("records", "record")):
        for item in data[group]:
            url = item["url"]
            if not re.fullmatch(r"/research/(?:[a-z0-9-]+/)+", url):
                raise ValueError(f"Unsafe route: {url}")
            if group == "records" and item.get("visibility") != "public":
                raise ValueError("Private research must stay outside the public repository")
            path = root / url.lstrip("/") / "index.html"
            if path in routes:
                raise ValueError(f"Duplicate route: {url}")
            routes[path] = render(item, view)
    return routes

def generate(data, root=ROOT, check=False):
    routes = planned_routes(data, root)
    # Never silently overwrite a hand-authored route or remove a public URL.
    for path, expected in routes.items():
        if path.exists():
            current = path.read_text(encoding="utf-8")
            if current == expected:
                continue
            if not current.startswith("---\nlayout: research-portal\n") or current.rstrip().splitlines()[-1] != "---":
                raise ValueError(f"Refusing to overwrite authored route: {path}")
        if check:
            raise ValueError(f"Missing or stale generated route: {path}")
    for path in (root / "research").rglob("index.html"):
        if path not in routes and path.read_text(encoding="utf-8").startswith("---\nlayout: research-portal\n"):
            raise ValueError(f"Orphan research route; review before removal: {path}")
    if not check:
        for path, expected in routes.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or path.read_text(encoding="utf-8") != expected:
                path.write_text(expected, encoding="utf-8")
    validate(data, root)
    return len(routes)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = json.loads((ROOT / "_data/research_portal.json").read_text(encoding="utf-8"))
    print(f"{generate(data, check=args.check)} research route stubs {'verified' if args.check else 'generated'}.")
