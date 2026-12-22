#!/usr/bin/env python3
"""Run tests + demo. Uses pytest when present; otherwise a tiny built-in
runner for the raises/parametrize subset these tests use. Offline only."""
import contextlib
import importlib.util
import os
import subprocess
import sys
import types

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def run_tests_fallback():
    pytest = types.ModuleType("pytest")

    @contextlib.contextmanager
    def raises(exc):
        try:
            yield
        except exc:
            return
        raise AssertionError(f"expected {exc} to be raised")

    class _Mark:
        def parametrize(self, arg, values):
            def deco(fn):
                fn._cases = [(arg, v) for v in values]
                return fn
            return deco

    pytest.raises, pytest.mark = raises, _Mark()
    sys.modules.setdefault("pytest", pytest)
    sys.path.insert(0, ROOT)
    total = passed = 0
    for name in sorted(os.listdir(os.path.join(ROOT, "tests"))):
        if not name.startswith("test_") or not name.endswith(".py"):
            continue
        spec = importlib.util.spec_from_file_location(
            name[:-3], os.path.join(ROOT, "tests", name))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for attr in sorted(dir(mod)):
            if not attr.startswith("test_"):
                continue
            fn = getattr(mod, attr)
            for arg, value in getattr(fn, "_cases", [(None, None)]):
                total += 1
                fn(**dict(zip([a.strip() for a in arg.split(",")], value if isinstance(value, tuple) else (value,)))) if arg else fn()
                passed += 1
    print(f"{passed}/{total} tests passed (fallback runner)")
    return passed == total


def main():
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT,
                           capture_output=True, text=True)
    if tests.returncode == 0:
        print(tests.stdout.strip().splitlines()[-1])
    elif "No module named pytest" in tests.stderr:
        if not run_tests_fallback():
            return 1
    else:
        print(tests.stdout, tests.stderr)
        return 1
    demo = subprocess.run([sys.executable, "scripts/demo.py"], cwd=ROOT,
                          capture_output=True, text=True)
    print(demo.stdout)
    if demo.returncode != 0 or "safe=True" not in demo.stdout:
        return 1
    print("verify: OK (offline, fictional, tests green)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
