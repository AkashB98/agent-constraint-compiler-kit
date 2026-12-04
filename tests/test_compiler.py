import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from agent_constraint_compiler import Rule, Predicate
from agent_constraint_compiler.compiler import (
    rules_overlap, find_contradictions, find_subsumptions,
    find_coverage_gaps, find_untestable, compile_rules, analyze)

def rule(id, effect="allow", preds=None, text="", actor="agent", action="read", resource="doc"):
    return Rule(id=id, actor=actor, action=action, resource=resource, effect=effect,
                predicates=preds or [], condition_text=text)

class TestOverlap(unittest.TestCase):
    def test_numeric_overlap(self):
        a = rule("A", preds=[Predicate("amount","le",500)])
        b = rule("B", preds=[Predicate("amount","ge",100)])
        self.assertTrue(rules_overlap(a,b))
    def test_numeric_no_overlap(self):
        a = rule("A", preds=[Predicate("amount","lt",100)])
        b = rule("B", preds=[Predicate("amount","ge",100)])
        self.assertFalse(rules_overlap(a,b))
    def test_eq_overlap(self):
        a = rule("A", preds=[Predicate("region","eq","EU")])
        b = rule("B", preds=[Predicate("region","in",["EU","US"])])
        self.assertTrue(rules_overlap(a,b))
    def test_eq_no_overlap(self):
        a = rule("A", preds=[Predicate("region","eq","EU")])
        b = rule("B", preds=[Predicate("region","eq","US")])
        self.assertFalse(rules_overlap(a,b))
    def test_disjoint_attrs_overlap(self):
        a = rule("A", preds=[Predicate("amount","le",10)])
        b = rule("B", preds=[Predicate("region","eq","EU")])
        self.assertTrue(rules_overlap(a,b))
    def test_no_preds_overlap(self):
        self.assertTrue(rules_overlap(rule("A"), rule("B")))

class TestContradiction(unittest.TestCase):
    def test_found(self):
        a = rule("A","allow",[Predicate("amount","le",500)])
        b = rule("B","deny",[Predicate("amount","ge",100)])
        self.assertEqual(len(find_contradictions([a,b])),1)
    def test_same_effect_not_contradiction(self):
        a = rule("A","allow",[Predicate("amount","le",500)])
        b = rule("B","allow",[Predicate("amount","ge",100)])
        self.assertEqual(find_contradictions([a,b]),[])
    def test_different_resource_not_contradiction(self):
        a = rule("A","allow",[Predicate("amount","le",500)],resource="x")
        b = rule("B","deny",[Predicate("amount","ge",100)],resource="y")
        self.assertEqual(find_contradictions([a,b]),[])
    def test_non_overlapping_not_contradiction(self):
        a = rule("A","allow",[Predicate("amount","lt",10)])
        b = rule("B","deny",[Predicate("amount","ge",10)])
        self.assertEqual(find_contradictions([a,b]),[])

class TestSubsumption(unittest.TestCase):
    def test_unconditional_covers_conditional(self):
        broad = rule("B","deny",[],action="export")
        narrow = rule("N","deny",[Predicate("region","eq","EU")],action="export")
        res = find_subsumptions([broad,narrow])
        self.assertEqual([(r["redundant_rule"],r["covered_by"]) for r in res],[("N","B")])
    def test_wider_interval_covers_narrower(self):
        broad = rule("B","allow",[Predicate("amount","le",1000)])
        narrow = rule("N","allow",[Predicate("amount","le",500),Predicate("amount","ge",10)])
        res = find_subsumptions([broad,narrow])
        self.assertTrue(any(r["redundant_rule"]=="N" for r in res))
    def test_different_effect_not_subsumed(self):
        broad = rule("B","deny",[],action="export")
        narrow = rule("N","allow",[Predicate("region","eq","EU")],action="export")
        self.assertEqual(find_subsumptions([broad,narrow]),[])

class TestGaps(unittest.TestCase):
    def test_sensitive_uncovered_is_gap(self):
        gaps = find_coverage_gaps([rule("A")], [{"resource":"doc","sensitivity":"low"},{"resource":"vault_record","sensitivity":"high"}])
        self.assertEqual([g["resource"] for g in gaps],["vault_record"])
    def test_low_not_gap(self):
        self.assertEqual(find_coverage_gaps([], [{"resource":"x","sensitivity":"low"}]),[])

class TestUntestable(unittest.TestCase):
    def test_vague(self):
        r = rule("V", preds=[Predicate("x","ge",1)], text="use appropriate judgement")
        self.assertEqual(len(find_untestable([r])),1)
    def test_no_predicate(self):
        r = rule("V", preds=[], text="never do this")
        self.assertEqual(len(find_untestable([r])),1)
    def test_testable(self):
        r = rule("V", preds=[Predicate("x","ge",1)], text="x at least 1")
        self.assertEqual(find_untestable([r]),[])

class TestCompile(unittest.TestCase):
    def test_table_sorted_and_analyze(self):
        rules=[rule("B"),rule("A")]
        self.assertEqual([r["id"] for r in compile_rules(rules)],["A","B"])
        out=analyze(rules,[])
        self.assertEqual(out["summary"]["rules"],2)
    def test_invalid_effect(self):
        with self.assertRaises(ValueError): rule("X",effect="maybe")
    def test_and_only_model(self):
        # predicates are a flat AND list; no OR/NOT combinator exists in the model
        r=rule("A",preds=[Predicate("x","eq",1),Predicate("y","eq",2)])
        self.assertEqual(len(r.to_dict()["conditions"]),2)

if __name__=="__main__": unittest.main()
