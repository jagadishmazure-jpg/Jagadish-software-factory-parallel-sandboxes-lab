import json

import pytest
from factoryparallel.gate import evaluate_gate
from factoryparallel.scenario import good_worker, northharvest_ticket
from factoryparallel.scheduler import Scheduler
from factoryparallel.triggers import Automation, TriggerError, WebhookReceiver


def test_disabled_automation_cannot_fire():
    auto = Automation("nightly", "schedule", "triage")
    with pytest.raises(TriggerError):
        auto.fire(now=1000.0)


def test_enabled_automation_fires_and_counts():
    auto = Automation("nightly", "schedule", "triage")
    auto.enable()
    event = auto.fire(now=1000.0)
    assert event["job"] == "triage" and event["count_today"] == 1


def test_cooldown_stops_trigger_storm():
    auto = Automation("on-ticket", "event", "split", cooldown_seconds=300)
    auto.enable()
    auto.fire(now=1000.0)
    with pytest.raises(TriggerError):
        auto.fire(now=1100.0)
    assert auto.fire(now=1400.0)["count_today"] == 2


def test_daily_cap_stops_a_loop():
    auto = Automation("on-ticket", "event", "split",
                      cooldown_seconds=0, daily_cap=2)
    auto.enable()
    auto.fire(now=1.0)
    auto.fire(now=2.0)
    with pytest.raises(TriggerError):
        auto.fire(now=3.0)


def test_bad_automation_kind_rejected():
    with pytest.raises(TriggerError):
        Automation("x", "telepathy", "job")


def _body():
    return json.dumps({"event": "ticket.created", "ticket": "NH-482"}).encode()


def test_signed_webhook_accepted_once():
    hook = WebhookReceiver("test-secret")
    body = _body()
    first = hook.receive(body, hook.sign(body), "delivery-1")
    again = hook.receive(body, hook.sign(body), "delivery-1")
    assert first["status"] == "accepted" and first["ticket"] == "NH-482"
    assert again["status"] == "duplicate"
    assert len(hook.accepted) == 1


def test_forged_webhook_rejected():
    hook = WebhookReceiver("test-secret")
    with pytest.raises(TriggerError):
        hook.receive(_body(), "deadbeef", "delivery-2")


def test_webhook_needs_delivery_id_and_json():
    hook = WebhookReceiver("test-secret")
    body = _body()
    with pytest.raises(TriggerError):
        hook.receive(body, hook.sign(body), "")
    bad = b"not json"
    with pytest.raises(TriggerError):
        hook.receive(bad, hook.sign(bad), "delivery-3")


def _green_results():
    return Scheduler().run(northharvest_ticket().tasks, good_worker)


def test_gate_allows_green_approved_work():
    decision = evaluate_gate(_green_results(), approved_by="Priya Nair")
    assert decision.allowed and decision.reasons == ()


def test_gate_rejects_missing_approval():
    decision = evaluate_gate(_green_results())
    assert not decision.allowed
    assert "human approval missing" in decision.reasons


def test_gate_rejects_bypass_request():
    decision = evaluate_gate(_green_results(), approved_by="Priya Nair",
                             bypass_requested=True)
    assert not decision.allowed
    assert any("bypass" in r for r in decision.reasons)


def test_gate_rejects_failed_or_unchecked_runs():
    results = _green_results()
    results["T3"].checks["security"] = False
    decision = evaluate_gate(results, approved_by="Priya Nair")
    assert not decision.allowed
    assert any("security" in r for r in decision.reasons)
    assert not evaluate_gate({}, approved_by="Priya Nair").allowed
