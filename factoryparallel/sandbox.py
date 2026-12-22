# One isolated sandbox per run: own files, own quota, no shared secrets.
import re

_PATH = re.compile(r"^[A-Za-z0-9_./-]+$")
_BLOCKED_ENV = ("SECRET", "TOKEN", "PASSWORD", "KEY", "CREDENTIAL")


class SandboxError(PermissionError):
    pass


class Sandbox:
    """Deterministic stand-in for a cloud sandbox (container or micro-VM).

    Isolation rules enforced here, not just described:
    - a run can only read/write inside its own sandbox
    - path escape (``..`` or absolute paths) is rejected
    - secret-looking environment names never enter the sandbox
    - network is off unless explicitly allowed for this run
    - file-count and byte quotas stop a runaway task
    """

    def __init__(self, sandbox_id, owner_task, max_files=50,
                 max_bytes=200_000, network=False, env=None):
        self.sandbox_id = sandbox_id
        self.owner_task = owner_task
        self.max_files = max_files
        self.max_bytes = max_bytes
        self.network = network
        self._files = {}
        self.env = {}
        for name, value in (env or {}).items():
            if any(word in name.upper() for word in _BLOCKED_ENV):
                raise SandboxError(f"secret env {name} must not enter a sandbox")
            self.env[name] = value
        self.destroyed = False

    def _check(self, task_id, path):
        if self.destroyed:
            raise SandboxError("sandbox already destroyed")
        if task_id != self.owner_task:
            raise SandboxError(
                f"task {task_id} cannot touch sandbox of {self.owner_task}")
        if path.startswith("/") or ".." in path.split("/") or not _PATH.match(path):
            raise SandboxError(f"unsafe path rejected: {path}")

    def write(self, task_id, path, content):
        self._check(task_id, path)
        if path not in self._files and len(self._files) >= self.max_files:
            raise SandboxError("sandbox file quota reached")
        used = sum(len(v) for v in self._files.values())
        if used + len(content) > self.max_bytes:
            raise SandboxError("sandbox byte quota reached")
        self._files[path] = content

    def read(self, task_id, path):
        self._check(task_id, path)
        if path not in self._files:
            raise SandboxError(f"no such file in sandbox: {path}")
        return self._files[path]

    def files(self):
        return tuple(sorted(self._files))

    def fetch(self, task_id, url):
        self._check(task_id, "net")
        if not self.network:
            raise SandboxError("network is off in this sandbox")
        return f"offline-stand-in:{url}"   # never a real request

    def destroy(self):
        self._files.clear()
        self.env.clear()
        self.destroyed = True
