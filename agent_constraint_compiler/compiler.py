"""Compile operating rules -> constraint set, with static analysis. No runtime enforcement."""
import itertools
from .lexicon import vague_terms_in

def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)

def _attr_constraint(preds):
    """Normalize predicates for one attr into a dict describing the allowed region."""
    eq_vals, in_sets, not_in_vals, ne_vals = [], [], set(), set()
    low, low_inc, high, high_inc = None, True, None, True
    for p in preds:
        v = p.value
        if p.op == "eq": eq_vals.append(v)
        elif p.op == "ne": ne_vals.add(v) if not isinstance(v, list) else ne_vals.update(v)
        elif p.op == "in": in_sets.append(set(v))
        elif p.op == "not_in": not_in_vals.update(v)
        elif p.op in ("gt", "ge"):
            inc = p.op == "ge"
            if low is None or v > low or (v == low and not inc): low, low_inc = v, inc
        elif p.op in ("lt", "le"):
            inc = p.op == "le"
            if high is None or v < high or (v == high and not inc): high, high_inc = v, inc
    return {"eq": eq_vals, "in_sets": in_sets, "not_in": not_in_vals, "ne": ne_vals,
            "low": low, "low_inc": low_inc, "high": high, "high_inc": high_inc}

def _value_ok(v, c):
    if v in c["ne"] or v in c["not_in"]: return False
    if c["low"] is not None:
        if _is_number(v):
            if v < c["low"] or (v == c["low"] and not c["low_inc"]): return False
        else: return False
    if c["high"] is not None:
        if _is_number(v):
            if v > c["high"] or (v == c["high"] and not c["high_inc"]): return False
        else: return False
    return True

def _constraints_overlap(a, b):
    """a,b are _attr_constraint dicts for same attr from two rules."""
    # eq vs eq
    eqs = a["eq"] + b["eq"]
    if len(set(map(repr, eqs))) > 1: return False
    if eqs:
        v = eqs[0]
        for c in (a, b):
            if c["in_sets"] and v not in set.intersection(*c["in_sets"]): return False
            if not _value_ok(v, c): return False
        return True
    # in sets
    sets = a["in_sets"] + b["in_sets"]
    if sets:
        inter = set.intersection(*sets) if sets else set()
        inter -= a["not_in"] | b["not_in"] | a["ne"] | b["ne"]
        candidates = [v for v in inter if _value_ok(v, a) and _value_ok(v, b)]
        return len(candidates) > 0
    # numeric interval intersection
    lows = [(c["low"], c["low_inc"]) for c in (a, b) if c["low"] is not None]
    highs = [(c["high"], c["high_inc"]) for c in (a, b) if c["high"] is not None]
    if lows or highs:
        lo = max([x[0] for x in lows]) if lows else None
        hi = min([x[0] for x in highs]) if highs else None
        if lo is not None and hi is not None:
            if lo > hi: return False
            if lo == hi:
                # need inclusivity on both sides achieving lo/hi
                lo_inc = all(inc for val, inc in lows if val == lo)
                hi_inc = all(inc for val, inc in highs if val == hi)
                if not (lo_inc and hi_inc): return False
                if lo in (a["ne"] | b["ne"] | a["not_in"] | b["not_in"]): return False
            return True
        return True
    # only ne/not_in remain -> overlap unless they exclude everything (they don't, unbounded)
    return True

def rules_overlap(r1, r2):
    attrs1 = {}
    for p in r1.predicates: attrs1.setdefault(p.attr, []).append(p)
    attrs2 = {}
    for p in r2.predicates: attrs2.setdefault(p.attr, []).append(p)
    for attr in set(attrs1) & set(attrs2):
        if not _constraints_overlap(_attr_constraint(attrs1[attr]), _attr_constraint(attrs2[attr])):
            return False
    return True

def _constraint_subset(narrow, broad):
    """Is narrow's region a subset of broad's for one attr? narrow/broad are constraint dicts or None."""
    if broad is None: return True  # broad unrestricted
    if narrow is None: return False  # narrow unrestricted but broad restricts
    # eq in narrow
    if narrow["eq"]:
        v = narrow["eq"][0]
        if len(set(map(repr, narrow["eq"]))) > 1: return True  # empty, vacuously subset
        if broad["eq"]: return broad["eq"][0] == v
        if broad["in_sets"] and v not in set.intersection(*broad["in_sets"]): return False
        return _value_ok(v, broad)
    if narrow["in_sets"]:
        inter = set.intersection(*narrow["in_sets"]) - narrow["not_in"] - narrow["ne"]
        if broad["eq"]: return inter == {broad["eq"][0]}
        if broad["in_sets"]:
            binter = set.intersection(*broad["in_sets"])
            if not inter.issubset(binter): return False
        return all(_value_ok(v, broad) for v in inter)
    # numeric intervals
    if broad["eq"] or broad["in_sets"]: return False
    # bounds: narrow low must be >= broad low, narrow high <= broad high
    if broad["low"] is not None:
        if narrow["low"] is None or narrow["low"] < broad["low"]: return False
        if narrow["low"] == broad["low"] and narrow["low_inc"] and not broad["low_inc"]: return False
    if broad["high"] is not None:
        if narrow["high"] is None or narrow["high"] > broad["high"]: return False
        if narrow["high"] == broad["high"] and narrow["high_inc"] and not broad["high_inc"]: return False
    return True

def rule_covers(broad_rule, narrow_rule):
    """broad_rule fully covers narrow_rule (same actor/action/resource/effect assumed by caller)."""
    b_attrs, n_attrs = {}, {}
    for p in broad_rule.predicates: b_attrs.setdefault(p.attr, []).append(p)
    for p in narrow_rule.predicates: n_attrs.setdefault(p.attr, []).append(p)
    for attr, preds in b_attrs.items():
        broad_c = _attr_constraint(preds)
        narrow_c = _attr_constraint(n_attrs[attr]) if attr in n_attrs else None
        if not _constraint_subset(narrow_c, broad_c): return False
    return True

def find_contradictions(rules):
    out = []
    for a, b in itertools.combinations(sorted(rules, key=lambda r: r.id), 2):
        if a.action == b.action and a.resource == b.resource and a.effect != b.effect and rules_overlap(a, b):
            out.append({"rules": [a.id, b.id], "action": a.action, "resource": a.resource,
                        "effects": [a.effect, b.effect]})
    return out

def find_subsumptions(rules):
    out = []
    ordered = sorted(rules, key=lambda r: r.id)
    for broad, narrow in itertools.permutations(ordered, 2):
        if broad.action == narrow.action and broad.resource == narrow.resource and broad.effect == narrow.effect and broad.actor == narrow.actor:
            if rule_covers(broad, narrow):
                # avoid mutual identical duplicates reporting both ways: only report when broad id < narrow id for identical
                if rule_covers(narrow, broad) and broad.id > narrow.id: continue
                out.append({"redundant_rule": narrow.id, "covered_by": broad.id,
                            "action": narrow.action, "resource": narrow.resource, "effect": narrow.effect})
    out.sort(key=lambda x: (x["redundant_rule"], x["covered_by"]))
    return out

def find_coverage_gaps(rules, resources):
    covered = {r.resource for r in rules}
    gaps = []
    for res in sorted(resources, key=lambda x: x["resource"]):
        sens = str(res.get("sensitivity", "")).lower()
        if sens in ("high", "critical") or res.get("sensitive") is True:
            if res["resource"] not in covered:
                gaps.append({"resource": res["resource"], "sensitivity": res.get("sensitivity", "high")})
    return gaps

def find_untestable(rules):
    out = []
    for r in sorted(rules, key=lambda r: r.id):
        vague = vague_terms_in(r.condition_text) if r.condition_text else []
        reasons = []
        if vague: reasons.append("vague_terms:" + ",".join(vague))
        if not r.predicates: reasons.append("no_machine_checkable_predicate")
        if reasons:
            out.append({"rule": r.id, "reasons": reasons, "vague_terms": vague})
    return out

def compile_rules(rules):
    table = []
    for r in sorted(rules, key=lambda x: (x.resource, x.action, x.actor, x.id)):
        table.append(r.to_dict())
    return table

def lint(rules, resources):
    return {"contradictions": find_contradictions(rules),
            "subsumptions": find_subsumptions(rules),
            "coverage_gaps": find_coverage_gaps(rules, resources),
            "untestable": find_untestable(rules)}

def analyze(rules, resources):
    report = lint(rules, resources)
    return {"constraint_table": compile_rules(rules), "lint_report": report,
            "summary": {"rules": len(rules), "contradictions": len(report["contradictions"]),
                        "subsumptions": len(report["subsumptions"]),
                        "coverage_gaps": len(report["coverage_gaps"]),
                        "untestable": len(report["untestable"])}}
