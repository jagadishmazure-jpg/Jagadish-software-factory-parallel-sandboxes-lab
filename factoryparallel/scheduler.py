# Parallel scheduler: waves of runs, one sandbox each, failures contained.
from .models import RunResult
from .sandbox import Sandbox
from .splitter import dependency_waves, file_conflicts


class SchedulerError(ValueError):
    pass


class Scheduler:
    def __init__(self, max_parallel=4, retries=1):
        if max_parallel < 1:
            raise SchedulerError("max_parallel must be at least 1")
        if retries < 0:
            raise SchedulerError("retries must not be negative")
        self.max_parallel = max_parallel
        self.retries = retries
        self.sandboxes = {}
        self.audit = []

    def run(self, tasks, worker):
        """worker(task, sandbox) -> dict of check name -> bool.

        A failed task blocks only its dependents. Independent tasks in
        later waves still run. Same-wave file conflicts are refused
        before anything starts, so two runs never edit one file blind.
        """
        conflicts = file_conflicts(tasks)
        if conflicts:
            raise SchedulerError(f"same-wave file conflict: {sorted(conflicts)}")
        results = {}
        for wave_no, wave in enumerate(dependency_waves(tasks)):
            for start in range(0, len(wave), self.max_parallel):
                batch = wave[start:start + self.max_parallel]
                for task in batch:
                    results[task.task_id] = self._run_one(task, worker, results)
                    self.audit.append(
                        f"wave={wave_no} task={task.task_id} "
                        f"status={results[task.task_id].status}")
        return results

    def _run_one(self, task, worker, results):
        blocked_by = [d for d in task.depends_on
                      if results[d].status != "passed"]
        if blocked_by:
            return RunResult(task.task_id, "blocked",
                             detail="waiting on " + ",".join(blocked_by))
        sandbox = Sandbox(f"sb-{task.task_id}", task.task_id,
                          env={"TASK_ID": task.task_id})
        self.sandboxes[task.task_id] = sandbox
        attempts = 0
        while True:
            attempts += 1
            try:
                checks = dict(worker(task, sandbox))
            except Exception as exc:            # worker crash = failed run
                checks = {"worker_completed": False}
                detail = f"{type(exc).__name__}: {exc}"
            else:
                detail = ""
            if checks and all(checks.values()):
                return RunResult(task.task_id, "passed", sandbox.sandbox_id,
                                 sandbox.files(), detail, attempts, checks)
            if attempts > self.retries:
                return RunResult(task.task_id, "failed", sandbox.sandbox_id,
                                 sandbox.files(), detail or "checks failed",
                                 attempts, checks)

    def cleanup(self):
        for sandbox in self.sandboxes.values():
            sandbox.destroy()
        self.sandboxes.clear()
