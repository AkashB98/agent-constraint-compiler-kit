#!/usr/bin/env python3
"""Demo: compile sample operating rules and print the lint report."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from agent_constraint_compiler import Rule
from agent_constraint_compiler.compiler import analyze

def main():
    base = pathlib.Path(__file__).parent
    rules = [Rule.from_dict(d) for d in json.loads((base / "data/sample_rules.json").read_text())]
    resources = json.loads((base / "data/resources.json").read_text())
    result = analyze(rules, resources)
    s = result["summary"]
    print(f"Compiled {s['rules']} rules -> {s['contradictions']} contradictions, {s['subsumptions']} subsumptions, {s['coverage_gaps']} coverage gaps, {s['untestable']} untestable")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
