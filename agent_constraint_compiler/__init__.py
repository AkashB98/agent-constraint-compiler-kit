"""agent-constraint-compiler-kit: operating rules -> constraint set, with static analysis."""
from .models import Rule, Predicate
from .compiler import analyze, compile_rules, lint, find_contradictions, find_subsumptions, find_coverage_gaps, find_untestable
__all__ = ["Rule", "Predicate", "analyze", "compile_rules", "lint", "find_contradictions", "find_subsumptions", "find_coverage_gaps", "find_untestable"]
__version__ = "0.1.0"
