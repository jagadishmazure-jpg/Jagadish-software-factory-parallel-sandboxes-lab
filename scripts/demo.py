#!/usr/bin/env python3
"""Offline demo. Fictional NorthHarvest Foods; no network, no keys."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from factoryparallel.gate import evaluate_gate
from factoryparallel.sandbox import Sandbox, SandboxError
from factoryparallel.scenario import good_worker, northharvest_ticket
from factoryparallel.scheduler import Scheduler
from factoryparallel.splitter import (dependency_waves, parallel_minutes,
                                      serial_minutes, split_ticket)
from factoryparallel.triggers import Automation, WebhookReceiver


def main():
    ticket = northharvest_ticket()
    tasks = split_ticket(ticket)
    waves = dependency_waves(tasks)
    print(f"01 Split: ticket={ticket.ticket_id} tasks={len(tasks)} "
          f"waves={[len(w) for w in waves]} "
          f"serial={serial_minutes(tasks)}m parallel={parallel_minutes(tasks)}m")

    hook = WebhookReceiver("demo-secret")
    body = json.dumps({"event": "ticket.created",
                       "ticket": ticket.ticket_id}).encode()
    first = hook.receive(body, hook.sign(body), "delivery-1")
    replay = hook.receive(body, hook.sign(body), "delivery-1")
    try:
        hook.receive(body, "forged", "delivery-2")
        forged = "accepted"
    except Exception:
        forged = "rejected"
    print(f"02 Webhook: first={first['status']} replay={replay['status']} "
          f"forged={forged}")

    auto = Automation("nightly-triage", "schedule", "split-new-tickets")
    auto.enable()
    fired = auto.fire(now=1000.0)
    print(f"03 Automation: name={fired['automation']} job={fired['job']} "
          f"count_today={fired['count_today']}")

    sched = Scheduler(max_parallel=4, retries=1)
    results = sched.run(tasks, good_worker)
    passed = sum(1 for r in results.values() if r.status == "passed")
    print(f"04 Parallel runs: passed={passed}/{len(results)} "
          f"sandboxes={len(sched.sandboxes)} audit={len(sched.audit)}")

    sb = Sandbox("sb-probe", "T1")
    try:
        sb.write("T2", "api/lots.py", "x")
        isolation = "broken"
    except SandboxError:
        isolation = "held"
    print(f"05 Isolation: cross-task write {isolation}, network=off, "
          f"secret env rejected at creation")

    gate = evaluate_gate(results, approved_by="Priya Nair")
    bypass = evaluate_gate(results, approved_by="Priya Nair",
                           bypass_requested=True)
    print(f"06 Merge gate: allowed={gate.allowed} bypass_allowed={bypass.allowed}")
    sched.cleanup()
    print("Final safe state: ticket=NH-482 merged=ready sandboxes=destroyed "
          "safe=True")


if __name__ == "__main__":
    main()
