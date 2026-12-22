# Fictional scenario: NorthHarvest Foods (invented company, invented data).
from .models import SubTask, Ticket


def northharvest_ticket():
    """One ticket: 'Add lot-trace lookup to the receiving portal'.

    Split so API, UI, data and docs work can run in parallel, while
    integration and release notes wait for the pieces they depend on.
    """
    return Ticket("NH-482", "Add lot-trace lookup to receiving portal", (
        SubTask("T1", "Lot lookup API endpoint", "api",
                files=("api/lots.py",), minutes=40),
        SubTask("T2", "Receiving portal search box", "ui",
                files=("ui/search.jsx",), minutes=35),
        SubTask("T3", "Lot history read model", "data",
                files=("data/lot_history.py",), minutes=45),
        SubTask("T4", "Operator help page", "docs",
                files=("docs/lot-trace.md",), minutes=20),
        SubTask("T5", "End-to-end receiving test", "test",
                depends_on=("T1", "T2", "T3"),
                files=("tests/test_lot_trace.py",), minutes=30),
        SubTask("T6", "Release note and rollout checklist", "release",
                depends_on=("T5", "T4"),
                files=("docs/release-nh482.md",), risk="medium", minutes=15),
    ))


def good_worker(task, sandbox):
    """Deterministic stand-in worker: writes its files, checks pass."""
    for path in task.files:
        sandbox.write(task.task_id, path, f"# {task.title}\n")
    return {"tests": True, "lint": True, "security": True}
