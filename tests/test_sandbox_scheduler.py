import pytest
from factoryparallel.models import SubTask
from factoryparallel.sandbox import Sandbox, SandboxError
from factoryparallel.scenario import good_worker, northharvest_ticket
from factoryparallel.scheduler import Scheduler, SchedulerError


def test_own_files_round_trip():
    sb = Sandbox("sb-1", "T1")
    sb.write("T1", "api/lots.py", "code")
    assert sb.read("T1", "api/lots.py") == "code"
    assert sb.files() == ("api/lots.py",)


def test_other_task_cannot_touch_sandbox():
    sb = Sandbox("sb-1", "T1")
    with pytest.raises(SandboxError):
        sb.write("T2", "api/lots.py", "code")
    with pytest.raises(SandboxError):
        sb.read("T2", "api/lots.py")


@pytest.mark.parametrize("path", ["../secret.txt", "/etc/passwd", "a/../../b"])
def test_path_escape_rejected(path):
    sb = Sandbox("sb-1", "T1")
    with pytest.raises(SandboxError):
        sb.write("T1", path, "x")


@pytest.mark.parametrize("name", ["API_KEY", "db_password", "AUTH_TOKEN"])
def test_secret_env_rejected(name):
    with pytest.raises(SandboxError):
        Sandbox("sb-1", "T1", env={name: "value"})


def test_network_off_by_default():
    sb = Sandbox("sb-1", "T1")
    with pytest.raises(SandboxError):
        sb.fetch("T1", "https://example.invalid")


def test_quotas_enforced():
    sb = Sandbox("sb-1", "T1", max_files=1, max_bytes=10)
    sb.write("T1", "a.py", "12345")
    with pytest.raises(SandboxError):
        sb.write("T1", "b.py", "x")
    with pytest.raises(SandboxError):
        sb.write("T1", "a.py", "12345678901")


def test_destroyed_sandbox_rejects_work():
    sb = Sandbox("sb-1", "T1")
    sb.destroy()
    with pytest.raises(SandboxError):
        sb.write("T1", "a.py", "x")


def test_scheduler_runs_all_waves():
    sched = Scheduler(max_parallel=4)
    results = sched.run(northharvest_ticket().tasks, good_worker)
    assert all(r.status == "passed" for r in results.values())
    assert results["T1"].sandbox_id == "sb-T1"
    assert len(sched.audit) == 6


def test_failure_blocks_only_dependents():
    def flaky(task, sandbox):
        if task.task_id == "T1":
            return {"tests": False, "lint": True, "security": True}
        return good_worker(task, sandbox)

    results = Scheduler(retries=0).run(northharvest_ticket().tasks, flaky)
    assert results["T1"].status == "failed"
    assert results["T5"].status == "blocked"
    assert results["T6"].status == "blocked"
    assert results["T2"].status == "passed"   # independent work continues


def test_retry_recovers_a_transient_failure():
    calls = {"n": 0}

    def flaky(task, sandbox):
        if task.task_id == "T2":
            calls["n"] += 1
            if calls["n"] == 1:
                return {"tests": False}
        return good_worker(task, sandbox)

    results = Scheduler(retries=1).run(northharvest_ticket().tasks, flaky)
    assert results["T2"].status == "passed"
    assert results["T2"].attempts == 2


def test_worker_crash_is_a_failed_run_not_a_crash():
    def boom(task, sandbox):
        raise RuntimeError("worker died")

    results = Scheduler(retries=0).run(
        (SubTask("T1", "a", "api"),), boom)
    assert results["T1"].status == "failed"
    assert "worker died" in results["T1"].detail


def test_same_wave_conflict_refused_before_start():
    a = SubTask("T1", "a", "api", files=("api/x.py",))
    b = SubTask("T2", "b", "api", files=("api/x.py",))
    with pytest.raises(SchedulerError):
        Scheduler().run((a, b), good_worker)


def test_cleanup_destroys_sandboxes():
    sched = Scheduler()
    sched.run(northharvest_ticket().tasks, good_worker)
    sched.cleanup()
    assert sched.sandboxes == {}


def test_bad_scheduler_settings_rejected():
    with pytest.raises(SchedulerError):
        Scheduler(max_parallel=0)
    with pytest.raises(SchedulerError):
        Scheduler(retries=-1)
