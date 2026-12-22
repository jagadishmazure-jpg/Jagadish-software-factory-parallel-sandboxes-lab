# Fictional offline models. No live system is contacted.
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SubTask:
    """One small unit of work cut from a larger ticket."""
    task_id: str
    title: str
    area: str
    depends_on: tuple = ()
    files: tuple = ()
    risk: str = "low"          # low | medium | high
    minutes: int = 30

    def __post_init__(self):
        if not self.task_id or not self.title:
            raise ValueError("task_id and title are required")
        if self.risk not in ("low", "medium", "high"):
            raise ValueError("risk must be low, medium or high")
        if self.minutes <= 0:
            raise ValueError("minutes must be positive")


@dataclass(frozen=True)
class Ticket:
    ticket_id: str
    title: str
    tasks: tuple = ()


@dataclass
class RunResult:
    task_id: str
    status: str                # passed | failed | blocked | skipped
    sandbox_id: str = ""
    changed_files: tuple = ()
    detail: str = ""
    attempts: int = 1
    checks: dict = field(default_factory=dict)
