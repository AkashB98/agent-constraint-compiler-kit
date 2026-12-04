# agent-constraint-compiler-kit

Compile structured operating rules into an agent constraint set, with compile-time static analysis of the rule set itself.

> Operating rules -> constraint set. This kit lints the rules before any agent ever runs under them.

Built for portfolio purposes by Akash Bhargava (marketing / portfolio data analyst moving toward Forward Deployed / Applied AI engineering). Built with AI assistance; all sample data is synthetic and deterministic.

## What it does

Input: structured rule records — not free prose.

```json
{
  "id": "R1", "actor": "support-agent", "action": "read", "resource": "customer_record",
  "effect": "allow",
  "conditions": [{"attr": "amount", "op": "le", "value": 500}],
  "condition_text": "amount at most 500"
}
```

- `effect` is one of `allow` / `deny` / `require-approval`
- `conditions` are typed predicates (`attr op value`, ops: `eq ne lt le gt ge in not_in`) joined **only by AND** — there is no OR / NOT combinator in the model, by design
- `condition_text` is free text carried for humans; it is used **only** by the untestable check, never for compilation

Output: a compiled constraint table (rules normalised and sorted by resource / action / actor / id) plus a lint report.

## The four analyses

1. **Contradiction detection** — same action + resource, different effects, and overlapping conditions. Overlap is computed per attribute: numeric interval intersection and categorical set intersection. Non-overlapping rules (e.g. `amount < 100` vs `amount >= 100`) are correctly *not* contradictions.
2. **Subsumption / redundancy** — a rule fully covered by another rule with the same actor, action, resource and effect (e.g. an unconditional deny, or a wider interval / superset, covers a narrower rule). The narrower rule is reported as redundant.
3. **Coverage gaps** — takes a `resources.json` sensitivity inventory (`resource`, `sensitivity`). Sensitive resources (`high` / `critical`, or `"sensitive": true`) with no rule at all are reported as gaps. Low-sensitivity resources are not gaps.
4. **Untestable rules** — a rule is flagged if its `condition_text` contains a term from a fixed vague-term lexicon (`appropriate`, `reasonable`, `as needed`, `sensitive`, `adequate`, `sufficient`, `proper`, `timely`, `regularly`, `periodically`, `when necessary`, `if needed`, `best effort`, …) **or** it has no machine-checkable predicate at all.

## How this differs from mcp-gateway-governance-kit

`mcp-gateway-governance-kit` checks segregation-of-duties on grants — who was actually given what. This kit lints the rule set itself for contradictions, subsumption, coverage and testability, before any grant or run exists. Different layer, different question.

The compiled table could feed shadow-mode-policy-simulator for offline what-if checks.

## Quick start

```bash
python3 demo.py            # compiles data/sample_rules.json + data/resources.json
python3 -m unittest discover -s tests -v
python3 evals/run_evals.py # rewrites evals/golden.json (byte-stable)
```

No dependencies — Python standard library only.

## Demo headline (seeded sample data)

```
Compiled 6 rules -> 1 contradictions, 1 subsumptions, 1 coverage gaps, 2 untestable
```

The sample plants one of each: R1/R2 overlap on `amount` 100–500 with opposite effects, R3 (unconditional deny) subsumes R4, `payment_token` is sensitive with no rule, and R3/R5 are untestable (no predicate / vague text).

## Evals

`evals/run_evals.py` builds a planted dataset with known ground truth — one contradiction pair, one subsumption, one coverage gap, two untestable rules, plus clean controls — and reports per-class precision / recall. Seeded results (also in `evals/golden.json`, byte-stable across runs):

| Class | Precision | Recall |
|---|---|---|
| contradiction | 1.0 | 1.0 |
| subsumption | 1.0 | 1.0 |
| coverage_gap | 1.0 | 1.0 |
| untestable | 1.0 | 1.0 |

Perfect scores are expected here: the eval is a small, planted regression set that proves the detectors fire and stay quiet on controls — it is not a benchmark on messy real-world rule sets.

## Honest limits

- **No runtime enforcement and no trace replay.** This is compile-time analysis only; it never blocks, allows, or replays an actual agent action.
- **AND-only conditions.** No OR / NOT, no nested expressions, no cross-attribute arithmetic. Rules that need those are out of scope, not silently approximated.
- **Overlap / subsumption are per-attribute.** Interval and set reasoning per attribute; it does not prove satisfiability of arbitrary combined constraints, and `ne` / `not_in` are handled conservatively on unbounded domains.
- **Coverage is only as good as the inventory.** A resource missing from `resources.json` cannot be reported as a gap.
- **The vague-term lexicon is fixed and finite.** It catches listed terms only; a rule can be vague in ways the lexicon misses, and a listed word can occasionally be used precisely.
- Different effects on the same action + resource with overlapping conditions are all reported as contradictions, including `allow` vs `require-approval` — a human should adjudicate whether that pair is a true conflict or an intended escalation.

## Layout

```
agent_constraint_compiler/  models, compiler (overlap/subset + 4 analyses), vague lexicon
data/                       sample_rules.json, resources.json (synthetic)
tests/                      unittest suite
evals/                      planted golden eval runner + golden.json
demo.py                     end-to-end demo, exit 0
```

## License

MIT — see `LICENSE`.
