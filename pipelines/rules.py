"""Valutatore delle regole di diagnosi: legge condizioni scritte come testo, senza eval().

    skip_rate_3s > median_skip_rate_3s * 1.25
    shares_per_reach < median_shares_per_reach * 0.7 AND likes_per_reach >= median

median_X è la mediana dell'account per X. «median» da sola è la mediana della metrica a
sinistra del confronto. target_X e limit_X vengono da growth/thresholds.json.
Il risultato è True, False oppure None quando mancano i dati.
"""
from __future__ import annotations

import ast
import operator
import re

from pipelines import common as c

METRICS = (
    "views", "reach", "audience", "skip_rate_3s", "retention", "completion_rate", "non_follower_reach_share",
    "likes_per_reach", "comments_per_reach", "shares_per_reach", "saves_per_reach", "payoff_loss_per_s", "duration_s",
)  # fmt: skip
_COMPARE = {ast.Gt: operator.gt, ast.Lt: operator.lt, ast.GtE: operator.ge, ast.LtE: operator.le, ast.Eq: operator.eq, ast.NotEq: operator.ne}
_MATH = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


class RuleError(ValueError):
    pass


def _parse(condition: str) -> ast.expr:
    text = re.sub(r"\b(AND|OR|NOT)\b", lambda m: m.group(1).lower(), condition)
    try:
        return ast.parse(text, mode="eval").body
    except SyntaxError as exc:
        raise RuleError(f"condizione non valida: {condition!r}") from exc


def _names(node) -> set:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def metrics_in(condition: str) -> set:
    """Metriche citate da una condizione. Solleva RuleError se un nome non esiste."""
    out = set()
    for name in _names(_parse(condition)) - {"median"}:
        base = re.sub(r"^(median|target|limit)_", "", name)
        if base not in METRICS:
            raise RuleError(f"metrica sconosciuta {name!r} in {condition!r}. Ammesse: {', '.join(METRICS)}")
        out.add(base)
    return out


def subject(condition: str) -> str:
    """La metrica giudicata da una regola: la prima a sinistra di un confronto."""
    compare = next(n for n in ast.walk(_parse(condition)) if isinstance(n, ast.Compare))
    return next(n.id for n in ast.walk(compare.left) if isinstance(n, ast.Name))


def evaluate(condition: str, values: dict, medians: dict, limits: dict | None = None) -> bool | None:
    metrics_in(condition)

    def lookup(name, subject):
        if name == "median":
            if not subject:
                raise RuleError(f"«median» da sola va a destra di una metrica: {condition!r}")
            return medians.get(subject)
        for prefix, source in (("median_", medians), ("target_", None), ("limit_", None)):
            if name.startswith(prefix):
                base = name[len(prefix) :]
                return source.get(base) if source is not None else ((limits or {}).get(base) or {}).get(prefix[:-1])
        return values.get(name)

    def number(node, subject=None):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.Name):
            return lookup(node.id, subject)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            inner = number(node.operand, subject)
            return None if inner is None else -inner
        if isinstance(node, ast.BinOp) and type(node.op) in _MATH:
            a, b = number(node.left, subject), number(node.right, subject)
            if a is None or b is None or (isinstance(node.op, ast.Div) and b == 0):
                return None
            return _MATH[type(node.op)](a, b)
        raise RuleError(f"espressione non ammessa in {condition!r}")

    def truth(node):
        if isinstance(node, ast.BoolOp):
            parts = [truth(v) for v in node.values]
            stop = isinstance(node.op, ast.Or)
            if stop in parts:
                return stop
            return None if None in parts else not stop
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            inner = truth(node.operand)
            return None if inner is None else not inner
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _COMPARE:
            subject = node.left.id if isinstance(node.left, ast.Name) and node.left.id in METRICS else None
            a, b = number(node.left), number(node.comparators[0], subject)
            return None if a is None or b is None else _COMPARE[type(node.ops[0])](a, b)
        raise RuleError(f"espressione non ammessa in {condition!r}")

    return truth(_parse(condition))


def load(base_only: bool = False) -> dict:
    """Regole dell'utente più le nostre, già controllate."""
    base, extra = c.read_json(c.P.rules), c.read_json(c.P.rules_extra)
    rules = [dict(r, stage=extra["stage_of"][r["id"]], source="base") for r in base["diagnostic_rules"]]
    if not base_only:
        rules += [dict(r, source="aggiunta") for r in extra["diagnostic_rules"]]
    for rule in rules:
        metrics_in(rule["condition"])
        if rule["action"] not in extra["playbook"]:
            raise RuleError(f"{rule['id']}: azione {rule['action']!r} non descritta nel playbook")
    return {
        "rules": rules,
        "flags": base["eligibility_flags"],
        "stages": extra["stages"],
        "labels": extra["stage_label"],
        "playbook": extra["playbook"],
        "deprecate_after": base["kill_switch"]["consecutive_failures_to_deprecate"],
        "target_metric": base["kill_switch"]["target_metric"],
    }
