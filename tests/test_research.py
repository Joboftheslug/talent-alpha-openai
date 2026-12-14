"""Public research preserves source coverage, uncertainty and independent memory."""

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
from test_targets import target

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/talent-alpha/scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("research", SCRIPTS / "research.py")
research = importlib.util.module_from_spec(spec)
spec.loader.exec_module(research)


def settings():
    return {
        "schema_version": 1,
        "organization": "Example Co",
        "employers": [
            {
                "name": "Priority Labs",
                "priority": "high",
                "role_ids": ["ENG-01"],
                "active": True,
            },
            {
                "name": "Excluded Co",
                "priority": "high",
                "role_ids": ["ENG-01"],
                "active": True,
            },
        ],
    }


def plan(configs=None, prefs=None):
    return research.make_plan(
        configs or [target()], prefs or settings(), "2026-12-07", "2026-12-14"
    )


def signal(**changes):
    item = {
        "id": "example-claim",
        "company": "Priority Labs",
        "kind": "employee_report",
        "summary": "An employee reports a team change.",
        "event_date": "2026-12-10",
        "published_date": "2026-12-11",
        "observed_date": "2026-12-14",
        "target_ids": ["ENG-01"],
        "fit_reason": "Reported test engineering team matches saved role.",
        "functions": ["test engineering"],
        "locations": [],
        "evidence": "employee",
        "sources": [
            {
                "url": "https://www.linkedin.com/posts/example-1",
                "origin": "https://www.linkedin.com/posts/example-1",
                "platform": "linkedin",
            }
        ],
    }
    item.update(changes)
    return item


def test_priority_employer_checked_on_all_social_platforms_and_tracker_always_planned():
    result = plan()
    jobs = result["queries"]
    assert {q["source"] for q in jobs if q.get("employer") == "Priority Labs"} == {
        "linkedin",
        "x",
        "reddit",
    }
    assert all(q.get("employer") != "Excluded Co" for q in jobs)
    assert any(q["source"] == "layoffs.fyi" for q in jobs)
    assert any("twitter.com" in q["query"] and "x.com" in q["query"] for q in jobs)
    assert result["targets"][0]["sourcingCriteria"] == target()["sourcingCriteria"]
    assert len({q["id"] for q in jobs}) == len(jobs)


def test_role_discovery_does_not_require_employer_list_or_narrow_to_named_priorities():
    result = plan(
        prefs={"schema_version": 1, "organization": "Example Co", "employers": []}
    )
    jobs = result["queries"]
    assert {q["source"] for q in jobs} == {"linkedin", "x", "reddit", "layoffs.fyi"}
    assert any("Reliability Engineer" in q["query"] for q in jobs)
    assert all(q["role_ids"] == ["ENG-01"] for q in jobs)
    assert all(q["scope"] == "discovery" for q in jobs)


def test_selected_roles_and_employer_scope_do_not_leak_between_targets():
    configs = [target(), target("SALES-01")]
    result = research.make_plan(
        configs, settings(), "2026-12-07", "2026-12-14", ["SALES-01"]
    )
    assert result["role_ids"] == ["SALES-01"]
    assert not any(q.get("employer") for q in result["queries"])
    with pytest.raises(ValueError):
        research.make_plan(configs, settings(), "2026-12-07", "2026-12-14", ["TYPO"])


@pytest.mark.parametrize("mutation", ["organization", "role", "duplicate", "inverted"])
def test_invalid_settings_and_dates_fail_closed(mutation):
    prefs = settings()
    start, end = "2026-12-07", "2026-12-14"
    if mutation == "organization":
        prefs["organization"] = "Someone Else"
    elif mutation == "role":
        prefs["employers"][0]["role_ids"] = ["TYPO"]
    elif mutation == "duplicate":
        prefs["employers"].append(copy.deepcopy(prefs["employers"][0]))
    else:
        start, end = end, start
    with pytest.raises(ValueError):
        research.make_plan([target()], prefs, start, end)


def test_missing_and_blocked_queries_are_not_no_results():
    proposed = plan()
    ids = [q["id"] for q in proposed["queries"]]
    observations = [
        {
            "query_id": ids[0],
            "status": "no_result",
            "note": "No relevant indexed matches.",
            "links": [],
        },
        {
            "query_id": ids[1],
            "status": "inaccessible",
            "note": "Sign-in wall.",
            "links": [],
        },
    ]
    result = research.coverage(proposed, observations)
    assert result["complete"] is False
    by_id = {r["query_id"]: r for r in result["checks"]}
    assert by_id[ids[0]]["status"] == "no_result"
    assert by_id[ids[1]]["status"] == "inaccessible"
    assert by_id[ids[2]]["status"] == "deferred"
    with pytest.raises(ValueError):
        research.coverage(proposed, observations + [observations[0]])


def test_complete_indexed_search_is_still_not_complete_platform_access():
    proposed = plan()
    observations = [
        {
            "query_id": q["id"],
            "status": "no_result",
            "note": "Public index checked; platform not fully searchable.",
            "links": [],
        }
        for q in proposed["queries"]
    ]
    result = research.coverage(proposed, observations)
    assert result["complete"]
    assert result["access_scope"] == "public/indexed only"


@pytest.mark.parametrize(
    "evidence", ["employee", "anonymous", "secondhand", "user_reported"]
)
def test_unverified_reports_never_become_dated_workforce_events(evidence):
    item = signal(evidence=evidence)
    research.validate_signals([item], ["ENG-01"], "2026-12-14")
    assert (
        research.classify_signal(item, "2026-12-07", "2026-12-14")
        == "verification_queue"
    )


def test_reposts_do_not_count_as_independent_corroboration():
    item = signal(evidence="independent_reports")
    item["sources"].append(
        {
            "url": "https://www.reddit.com/r/example/comments/copy",
            "origin": item["sources"][0]["origin"],
            "platform": "reddit",
        }
    )
    with pytest.raises(ValueError, match="independent"):
        research.validate_signals([item], ["ENG-01"], "2026-12-14")


def test_old_undated_and_future_claims_remain_distinct():
    old = signal(event_date="2026-11-20", evidence="official")
    assert research.classify_signal(old, "2026-12-07", "2026-12-14") == "background"
    assert (
        research.classify_signal(signal(event_date=None), "2026-12-07", "2026-12-14")
        == "verification_queue"
    )
    with pytest.raises(ValueError):
        research.validate_signals(
            [signal(event_date="2026-12-15")], ["ENG-01"], "2026-12-14"
        )
    with pytest.raises(ValueError):
        research.validate_signals(
            [signal(target_ids=["TYPO"])], ["ENG-01"], "2026-12-14"
        )
    with pytest.raises(ValueError):
        research.validate_signals(
            [signal(contact_email="not-allowed@example.test")], ["ENG-01"], "2026-12-14"
        )


def test_acquisition_uncertainty_is_a_separate_untiered_development():
    item = signal(kind="acquisition_uncertainty", evidence="official")
    assert (
        research.classify_signal(item, "2026-12-07", "2026-12-14")
        == "early_development"
    )


def test_paraphrase_reposts_and_new_ids_do_not_renew_or_rereport_leads():
    first = research.update_leads(None, [signal()], "2026-12-14", "Example Co")
    assert first["report_ids"] == ["example-claim"]
    repeat = signal(
        id="renamed", summary="Same assertion rephrased.", observed_date="2026-12-20"
    )
    repeat["sources"].append(
        {
            "url": "https://x.com/example/status/123",
            "origin": repeat["sources"][0]["origin"],
            "platform": "x",
        }
    )
    second = research.update_leads(first["state"], [repeat], "2026-12-20", "Example Co")
    assert second["report_ids"] == []
    assert len(second["state"]["leads"]) == 1
    record = second["state"]["leads"]["example-claim"]
    assert record["expires_on"] == "2027-01-13"
    stale = research.update_leads(
        second["state"],
        [dict(repeat, observed_date="2027-01-14")],
        "2027-01-14",
        "Example Co",
    )
    assert stale["report_ids"] == []
    assert stale["state"]["leads"]["example-claim"]["status"] == "archived"


def test_material_new_evidence_can_reopen_archived_lead():
    first = research.update_leads(None, [signal()], "2026-12-14", "Example Co")
    newer = signal(
        event_date="2027-01-20",
        published_date="2027-01-20",
        observed_date="2027-01-20",
        evidence="official",
    )
    newer["sources"] = [
        {
            "url": "https://example.test/news/team-change",
            "origin": "https://example.test/news/team-change",
            "platform": "official",
        }
    ]
    result = research.update_leads(first["state"], [newer], "2027-01-20", "Example Co")
    assert result["report_ids"] == ["example-claim"]
    assert result["state"]["leads"]["example-claim"]["expires_on"] == "2027-02-19"


def test_review_is_read_only_and_record_requires_review_bound_pass(tmp_path):
    proposed = plan()
    inputs = {"plan": proposed, "observations": [], "signals": [signal()]}
    for name, data in inputs.items():
        (tmp_path / (name + ".json")).write_text(json.dumps(data))
    state = tmp_path / "talent-alpha-early-state.json"
    out = tmp_path / "review.json"
    args = [
        sys.executable,
        str(SCRIPTS / "research.py"),
        "review",
        "--plan",
        str(tmp_path / "plan.json"),
        "--observations",
        str(tmp_path / "observations.json"),
        "--signals",
        str(tmp_path / "signals.json"),
        "--state",
        str(state),
        "--as-of",
        "2026-12-14",
        "--out",
        str(out),
    ]
    result = subprocess.run(args, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert out.exists() and not state.exists()
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "research.py"),
            "record",
            "--review",
            str(out),
            "--state",
            str(state),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0 and not state.exists()


def test_daily_record_binds_review_and_preserves_state_on_tampering(tmp_path):
    proposed = plan()
    reviewed = research.review(proposed, [], [signal()], None, "2026-12-14")
    path = tmp_path / "talent-alpha-early-state.json"
    verdict = {"status": "PASS", "review_digest": reviewed["review_digest"]}
    research.record_review(reviewed, verdict, path)
    before = path.read_bytes()
    assert json.loads(before)["leads"]["example-claim"]["status"] == "active"
    tampered = copy.deepcopy(reviewed)
    tampered["groups"]["verification_queue"][0]["summary"] = "Changed after review"
    with pytest.raises(ValueError):
        research.record_review(tampered, verdict, path)
    assert path.read_bytes() == before
    with pytest.raises(ValueError, match="changed after review"):
        research.record_review(reviewed, verdict, path)


def test_historical_review_cannot_record_and_daily_subset_keeps_other_role_history(
    tmp_path,
):
    first = research.update_leads(
        None, [signal(target_ids=["SALES-01"])], "2026-12-14", "Example Co"
    )["state"]
    proposed = research.make_plan(
        [target(), target("SALES-01")],
        settings(),
        "2026-12-07",
        "2026-12-14",
        ["ENG-01"],
    )
    reviewed = research.review(proposed, [], [], first, "2026-12-14")
    assert reviewed["proposed_state"]["leads"] == first["leads"]
    historical = research.review(
        proposed, [], [signal()], first, "2026-12-14", historical=True
    )
    path = tmp_path / "talent-alpha-early-state.json"
    with pytest.raises(ValueError, match="historical"):
        research.record_review(
            historical,
            {"status": "PASS", "review_digest": historical["review_digest"]},
            path,
        )
    assert not path.exists()


def test_active_unresolved_leads_are_rechecked_without_permanent_watchlist_entries():
    ledger = research.update_leads(
        None, [signal(company="Discovered Employer")], "2026-12-14", "Example Co"
    )["state"]
    prefs = {"schema_version": 1, "organization": "Example Co", "employers": []}
    result = research.make_plan(
        [target()], prefs, "2026-12-14", "2026-12-20", lead_state=ledger
    )
    assert {
        q["source"]
        for q in result["queries"]
        if q.get("employer") == "Discovered Employer"
    } == {"linkedin", "x", "reddit"}
    expired = research.make_plan(
        [target()], prefs, "2027-01-13", "2027-01-20", lead_state=ledger
    )
    assert not any(
        q.get("employer") == "Discovered Employer" for q in expired["queries"]
    )
    assert prefs["employers"] == []
