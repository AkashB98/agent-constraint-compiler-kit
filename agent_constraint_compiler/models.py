from dataclasses import dataclass, field

VALID_EFFECTS = ("allow", "deny", "require-approval")
VALID_OPS = ("eq", "ne", "lt", "le", "gt", "ge", "in", "not_in")

@dataclass(frozen=True)
class Predicate:
    attr: str
    op: str
    value: object
    def to_dict(self):
        return {"attr": self.attr, "op": self.op, "value": self.value}
    @staticmethod
    def from_dict(d):
        if d["op"] not in VALID_OPS:
            raise ValueError(f"invalid op {d['op']}")
        return Predicate(attr=str(d["attr"]), op=str(d["op"]), value=d["value"])

@dataclass
class Rule:
    id: str
    actor: str
    action: str
    resource: str
    effect: str
    predicates: list = field(default_factory=list)
    condition_text: str = ""
    def __post_init__(self):
        if self.effect not in VALID_EFFECTS:
            raise ValueError(f"invalid effect {self.effect}")
    def to_dict(self):
        return {"id": self.id, "actor": self.actor, "action": self.action,
                "resource": self.resource, "effect": self.effect,
                "conditions": [p.to_dict() for p in self.predicates],
                "condition_text": self.condition_text}
    @staticmethod
    def from_dict(d):
        preds = [Predicate.from_dict(p) for p in d.get("conditions", [])]
        return Rule(id=str(d["id"]), actor=str(d["actor"]), action=str(d["action"]),
                    resource=str(d["resource"]), effect=str(d["effect"]),
                    predicates=preds, condition_text=str(d.get("condition_text", "")))
