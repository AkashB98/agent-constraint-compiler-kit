#!/usr/bin/env python3
"""Golden evals: planted contradictions, subsumptions, gaps, vague rules. Byte-stable output."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from agent_constraint_compiler import Rule, Predicate
from agent_constraint_compiler.compiler import find_contradictions, find_subsumptions, find_coverage_gaps, find_untestable

def R(id, effect, preds, text="", action="read", resource="doc", actor="agent"):
    return Rule(id=id, actor=actor, action=action, resource=resource, effect=effect, predicates=preds, condition_text=text)

def pr(pred, truth):
    pred, truth = set(pred), set(truth)
    tp = len(pred & truth); fp = len(pred - truth); fn = len(truth - pred)
    return {"precision": round(tp/(tp+fp),4) if tp+fp else 1.0,
            "recall": round(tp/(tp+fn),4) if tp+fn else 1.0, "tp": tp, "fp": fp, "fn": fn}

def main():
    rules = [
        # contradiction pair C1/C2 (overlap 100-500), plus non-overlapping control N1
        R("C1","allow",[Predicate("amount","le",500)],"amount at most 500"),
        R("C2","deny",[Predicate("amount","ge",100)],"amount at least 100"),
        R("N1","deny",[Predicate("amount","gt",900)],"amount over 900",resource="other"),
        # subsumption: S_B broad covers S_N narrow (same effect/action/resource)
        R("S_B","deny",[Predicate("region","in",["EU","US","APAC"])],"region in EU US APAC",action="export",resource="doc"),
        R("S_N","deny",[Predicate("region","eq","EU")],"region EU",action="export",resource="doc"),
        # vague / untestable
        R("V1","allow",[Predicate("level","ge",2)],"use appropriate access as needed",resource="audit"),
        R("V2","allow",[],"do the thing",action="delete",resource="audit"),
        # clean testable rule
        R("K1","allow",[Predicate("level","ge",1)],"level at least 1",resource="public_faq"),
    ]
    resources = [{"resource":"doc","sensitivity":"high"},{"resource":"audit","sensitivity":"medium"},
                 {"resource":"payment_token","sensitivity":"high"},{"resource":"public_faq","sensitivity":"low"}]
    contra_pairs = {tuple(c["rules"]) for c in find_contradictions(rules)}
    subs = {s["redundant_rule"] for s in find_subsumptions(rules)}
    gaps = {g["resource"] for g in find_coverage_gaps(rules, resources)}
    untest = {u["rule"] for u in find_untestable(rules)}
    results = {
        "contradiction": pr(contra_pairs, {("C1","C2")}),
        "subsumption": pr(subs, {"S_N"}),
        "coverage_gap": pr(gaps, {"payment_token"}),
        "untestable": pr(untest, {"V1","V2"}),
    }
    out = {"results": results}
    text = json.dumps(out, indent=2, sort_keys=True) + "\n"
    pathlib.Path(__file__).with_name("golden.json").write_text(text)
    print(text, end="")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
