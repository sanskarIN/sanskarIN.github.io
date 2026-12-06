#!/usr/bin/env python3
"""Validate the public research catalog and static routes without network access."""
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
KINDS = {"project", "problem", "publication", "note", "result", "verification",
         "experiment", "dataset", "software", "milestone"}
STRONG = {"Formally Verified", "Peer Reviewed", "Proof Reviewed", "Computationally Tested", "Resolved"}
PREFIXES = {"project": "projects", "problem": "open-problems", "publication": "publications",
            "note": "notes", "result": "mathematics/results", "verification": "formal-verification",
            "experiment": "lab", "dataset": "datasets", "software": "software", "milestone": "timeline"}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def valid_url(value):
    u = urlsplit(value)
    return u.scheme == "https" and bool(u.hostname) and not u.username and not u.password

def valid_date(value):
    return isinstance(value, str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)) and date.fromisoformat(value).isoformat() == value

def validate(data, root=ROOT):
    require(data["version"] == 1, "Unknown schema version")
    categories, sections, records, refs = (data[k] for k in ("categories", "sections", "records", "references"))
    require(set(data["statuses"]) == KINDS, "Invalid kind set")
    all_items = categories + sections + records
    ids = [x["id"] for x in all_items]
    urls = [x["url"] for x in all_items]
    require(len(ids) == len(set(ids)), "Duplicate identifiers")
    require(len(urls) == len(set(urls)), "Duplicate routes")
    category_ids = {x["id"] for x in categories}
    project_ids = {x["id"] for x in records if x["kind"] == "project"}
    ref_ids = {x["id"] for x in refs}
    require(len(ref_ids) == len(refs), "Duplicate bibliography identifiers")
    for ref in refs:
        require(re.fullmatch(r"[a-z0-9-]+", ref["id"]) and ref["citation"].strip(), "Invalid reference")
        require("url" not in ref or valid_url(ref["url"]), "Unsafe reference URL")
    for item in all_items:
        ident, url = item["id"], item["url"]
        require(re.fullmatch(r"[a-z0-9-]+(?:/[a-z0-9-]+)*", ident), f"Invalid ID: {ident}")
        require(re.fullmatch(r"/research/(?:[a-z0-9-]+/)+", url), f"Invalid route: {url}")
        for key in ("title", "description"):
            require(isinstance(item[key], str) and item[key].strip(), f"{ident}: missing {key}")
        path = root / url.lstrip("/") / "index.html"
        require(path.is_file(), f"Missing route: {url}")
        front = path.read_text(encoding="utf-8").split("---", 2)[1]
        require(f"permalink: {url}\n" in front and f'research_key: "{ident}"\n' in front, f"Route metadata mismatch: {url}")
    for c in categories:
        require(c["topics"] and len(set(c["topics"])) == len(c["topics"]), "Invalid category topics")
    for item in records:
        ident, kind = item["id"], item["kind"]
        require(item["visibility"] == "public", f"{ident}: private or draft content must stay outside public repository")
        require(kind in KINDS and item["status"] in data["statuses"][kind], f"{ident}: invalid status")
        require(item["url"] == f"/research/{PREFIXES[kind]}/{ident}/", f"{ident}: invalid kind route")
        require(item["categories"] and set(item["categories"]) <= category_ids, f"{ident}: unknown category")
        require(set(item["projects"]) <= project_ids and ident not in item["projects"], f"{ident}: invalid project link")
        require(set(item["references"]) <= ref_ids, f"{ident}: unknown reference")
        require(item["keywords"] and all(isinstance(k, str) and k.strip() for k in item["keywords"]), f"{ident}: invalid keywords")
        require(item["sections"] and all(isinstance(s, list) and len(s) == 2 and all(isinstance(t, str) and t.strip() for t in s) for s in item["sections"]), f"{ident}: invalid content sections")
        for key in ("date", "updated"):
            if key in item:
                require(valid_date(item[key]), f"{ident}: invalid {key}")
        if "date" in item and "updated" in item:
            require(item["updated"] >= item["date"], f"{ident}: reversed dates")
        if "artifact_url" in item:
            require(valid_url(item["artifact_url"]), f"{ident}: unsafe artifact URL")
        if item["status"] in STRONG or item["status"] in {"Published", "Completed", "Reproduced"}:
            require(item.get("evidence") and item.get("artifact_url"), f"{ident}: evidence and artifact required")
        if kind == "publication":
            require(item.get("authors") and all(isinstance(a, str) and a.strip() for a in item["authors"]), f"{ident}: missing publication authors")
            require(item.get("date") and item.get("publication_type"), f"{ident}: missing publication date or type")
            if "doi" in item:
                require(re.fullmatch(r"10\.\d{4,9}/\S+", item["doi"]), f"{ident}: invalid DOI format")
        if kind == "dataset":
            require(all(item.get(k) for k in ("version", "license", "format", "methodology", "limitations")), f"{ident}: missing dataset provenance")
        if kind == "result":
            require(item.get("statement") and item.get("statement_type") in {"Definition", "Axiom", "Lemma", "Proposition", "Theorem", "Corollary", "Conjecture", "Counterexample", "Remark", "Open problem"}, f"{ident}: missing mathematical statement")
        if item["status"] == "Formally Verified":
            require(all(item.get(k) for k in ("toolchain", "verification_command", "assumptions")), f"{ident}: missing verification provenance")
    return len(all_items)

if __name__ == "__main__":
    data = json.loads((ROOT / "_data/research_portal.json").read_text(encoding="utf-8"))
    print(f"Validated {validate(data)} research routes and public catalog metadata.")
