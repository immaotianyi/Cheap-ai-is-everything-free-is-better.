"""Cheap mathematical feasibility check for frozen ordinal-outcome win gates.

This is not a quality metric or a substitute for a completed matched comparison.
Never changes an existing result. Cost-based win gates need separate analysis.
"""
from __future__ import annotations

VALID = frozenset(("PASS", "UNKNOWN", "FAIL"))

def outcome_headroom(baseline, numerator=7, denominator=10, *, cost_wins=False):
    if type(numerator) is not int or type(denominator) is not int or not 0 < numerator <= denominator:
        raise ValueError("invalid exact win threshold")
    if type(cost_wins) is not bool:
        raise ValueError("cost_wins must be boolean")
    if not isinstance(baseline,(list,tuple)) or not baseline:
        raise ValueError("nonempty frozen denominator required")
    if any(x is not None and (not isinstance(x,str) or x not in VALID) for x in baseline):
        raise ValueError("invalid baseline outcome")
    n=len(baseline)
    required=(numerator*n+denominator-1)//denominator
    if any(x is None for x in baseline):
        return {"state":"BLOCKED_INCOMPLETE_BASELINE","n":n,"required_wins":required,"max_wins":None}
    if cost_wins:
        return {"state":"NOT_APPLICABLE_COST_BASED_WIN","n":n,"required_wins":required,"max_wins":None}
    maximum=sum(x!="PASS" for x in baseline)
    return {"state":"BLOCKED_PROMOTION_UNREACHABLE" if maximum<required else "REACHABLE_NOT_PROVEN",
            "n":n,"required_wins":required,"max_wins":maximum}
