# Jagadish-software-factory-parallel-sandboxes-lab

**Recruiter summary.** A software factory that splits one ticket into
small tasks, runs independent tasks in parallel — each in its own
isolated sandbox — and merges only through a gate that cannot be
bypassed. Automations start work from events, schedules or a manual
button, each with an enable switch, cooldown and daily cap. Webhooks
are HMAC-signature-checked and de-duplicated, so a forged or replayed
delivery never starts a second run. One fictional scenario runs end to
end: NorthHarvest Foods (invented) ticket NH-482, "Add lot-trace lookup
to the receiving portal", splits into 6 tasks in 3 waves (185 minutes
serial, 90 minutes parallel), all 6 runs pass in separate sandboxes,
cross-task sandbox access is refused, and the merge gate allows the
green, human-approved result while rejecting a bypass request.
**42 tests, all passing locally; standard library only, no live model,
cloud account or network, no keys.** Every external system is a
labelled deterministic stand-in.

## Demo

```text
01 Split: ticket=NH-482 tasks=6 waves=[4, 1, 1] serial=185m parallel=90m
02 Webhook: first=accepted replay=duplicate forged=rejected
03 Automation: name=nightly-triage job=split-new-tickets count_today=1
04 Parallel runs: passed=6/6 sandboxes=6 audit=6
05 Isolation: cross-task write held, network=off, secret env rejected at creation
06 Merge gate: allowed=True bypass_allowed=False
Final safe state: ticket=NH-482 merged=ready sandboxes=destroyed safe=True
```

Run it: `python3 scripts/demo.py` · Verify: `python3 scripts/verify.py`
· Tests: `python3 -m pytest -q` (42 tests)

## What each module teaches

| Module | Idea |
| --- | --- |
| `factoryparallel/splitter.py` | Validate a split; dependency waves; same-wave file conflicts; serial vs parallel time |
| `factoryparallel/sandbox.py` | One isolated box per run: owner-only files, path-escape and secret-env rejection, quotas, network off |
| `factoryparallel/scheduler.py` | Wave-by-wave parallel runs, retries, failure blocks only dependents, audit trail |
| `factoryparallel/triggers.py` | Event/schedule/manual automations with cooldown + daily cap; signed, de-duplicated webhooks |
| `factoryparallel/gate.py` | Merge gate: green tests/lint/security + named human approval; bypass request = rejection |
| `factoryparallel/scenario.py` | The fictional NorthHarvest ticket and stand-in worker |

## Honest limits

This is an offline learning lab. The sandbox is a deterministic
stand-in for a container or micro-VM, the worker is a stand-in for a
coding agent, and the webhook secret is a demo value. Nothing here
contacts a real system, provisions cloud resources, or proves
production behaviour. Deployment shape is shown, not run, in
`written_not_run/`.

By Aventure Cloud.
