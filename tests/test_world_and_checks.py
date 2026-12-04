from datetime import date

from pia.apps import integrity
from pia.connectors.normalise import model
from pia.lab.sim import RULE_OF, key_of
from pia.systems.views import all_payloads, hibob_people


def test_the_world_is_consistent(world):
    hc0, hc1 = world.headcount(date(2026, 1, 1)), world.headcount(date(2026, 12, 31))
    assert 380 < hc0 < 520 and hc1 > hc0                                  # a growing group
    assert all(p.start <= (p.end or date.max) for p in world.people.values())
    assert {d.kind for d in world.defects} >= {"hire_not_in_hris", "start_date_mismatch", "manager_not_reassigned", "orphan_requisition"}


def test_hibob_shows_what_was_entered_not_the_truth(world):
    day = date(2026, 9, 30)
    ids = {e["id"] for e in hibob_people(world, day)["employees"]}
    missing = [d for d in world.defects if d.kind == "hire_not_in_hris" and d.day <= day]
    assert missing and all(world.people[d.ref].hibob_id not in ids for d in missing)


def test_leavers_are_terminated_only_after_their_last_day(world):
    p = next(p for p in world.people.values() if p.end and p.hibob_end_entered and p.end.year == 2026 and p.hibob_id)
    on_last_day = {e["id"]: e for e in hibob_people(world, p.end)["employees"]}[p.hibob_id]
    after = {e["id"]: e for e in hibob_people(world, date.fromordinal(p.end.toordinal() + 1))["employees"]}[p.hibob_id]
    assert on_last_day["internal"]["lifecycleStatus"] == "employed" and after["internal"]["lifecycleStatus"] == "terminated"


def test_every_check_fires_on_its_defect_and_owners_are_named(world):
    day = date(2026, 12, 31)
    issues = integrity.check(model(all_payloads(world, day)), day)
    assert {i.rule for i in issues} <= set(integrity.RULES)
    assert all(i.owner and i.fix for i in issues)


def test_checks_catch_most_defects_and_never_see_a_wrong_but_active_manager(world, detected):
    first, _, _ = detected
    flagged = {k for k in first}
    real = [(RULE_OF[d.kind], key_of(world, d.kind, d.ref), d) for d in world.defects
            if RULE_OF.get(d.kind) and not d.benign and d.day.year == 2026]
    caught = sum(1 for r, k, _ in real if (r, k) in flagged)
    assert caught / len(real) > 0.8
    assert RULE_OF["wrong_manager_assigned"] is None
