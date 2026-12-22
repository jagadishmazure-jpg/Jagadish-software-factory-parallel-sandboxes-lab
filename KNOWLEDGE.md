# Knowledge notes — parallel sandboxes

By Aventure Cloud. Fictional scenario, offline code, original notes.

## The one idea
One ticket becomes many small tasks. Tasks with no dependency between
them run at the same time, each in its own sandbox. Tasks that depend
on earlier work wait in the next wave. Speed comes from the split,
safety comes from isolation plus a merge gate that cannot be bypassed.

## Words in simple English
- **Automation** — a rule: when X happens, start job Y.
- **Trigger** — the thing that fires the rule: an event, a schedule,
  or a human pressing a button.
- **Webhook** — another system sends your system a signed message
  saying "this happened", instead of your system asking again and again.
- **Sandbox** — an isolated box where one run works alone: own files,
  own limits, no shared secrets, network off by default.
- **Wave** — a group of tasks that can run together because none of
  them waits for another task in the same group.
- **Idempotency** — receiving the same delivery twice causes the work
  to happen once.

## Rules this lab enforces in code
1. A split with a cycle, duplicate id, unknown dependency or too many
   tasks is rejected before anything runs.
2. Two tasks in one wave may not edit the same file.
3. A run cannot read or write another run's sandbox, escape its path,
   receive secret environment values, or use the network by default.
4. A failed task blocks only its dependents; independent work continues.
5. Webhooks are signature-checked first, de-duplicated second.
6. Automations have an enable switch, a cooldown and a daily cap.
7. The merge gate needs green tests, lint and security checks plus a
   named human approval. A bypass request is a rejection.

## Java comparison
Think of waves like batches submitted to an `ExecutorService`, each
task in its own container instead of a shared thread pool with shared
mutable state. The sandbox rules are like a strict `SecurityManager`
plus a per-task working directory that no other task can open.
