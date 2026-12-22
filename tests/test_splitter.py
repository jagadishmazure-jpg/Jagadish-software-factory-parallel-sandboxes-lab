import pytest
from factoryparallel.models import SubTask, Ticket
from factoryparallel.scenario import northharvest_ticket
from factoryparallel.splitter import (SplitError, dependency_waves,
                                      file_conflicts, parallel_minutes,
                                      serial_minutes, split_ticket)


def test_scenario_split_is_valid():
    assert len(split_ticket(northharvest_ticket())) == 6


def test_waves_group_parallel_work():
    waves = dependency_waves(northharvest_ticket().tasks)
    assert [t.task_id for t in waves[0]] == ["T1", "T2", "T3", "T4"]
    assert [t.task_id for t in waves[1]] == ["T5"]
    assert [t.task_id for t in waves[2]] == ["T6"]


def test_parallel_is_faster_than_serial():
    tasks = northharvest_ticket().tasks
    assert serial_minutes(tasks) == 185
    assert parallel_minutes(tasks, max_parallel=4) == 90
    assert parallel_minutes(tasks, max_parallel=1) == 185


def test_empty_ticket_rejected():
    with pytest.raises(SplitError):
        split_ticket(Ticket("X", "empty", ()))


def test_duplicate_task_rejected():
    t = SubTask("T1", "a", "api")
    with pytest.raises(SplitError):
        split_ticket(Ticket("X", "dup", (t, t)))


def test_unknown_dependency_rejected():
    t = SubTask("T1", "a", "api", depends_on=("T9",))
    with pytest.raises(SplitError):
        split_ticket(Ticket("X", "bad", (t,)))


def test_self_dependency_rejected():
    t = SubTask("T1", "a", "api", depends_on=("T1",))
    with pytest.raises(SplitError):
        split_ticket(Ticket("X", "bad", (t,)))


def test_cycle_rejected():
    a = SubTask("T1", "a", "api", depends_on=("T2",))
    b = SubTask("T2", "b", "api", depends_on=("T1",))
    with pytest.raises(SplitError):
        split_ticket(Ticket("X", "cycle", (a, b)))


def test_oversized_split_rejected():
    tasks = tuple(SubTask(f"T{i}", "a", "api") for i in range(13))
    with pytest.raises(SplitError):
        split_ticket(Ticket("X", "big", tasks))


def test_same_wave_file_conflict_found():
    a = SubTask("T1", "a", "api", files=("api/x.py",))
    b = SubTask("T2", "b", "api", files=("api/x.py",))
    assert file_conflicts((a, b)) == {"api/x.py": ("T1", "T2")}


def test_later_wave_same_file_is_not_a_conflict():
    a = SubTask("T1", "a", "api", files=("api/x.py",))
    b = SubTask("T2", "b", "api", depends_on=("T1",), files=("api/x.py",))
    assert file_conflicts((a, b)) == {}


def test_bad_risk_and_minutes_rejected():
    with pytest.raises(ValueError):
        SubTask("T1", "a", "api", risk="extreme")
    with pytest.raises(ValueError):
        SubTask("T1", "a", "api", minutes=0)
