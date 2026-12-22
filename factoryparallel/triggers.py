# Automations: event, schedule and manual triggers, plus signed webhooks.
import hashlib
import hmac
import json
import time


class TriggerError(ValueError):
    pass


class Automation:
    """A rule: when this trigger fires, start that factory job.

    Guard rails: an automation is disabled until enabled, a cooldown
    stops trigger storms, and a daily cap stops a loop from spending
    the whole budget before a human notices.
    """

    def __init__(self, name, kind, job, cooldown_seconds=300, daily_cap=20):
        if kind not in ("event", "schedule", "manual"):
            raise TriggerError("kind must be event, schedule or manual")
        if daily_cap < 1:
            raise TriggerError("daily_cap must be at least 1")
        self.name, self.kind, self.job = name, kind, job
        self.cooldown_seconds = cooldown_seconds
        self.daily_cap = daily_cap
        self.enabled = False
        self._last_fired = None
        self._fired_today = 0

    def enable(self):
        self.enabled = True

    def disable(self):
        self.enabled = False

    def fire(self, now=None):
        now = time.time() if now is None else now
        if not self.enabled:
            raise TriggerError(f"automation {self.name} is disabled")
        if (self._last_fired is not None
                and now - self._last_fired < self.cooldown_seconds):
            raise TriggerError(f"automation {self.name} is in cooldown")
        if self._fired_today >= self.daily_cap:
            raise TriggerError(f"automation {self.name} hit its daily cap")
        self._last_fired = now
        self._fired_today += 1
        return {"automation": self.name, "job": self.job, "fired_at": now,
                "count_today": self._fired_today}


class WebhookReceiver:
    """Verify, de-duplicate and only then accept a webhook delivery.

    Order matters: signature first (is it really from the sender?),
    then idempotency (have we already processed this delivery id?),
    then the payload is handed to the factory. A replayed or forged
    delivery never starts a second run.
    """

    def __init__(self, secret):
        if not secret:
            raise TriggerError("webhook secret is required")
        self._secret = secret.encode()
        self._seen = set()
        self.accepted = []

    def sign(self, body: bytes) -> str:
        return hmac.new(self._secret, body, hashlib.sha256).hexdigest()

    def receive(self, body: bytes, signature: str, delivery_id: str):
        expected = self.sign(body)
        if not hmac.compare_digest(expected, signature or ""):
            raise TriggerError("webhook signature mismatch; delivery rejected")
        if not delivery_id:
            raise TriggerError("delivery_id is required for de-duplication")
        if delivery_id in self._seen:
            return {"status": "duplicate", "delivery_id": delivery_id}
        try:
            payload = json.loads(body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise TriggerError("webhook body is not valid JSON") from exc
        self._seen.add(delivery_id)
        event = {"status": "accepted", "delivery_id": delivery_id,
                 "event": payload.get("event", "unknown"),
                 "ticket": payload.get("ticket", "")}
        self.accepted.append(event)
        return event
