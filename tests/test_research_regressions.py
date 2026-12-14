import argparse
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/talent-alpha/scripts"))
import research
import state


def config(role="R1", excluded=None):
    return {
        "companyName": "Fictional Hiring Company",
        "companyProfile": "A fictional engineering employer.",
        "companyFacts": {"size": "", "stage": ""},
        "targetSectors": "robotics",
        "openRole": {
            "id": role,
            "title": "Test Engineer",
            "functions": ["Reliability Engineer"],
            "location": "London",
        },
        "sourcingCriteria": {
            "seniority": "senior",
            "skills": ["Python"],
            "workArrangement": "hybrid",
            "eligibleLocations": ["London"],
            "eventTypes": ["layoff", "shutdown"],
            "priorityTriggers": ["restructuring"],
            "excludeCompanies": excluded or [],
        },
        "maxShown": 4,
        "includeFundingDistress": False,
    }


def prefs(*entries):
    return {
        "schema_version": 1,
        "organization": "Fictional Hiring Company",
        "employers": list(entries),
    }


def employer(name="Fictional Labs", roles=None, active=True):
    return {
        "name": name,
        "priority": "high",
        "role_ids": roles or ["R1"],
        "active": active,
    }


def plan(roles=None, settings=None):
    return research.make_plan(
        roles or [config()], settings or prefs(employer()), "2026-12-08", "2026-12-14"
    )


def sig(**kw):
    result = {
        "id": "claim-1",
        "company": "Fictional Labs",
        "kind": "employee_report",
        "summary": "The reliability and testing teams report restructuring.",
        "event_date": "2026-12-10",
        "published_date": "2026-12-10",
        "observed_date": "2026-12-14",
        "target_ids": ["R1"],
        "fit_reason": "Affected test team matches the role; location is unconfirmed.",
        "functions": ["Reliability", "Testing"],
        "locations": [],
        "evidence": "employee",
        "sources": [
            {
                "url": "https://example.test/update",
                "origin": "https://example.test/update",
                "platform": "other",
            }
        ],
    }
    result.update(kw)
    return result


def origin(s, u):
    s["sources"] = [{"url": u, "origin": u, "platform": "other"}]
    return s


def saved(s=None):
    return research.update_leads(
        None, [s or sig()], "2026-12-14", "Fictional Hiring Company"
    )["state"]


def test_priority_discovery_exclusions_and_selected_roles():
    p = research.make_plan(
        [config("R1", ["Fictional Labs"]), config("R2")],
        prefs(employer(roles=["R1", "R2"])),
        "2026-12-08",
        "2026-12-14",
    )
    q = [x for x in p["queries"] if x["employer"]]
    assert {x["source"] for x in q} == {"linkedin", "x", "reddit"}
    assert all(x["role_ids"] == ["R2"] for x in q)
    assert len([x for x in p["queries"] if x["scope"] == "discovery"]) == 8


def test_inactive_employer_does_not_reappear_from_state():
    p = research.make_plan(
        [config()],
        prefs(employer(active=False)),
        "2026-12-09",
        "2026-12-15",
        lead_state=saved(),
    )
    assert not any(x["employer"] for x in p["queries"])


def test_coverage_does_not_conflate_missing_with_negative():
    p = plan()
    rows = [
        {
            "query_id": p["queries"][0]["id"],
            "status": "results",
            "note": "One indexed page readable; other pages inaccessible.",
            "links": ["https://example.test/a"],
        },
        {
            "query_id": p["queries"][1]["id"],
            "status": "no_result",
            "note": "No relevant indexed match.",
            "links": [],
        },
        {
            "query_id": p["queries"][2]["id"],
            "status": "inaccessible",
            "note": "Login wall.",
            "links": [],
        },
    ]
    c = research.coverage(p, rows)
    assert not c["complete"]
    assert [x["status"] for x in c["checks"][:4]] == [
        "results",
        "no_result",
        "inaccessible",
        "deferred",
    ]
    for row in [
        dict(rows[0], query_id="unknown"),
        dict(rows[0], links=[]),
        dict(rows[1], links=["https://example.test/a"]),
    ]:
        with pytest.raises(ValueError):
            research.coverage(p, [row])
    with pytest.raises(ValueError):
        research.coverage(p, [rows[0], rows[0]])


def test_empty_ranked_and_early_run_still_has_coverage_and_pass_gate(tmp_path):
    r = research.review(plan(), [], [], None, "2026-12-14")
    assert r["coverage"]["complete"] is False and len(r["coverage"]["checks"]) == 7
    assert all(not v for v in r["groups"].values()) and not r["report_ids"]
    path = tmp_path / research.EARLY_STATE
    with pytest.raises(ValueError):
        research.record_review(r, {"status": "PASS", "review_digest": "wrong"}, path)
    assert not path.exists()
    research.record_review(
        r, {"status": "PASS", "review_digest": r["review_digest"]}, path
    )
    assert json.loads(path.read_text())["leads"] == {}


def test_same_origin_material_update_is_reported():
    first = saved(sig(evidence="official", kind="workforce_event"))
    updated = sig(
        event_date="2026-12-15",
        published_date="2026-12-15",
        observed_date="2026-12-15",
        evidence="official",
        kind="workforce_event",
        locations=["London"],
        summary="Official source updated with a newly announced London site closure.",
    )
    r = research.update_leads(
        first, [updated], "2026-12-15", "Fictional Hiring Company"
    )
    assert r["report_ids"] == ["claim-1"], r
    assert r["state"]["leads"]["claim-1"]["signal"]["locations"] == ["London"]


def test_previously_seen_source_can_be_verified_later():
    first = saved()
    second = sig(observed_date="2026-12-15")
    second["sources"].append(
        {
            "url": "https://example.test/confirmation",
            "origin": "https://example.test/confirmation",
            "platform": "official",
        }
    )
    seen = research.update_leads(
        first, [second], "2026-12-15", "Fictional Hiring Company"
    )
    assert seen["report_ids"] == []
    verified = copy.deepcopy(second)
    verified.update(evidence="independent_reports", observed_date="2026-12-16")
    r = research.update_leads(
        seen["state"], [verified], "2026-12-16", "Fictional Hiring Company"
    )
    assert r["report_ids"] == ["claim-1"], r


def test_material_update_in_one_role_preserves_other_roles():
    first = saved(sig(target_ids=["R1", "R2"]))
    updated = origin(
        sig(evidence="official", observed_date="2026-12-15", target_ids=["R1"]),
        "https://example.test/new-confirmation",
    )
    r = research.review(
        research.make_plan(
            [config("R1"), config("R2")], prefs(), "2026-12-09", "2026-12-15", ["R1"]
        ),
        [],
        [updated],
        first,
        "2026-12-15",
    )
    assert set(r["proposed_state"]["leads"]["claim-1"]["signal"]["target_ids"]) == {
        "R1",
        "R2",
    }, r["proposed_state"]
    future = research.make_plan(
        [config("R1"), config("R2")],
        prefs(),
        "2026-12-10",
        "2026-12-16",
        ["R2"],
        lead_state=r["proposed_state"],
    )
    assert any(q["employer"] == "Fictional Labs" for q in future["queries"])


def test_origin_tracking_alias_is_same_claim():
    first = saved(
        origin(sig(), "https://www.linkedin.com/posts/fictional-activity-123")
    )
    repeat = origin(
        sig(id="different-id", observed_date="2026-12-15"),
        "https://www.linkedin.com/posts/fictional-activity-123?utm_source=share&utm_medium=member_desktop",
    )
    r = research.update_leads(first, [repeat], "2026-12-15", "Fictional Hiring Company")
    assert r["report_ids"] == [], r
    assert len(r["state"]["leads"]) == 1


def test_x_twitter_domain_alias_is_same_claim():
    first = saved(origin(sig(), "https://twitter.com/fictional/status/123"))
    repeat = origin(
        sig(id="different-id", observed_date="2026-12-15"),
        "https://x.com/fictional/status/123",
    )
    r = research.update_leads(first, [repeat], "2026-12-15", "Fictional Hiring Company")
    assert r["report_ids"] == [], r


def test_reordering_facts_is_not_material():
    first = saved()
    reordered = origin(
        sig(observed_date="2026-12-15", functions=["Testing", "Reliability"]),
        "https://example.test/another-report",
    )
    r = research.update_leads(
        first, [reordered], "2026-12-15", "Fictional Hiring Company"
    )
    assert r["report_ids"] == [], r


def test_archived_original_cannot_return_under_new_id():
    first = saved()
    repeat = sig(id="new-id", observed_date="2027-01-15")
    r = research.update_leads(first, [repeat], "2027-01-15", "Fictional Hiring Company")
    assert (
        r["report_ids"] == [] and r["state"]["leads"]["claim-1"]["status"] == "archived"
    )


def test_historical_review_ignores_daily_dedupe_and_never_records(tmp_path):
    daily = saved()
    before = copy.deepcopy(daily)
    r = research.review(plan(), [], [sig()], daily, "2026-12-14", historical=True)
    assert r["report_ids"] == ["claim-1"] and daily == before
    with pytest.raises(ValueError, match="historical"):
        research.record_review(
            r,
            {"status": "PASS", "review_digest": r["review_digest"]},
            tmp_path / research.EARLY_STATE,
        )


def test_organization_isolation():
    with pytest.raises(ValueError, match="organization"):
        research.review(
            plan(), [], [], dict(saved(), organization="Other Company"), "2026-12-14"
        )


def test_historical_selector_preserves_ranked_state_alias(tmp_path):
    raw = tmp_path / "events.json"
    raw.write_text("[]")
    daily = tmp_path / "arbitrary-name.json"
    daily.write_text(json.dumps({"schema_version": 1, "seen_events": {}}))
    before = daily.read_bytes()
    with pytest.raises(ValueError):
        state.cmd_select(
            argparse.Namespace(
                events=str(raw),
                start="2026-12-08",
                end="2026-12-14",
                out=str(daily),
                audit=str(tmp_path / "audit.json"),
            )
        )
    assert daily.read_bytes() == before


def test_historical_selector_preserves_early_state(tmp_path):
    raw = tmp_path / "events.json"
    raw.write_text("[]")
    early = tmp_path / research.EARLY_STATE
    early.write_text(json.dumps(saved()))
    before = early.read_bytes()
    try:
        state.cmd_select(
            argparse.Namespace(
                events=str(raw),
                start="2026-12-08",
                end="2026-12-14",
                out=str(early),
                audit=str(tmp_path / "audit.json"),
            )
        )
    except ValueError:
        pass
    assert early.read_bytes() == before, (
        "historical selector overwrote early history with " + early.read_text()
    )


def test_selector_utc_boundaries_and_bad_input_audit(tmp_path):
    rows = [
        {"event_id": "start", "published_at": "2026-12-07T23:30:00-01:00"},
        {"event_id": "end", "published_at": "2026-12-15T00:30:00+01:00"},
        {"event_id": "outside", "published_at": "2026-12-08T00:30:00+01:00"},
        {"event_id": "bad", "published_at": "tomorrow"},
    ]
    raw = tmp_path / "raw.json"
    raw.write_text(json.dumps(rows))
    out = tmp_path / "selected.json"
    audit = tmp_path / "audit.json"
    state.cmd_select(
        argparse.Namespace(
            events=str(raw),
            start="2026-12-08",
            end="2026-12-14",
            out=str(out),
            audit=str(audit),
        )
    )
    assert [x["event_id"] for x in json.loads(out.read_text())] == ["start", "end"]
    assert [x["reason"] for x in json.loads(audit.read_text())["excluded"]] == [
        "outside_period",
        "invalid_date",
    ]


def test_review_output_cannot_replace_inputs_or_saved_files(tmp_path):
    source = tmp_path / "input.json"
    source.write_text("{}")
    with pytest.raises(ValueError):
        research.write_new(source, {"changed": True}, [source])
    assert source.read_text() == "{}"
    for name in [
        research.EARLY_STATE,
        research.SETTINGS,
        "talent-alpha-state-R1.json",
        "onepromptman-profile.md",
    ]:
        with pytest.raises(ValueError):
            research.write_new(tmp_path / name, {})
        assert not (tmp_path / name).exists()


def test_future_signal_and_unsupported_people_fields_rejected():
    for item in [
        sig(observed_date="2026-12-15"),
        sig(event_date="2026-12-15"),
        sig(candidate_email="fictional@example.test"),
    ]:
        with pytest.raises(ValueError):
            research.validate_signals([item], ["R1"], "2026-12-14")
