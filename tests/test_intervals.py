"""Historical runs use inclusive UTC bounds without consuming daily memory."""

import json
import os

import pytest
from test_reliability import (
    EXAMPLE,
    ROOT,
    build,
    cli,
    join,
    write,
)

pytest_plugins = ("test_reliability",)


def select(folder, *extra):
    return cli(
        "state.py",
        "select",
        "--events",
        folder / "raw.json",
        "--start",
        "2026-09-01",
        "--end",
        "2026-09-07",
        "--out",
        folder / "selected.json",
        "--audit",
        folder / "audit.json",
        *extra,
    )


def test_selector_uses_inclusive_utc_dates_and_audits_every_exclusion(tmp_path):
    dates = {
        "start": "2026-09-01",
        "end": "2026-09-07T23:59:59Z",
        "utc-start": "2026-08-31T23:30:00-01:00",
        "utc-end": "2026-09-08T00:30:00+01:00",
        "before": "2026-09-01T00:30:00+01:00",
        "after": "2026-09-07T23:30:00-01:00",
        "future": "2999-01-01",
        "bad-date": "yesterday",
        "no-date": None,
    }
    events = [
        {"event_id": key, "event_type": "layoff", "published_at": stamp}
        for key, stamp in dates.items()
    ]
    events += [events[0], {"published_at": "2026-09-03"}, "malformed"]
    write(tmp_path / "raw.json", events)
    state = tmp_path / "talent-alpha-state.json"
    state.write_text(
        '{"schema_version": 1, "seen_events": {"start": {}}, "last_run_at": null}'
    )
    before = state.read_bytes()
    result = select(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    selected = json.loads((tmp_path / "selected.json").read_text())
    assert [e["event_id"] for e in selected] == ["start", "end", "utc-start", "utc-end"]
    audit = json.loads((tmp_path / "audit.json").read_text())
    assert audit["period"] == {"start": "2026-09-01", "end": "2026-09-07"}
    assert audit["selected_count"] == 4
    assert audit["input_count"] == len(events)
    assert [(e.get("event_id"), e["reason"]) for e in audit["excluded"]] == [
        ("before", "outside_period"),
        ("after", "outside_period"),
        ("future", "outside_period"),
        ("bad-date", "invalid_date"),
        ("no-date", "invalid_date"),
        ("start", "duplicate_id"),
        (None, "invalid_event"),
        (None, "invalid_event"),
    ]
    assert state.read_bytes() == before


@pytest.mark.parametrize(
    "extra",
    [
        ["--start", "2026-09-08"],
        ["--start", "20260901"],
        ["--end", "2026-02-30"],
    ],
)
def test_selector_rejects_invalid_or_inverted_bounds_without_writes(tmp_path, extra):
    write(tmp_path / "raw.json", [])
    result = select(tmp_path, *extra)
    assert result.returncode != 0
    assert "YYYY-MM-DD" in result.stderr or "start" in result.stderr
    assert not (tmp_path / "selected.json").exists()
    assert not (tmp_path / "audit.json").exists()


@pytest.mark.parametrize("target", ["raw.json", "audit.json"])
def test_selector_cannot_overwrite_an_input_or_its_audit(tmp_path, target):
    write(tmp_path / "raw.json", [])
    before = (tmp_path / "raw.json").read_bytes()
    result = select(tmp_path, "--out", tmp_path / target)
    assert result.returncode != 0
    assert "separate" in result.stderr
    assert (tmp_path / "raw.json").read_bytes() == before
    assert not (tmp_path / "audit.json").exists()


def test_selector_rejects_hard_link_output_alias(tmp_path):
    write(tmp_path / "raw.json", [])
    os.link(tmp_path / "raw.json", tmp_path / "selected.json")
    result = select(tmp_path)
    assert result.returncode != 0
    assert "separate" in result.stderr
    assert (tmp_path / "raw.json").read_text() == "[]"
    assert not (tmp_path / "audit.json").exists()


@pytest.mark.parametrize("filename", ["talent-alpha-state.json", "custom-history.json"])
def test_selector_cannot_replace_daily_history(tmp_path, filename):
    write(tmp_path / "raw.json", [])
    state = tmp_path / filename
    write(
        state, {"schema_version": 1, "seen_events": {"seen": {}}, "last_run_at": None}
    )
    before = state.read_bytes()
    result = select(tmp_path, "--out", state)
    assert result.returncode != 0
    assert "state" in result.stderr
    assert state.read_bytes() == before
    assert not (tmp_path / "audit.json").exists()


def prepare_historical(batch, published="2026-09-01"):
    events = json.loads((batch / "raw.json").read_text())
    events[0]["published_at"] = published
    write(batch / "raw.json", events)
    assert join(batch).returncode == 0


def test_checked_historical_build_ignores_seen_history_and_labels_the_requested_period(
    batch,
):
    prepare_historical(batch)
    state = batch / "state.json"
    state.write_text(
        '{"schema_version": 1, "seen_events": {"fund-test": {}}, "last_run_at": null}'
    )
    before = state.read_bytes()
    result = build(batch, "--period-start", "2026-09-01", "--period-end", "2026-09-30")
    assert result.returncode == 0, result.stdout + result.stderr
    assert state.read_bytes() == before
    content = json.loads((batch / "content.json").read_text())
    assert content["period"] == {"start": "2026-09-01", "end": "2026-09-30"}
    assert content["run"]["evaluation_date"] == "2026-09-30"
    assert content["candidates"][0]["age_days"] == 29
    assert content["candidates"][0]["event_age_label"] == "29d before period end"
    html = (batch / "card.html").read_text(encoding="utf-8")
    assert "Historical Talent Signals" in html
    assert "2026-09-01 through 2026-09-30 inclusive (UTC)" in html
    assert "29d before period end" in html
    assert "outside the 7d window" not in html
    assert "WARN: 3d" not in html
    assert "A signal older than its source window" not in html
    assert "daily state unchanged" in result.stdout


def test_historical_build_does_not_read_or_create_daily_state(batch):
    prepare_historical(batch)
    state = batch / "state.json"
    for contents in (None, b"not a state file"):
        if contents is not None:
            state.write_bytes(contents)
        result = build(
            batch, "--period-start", "2026-09-01", "--period-end", "2026-09-30"
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert (
            state.read_bytes() == contents
            if contents is not None
            else not state.exists()
        )


@pytest.mark.parametrize(
    "extra",
    [
        ["--period-start", "2026-09-01"],
        ["--period-end", "2026-09-30"],
        ["--period-start", "2026-09-30", "--period-end", "2026-09-01"],
        [
            "--period-start",
            "2026-09-01",
            "--period-end",
            "2026-09-30",
            "--as-of",
            "2026-09-29",
        ],
    ],
)
def test_historical_build_rejects_partial_inverted_or_conflicting_bounds(batch, extra):
    prepare_historical(batch)
    result = build(batch, *extra)
    assert result.returncode != 0
    assert not (batch / "content.json").exists()
    assert not (batch / "card.html").exists()
    assert not (batch / "state.json").exists()


@pytest.mark.parametrize("published", ["2026-08-31", "2026-10-01"])
def test_checked_build_rejects_sources_outside_historical_period(batch, published):
    prepare_historical(batch, published)
    result = build(batch, "--period-start", "2026-09-01", "--period-end", "2026-09-30")
    assert result.returncode != 0
    assert "outside" in result.stderr
    assert not (batch / "content.json").exists()
    assert not (batch / "state.json").exists()


def test_historical_build_preserves_state_when_output_is_a_hard_link(batch):
    prepare_historical(batch)
    state = batch / "state.json"
    write(state, {"schema_version": 1, "seen_events": {}})
    before = state.read_bytes()
    os.link(state, batch / "content.json")
    result = build(batch, "--period-start", "2026-09-01", "--period-end", "2026-09-30")
    assert result.returncode != 0
    assert "separate" in result.stderr
    assert state.read_bytes() == before


@pytest.mark.parametrize(
    "period",
    [
        {"start": "2026-09-01"},
        {"start": "2026-09-30", "end": "2026-09-01"},
        {"start": "20260901", "end": "2026-09-30"},
    ],
)
def test_saved_content_rejects_invalid_historical_period(tmp_path, period):
    content = json.loads(EXAMPLE.read_text())
    content["period"] = period
    write(tmp_path / "content.json", content)
    result = cli(
        "render.py",
        "render",
        "--content",
        tmp_path / "content.json",
        "--template",
        ROOT / "skills/talent-alpha/references/templates/overnight_card.template.html",
        "--out",
        tmp_path / "card.html",
        "--strict",
    )
    assert result.returncode != 0
    assert not (tmp_path / "card.html").exists()


def test_saved_historical_card_checks_sources_and_ignores_daily_seen_ids(batch):
    prepare_historical(batch)
    result = build(batch, "--period-start", "2026-09-01", "--period-end", "2026-09-30")
    assert result.returncode == 0, result.stderr
    events = json.loads((batch / "raw.json").read_text())
    write(batch / "raw_events.json", events)
    write(batch / "talent-alpha-state.json", {"seen_events": {"fund-test": {}}})
    good = cli(
        "validate_card.py", "check", "--card", batch / "content.json", "--pull", batch
    )
    assert good.returncode == 0, good.stdout + good.stderr
    events[0]["published_at"] = "2026-08-31"
    write(batch / "raw_events.json", events)
    bad = cli(
        "validate_card.py", "check", "--card", batch / "content.json", "--pull", batch
    )
    assert bad.returncode != 0
    assert "outside" in bad.stdout + bad.stderr


def test_selector_excludes_future_events_even_inside_requested_bounds(tmp_path):
    write(tmp_path / "raw.json", [{"event_id": "future", "published_at": "2999-01-01"}])
    result = select(tmp_path, "--end", "2999-01-01")
    assert result.returncode == 0, result.stderr
    assert json.loads((tmp_path / "selected.json").read_text()) == []
    assert (
        json.loads((tmp_path / "audit.json").read_text())["excluded"][0]["reason"]
        == "future_date"
    )


def test_saved_historical_check_does_not_require_readable_daily_history(batch):
    prepare_historical(batch)
    result = build(batch, "--period-start", "2026-09-01", "--period-end", "2026-09-30")
    assert result.returncode == 0, result.stderr
    write(batch / "raw_events.json", json.loads((batch / "raw.json").read_text()))
    (batch / "talent-alpha-state.json").write_text("unreadable daily history")
    checked = cli(
        "validate_card.py", "check", "--card", batch / "content.json", "--pull", batch
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr


def test_saved_historical_content_rejects_an_age_longer_than_its_period(batch):
    prepare_historical(batch)
    result = build(batch, "--period-start", "2026-09-01", "--period-end", "2026-09-30")
    assert result.returncode == 0, result.stderr
    content = json.loads((batch / "content.json").read_text())
    content["candidates"][0]["age_days"] = 30
    content["candidates"][0]["event_age_label"] = "30d before period end"
    write(batch / "invalid.json", content)
    result = cli(
        "render.py",
        "render",
        "--content",
        batch / "invalid.json",
        "--template",
        ROOT / "skills/talent-alpha/references/templates/overnight_card.template.html",
        "--out",
        batch / "invalid.html",
        "--strict",
    )
    assert result.returncode != 0
    assert not (batch / "invalid.html").exists()


@pytest.mark.parametrize(
    "filename", ["talent-alpha-early-state.json", "custom-early-history.json"]
)
def test_checked_build_preserves_early_history_outputs(batch, filename):
    prepare_historical(batch)
    early = batch / filename
    write(early, {"schema_version": 1, "organization": "Example Co", "leads": {}})
    before = early.read_bytes()
    result = build(
        batch,
        "--period-start",
        "2026-09-01",
        "--period-end",
        "2026-09-30",
        "--out",
        early,
    )
    assert result.returncode != 0
    assert early.read_bytes() == before
    assert not (batch / "card.html").exists()
