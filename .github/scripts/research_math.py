#!/usr/bin/env python3
"""Compile restricted structured mathematical expressions into safe static MathML.

No raw HTML, arbitrary attributes, TeX macros, or remote dependencies.
The public catalog remains the source of truth; CI checks generated output.
"""
import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOKENS = {"identifier": "mi", "number": "mn", "operator": "mo", "text": "mtext"}
GROUPS = {
    "row": ("mrow", 1, 80), "frac": ("mfrac", 2, 2),
    "sub": ("msub", 2, 2), "sup": ("msup", 2, 2),
    "subsup": ("msubsup", 3, 3), "sqrt": ("msqrt", 1, 1),
    "root": ("mroot", 2, 2), "under": ("munder", 2, 2),
    "over": ("mover", 2, 2), "underover": ("munderover", 3, 3),
}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")

def demand(ok, message):
    if not ok:
        raise ValueError(message)

def render_expression(node, depth=0, budget=None):
    if budget is None:
        budget = [800]
    budget[0] -= 1
    demand(budget[0] >= 0 and depth <= 18, "Equation complexity limit exceeded")
    demand(isinstance(node, dict), "Expression must be an object")
    kind = node.get("type")
    if kind in TOKENS:
        demand(set(node) == {"type", "text"}, "Unexpected token fields")
        value = node["text"]
        demand(isinstance(value, str) and 0 < len(value) <= 160 and not any(ord(c) < 32 for c in value), "Invalid token text")
        tag = TOKENS[kind]
        return f"<{tag}>{html.escape(value)}</{tag}>"
    if kind in ("matrix", "cases", "aligned"):
        demand(set(node) == {"type", "rows"}, "Unexpected table fields")
        rows = node["rows"]
        demand(isinstance(rows, list) and 1 <= len(rows) <= 16, "Invalid row count")
        demand(all(isinstance(row, list) and 1 <= len(row) <= 16 for row in rows), "Invalid cell count")
        width = len(rows[0])
        demand(all(len(row) == width for row in rows), "Ragged equation table")
        demand(kind != "cases" or width == 2, "Cases need two columns")
        body = "".join("<mtr>" + "".join("<mtd>" + render_expression(cell, depth+1, budget) + "</mtd>" for cell in row) + "</mtr>" for row in rows)
        table = "<mtable>" + body + "</mtable>"
        if kind == "matrix":
            return "<mrow><mo>[</mo>" + table + "<mo>]</mo></mrow>"
        if kind == "cases":
            return "<mrow><mo>{</mo>" + table + "</mrow>"
        return table
    demand(kind in GROUPS and set(node) == {"type", "children"}, "Unknown or malformed expression")
    tag, low, high = GROUPS[kind]
    children = node["children"]
    demand(isinstance(children, list) and low <= len(children) <= high, "Wrong expression arity")
    return f"<{tag}>" + "".join(render_expression(child, depth+1, budget) for child in children) + f"</{tag}>"

def compile_equations(catalog):
    output = {}
    for record in catalog["records"]:
        equations = record.get("equations", [])
        demand(isinstance(equations, list) and len(equations) <= 80, "Invalid equations list")
        if not equations:
            continue
        demand(record.get("visibility") == "public", "Nonpublic equation record")
        used = set()
        result = []
        for number, equation in enumerate(equations, 1):
            demand(isinstance(equation, dict) and set(equation) == {"id", "label", "expression"}, "Invalid equation metadata")
            ident, label = equation["id"], equation["label"]
            demand(isinstance(ident, str) and SLUG.fullmatch(ident) and ident not in used, "Invalid or duplicate equation ID")
            demand(isinstance(label, str) and 0 < len(label.strip()) <= 300, "Missing equation description")
            used.add(ident)
            content = render_expression(equation["expression"])
            # Braces in generated data are not re-evaluated by Liquid.
            result.append({"id": ident, "number": number, "label": label,
                           "markup": '<math display="block" aria-label="' + html.escape(label, quote=True) + '">' + content + "</math>"})
        output[record["id"]] = result
    return output

def generate(root=ROOT, check=False):
    data = json.loads((root / "_data/research_portal.json").read_text(encoding="utf-8"))
    target = root / "_data/research_equations.json"
    expected = json.dumps(compile_equations(data), ensure_ascii=False, indent=2) + "\n"
    if check:
        demand(target.is_file() and target.read_text(encoding="utf-8") == expected, "Generated MathML is missing or stale")
    else:
        target.write_text(expected, encoding="utf-8")
    return sum(len(items) for items in json.loads(expected).values())

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(f"{generate(check=args.check)} structured equations {'verified' if args.check else 'generated'}.")
