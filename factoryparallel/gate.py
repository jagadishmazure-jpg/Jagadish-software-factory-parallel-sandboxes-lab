# Merge gate: parallel speed never skips the quality check.
from dataclasses import dataclass


@dataclass(frozen=True)
class GateDecision:
    allowed: bool
    reasons: tuple = ()


def evaluate_gate(results, required_checks=("tests", "lint", "security"),
                  approved_by="", bypass_requested=False):
    """All runs passed, all required checks green, a human approved.

    A bypass request is itself a rejection reason: the gate has no
    side door, and asking for one is recorded, not honoured.
    """
    reasons = []
    if bypass_requested:
        reasons.append("bypass requested; gate has no bypass path")
    if not results:
        reasons.append("no runs to merge")
    for result in results.values():
        if result.status != "passed":
            reasons.append(f"{result.task_id} is {result.status}")
            continue
        for check in required_checks:
            if not result.checks.get(check):
                reasons.append(f"{result.task_id} missing green {check}")
    if not approved_by:
        reasons.append("human approval missing")
    return GateDecision(allowed=not reasons, reasons=tuple(reasons))
