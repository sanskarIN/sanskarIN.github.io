#!/usr/bin/env python3
"""Check the public example with a pinned Lean toolchain and audit axioms."""
import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "research/formal-verification/examples/Basic.lean"
EXPECTED = {"ResearchExamples.gap_telescopes", "ResearchExamples.add_commutes",
            "ResearchExamples.bounded_remainder"}
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}

def verify(lean):
    version = subprocess.run([lean, "--version"], check=True, capture_output=True, text=True).stdout
    if not re.search(r"version 4\.19\.0\b", version):
        raise ValueError(f"Unexpected Lean toolchain: {version}")
    source = SOURCE.read_text(encoding="utf-8")
    if re.search(r"\b(?:sorry|admit|axiom|unsafe)\b", source):
        raise ValueError("Unapproved proof placeholder or declaration")
    result = subprocess.run([lean, str(SOURCE)], check=True, capture_output=True, text=True)
    if result.stderr.strip():
        raise ValueError(result.stderr)
    report = result.stdout
    names = set()
    for line in report.splitlines():
        if "does not depend on any axioms" in line:
            match = re.search(r"'([^']+)' does not depend on any axioms", line)
            if match:
                names.add(match.group(1))
        elif "depends on axioms:" in line:
            match = re.fullmatch(r"'([^']+)' depends on axioms: \[(.*)\]", line.strip())
            if not match:
                raise ValueError(f"Unrecognized axiom report: {line}")
            names.add(match.group(1))
            axioms = {item.strip() for item in match.group(2).split(",") if item.strip()}
            if not axioms <= ALLOWED:
                raise ValueError(f"Unexpected axioms: {axioms - ALLOWED}")
    if names != EXPECTED:
        raise ValueError(f"Missing or unexpected theorem reports: {names}")
    print(version.strip())
    print(report.strip())
    print(f"Checked {len(names)} elementary examples with an explicit axiom allowlist.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lean", default="lean")
    verify(parser.parse_args().lean)
