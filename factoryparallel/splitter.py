# Splitting one ticket into small tasks that can run side by side.
from .models import Ticket


class SplitError(ValueError):
    pass


def split_ticket(ticket: Ticket, max_tasks: int = 12) -> tuple:
    """Validate a proposed split. Returns the tasks unchanged if safe."""
    if not ticket.tasks:
        raise SplitError("ticket has no tasks to split")
    if len(ticket.tasks) > max_tasks:
        raise SplitError("split is too large; cut the ticket in two first")
    ids = [t.task_id for t in ticket.tasks]
    if len(set(ids)) != len(ids):
        raise SplitError("duplicate task_id in split")
    known = set(ids)
    for task in ticket.tasks:
        for dep in task.depends_on:
            if dep == task.task_id:
                raise SplitError(f"{task.task_id} depends on itself")
            if dep not in known:
                raise SplitError(f"{task.task_id} depends on unknown {dep}")
    dependency_waves(ticket.tasks)          # raises on a cycle
    return ticket.tasks


def dependency_waves(tasks) -> list:
    """Group tasks into waves. Tasks in one wave may run in parallel.

    Wave 0 has no dependencies. Wave 1 depends only on wave 0, and so on.
    A cycle can never be scheduled, so it is rejected here, early.
    """
    remaining = {t.task_id: t for t in tasks}
    done, waves = set(), []
    while remaining:
        ready = [t for t in remaining.values()
                 if all(d in done for d in t.depends_on)]
        if not ready:
            raise SplitError("dependency cycle: " + ",".join(sorted(remaining)))
        ready.sort(key=lambda t: t.task_id)
        waves.append(tuple(ready))
        for task in ready:
            done.add(task.task_id)
            del remaining[task.task_id]
    return waves


def file_conflicts(tasks) -> dict:
    """Files touched by more than one task in the same wave = merge risk."""
    conflicts = {}
    for wave in dependency_waves(tasks):
        owners = {}
        for task in wave:
            for path in task.files:
                owners.setdefault(path, []).append(task.task_id)
        for path, ids in owners.items():
            if len(ids) > 1:
                conflicts[path] = tuple(ids)
    return conflicts


def serial_minutes(tasks) -> int:
    return sum(t.minutes for t in tasks)


def parallel_minutes(tasks, max_parallel: int = 4) -> int:
    """Wall-clock estimate: each wave costs its slowest batch."""
    if max_parallel < 1:
        raise SplitError("max_parallel must be at least 1")
    total = 0
    for wave in dependency_waves(tasks):
        ordered = sorted((t.minutes for t in wave), reverse=True)
        for i in range(0, len(ordered), max_parallel):
            total += ordered[i]
    return total
