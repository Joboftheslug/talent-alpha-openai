import copy

import pytest
import test_research_regressions as f

r = f.research


def test_old_observation_does_not_revert_verified_update_and_reopen_archive():
    original = f.sig(evidence="official", kind="workforce_event", functions=["Testing"])
    initial = f.saved(original)
    updated = f.sig(
        evidence="official",
        kind="workforce_event",
        functions=["Testing", "Reliability"],
        published_date="2026-12-15",
        observed_date="2026-12-15",
    )
    revised = r.update_leads(
        initial, [updated], "2026-12-15", "Fictional Hiring Company"
    )
    assert revised["report_ids"] == ["claim-1"]
    archived = r.update_leads(
        revised["state"], [], "2027-01-20", "Fictional Hiring Company"
    )["state"]
    repeat = copy.deepcopy(original)
    repeat["observed_date"] = "2027-01-20"
    result = r.update_leads(
        archived, [repeat], "2027-01-20", "Fictional Hiring Company"
    )
    assert result["report_ids"] == [], result
    assert result["state"]["leads"]["claim-1"]["status"] == "archived"
    assert result["state"]["leads"]["claim-1"]["signal"]["functions"] == [
        "Testing",
        "Reliability",
    ]


def test_linkedin_activity_word_in_slug_does_not_merge_distinct_posts():
    first = "https://www.linkedin.com/posts/fictional_business-activity-2026-update-activity-1234567890123456789-AbCd"
    second = "https://www.linkedin.com/posts/fictional_business-activity-2026-update-activity-9876543210987654321-EfGh"
    assert r.url(first) != r.url(second), (r.url(first), r.url(second))
    state = f.saved(f.origin(f.sig(), first))
    result = r.update_leads(
        state,
        [f.origin(f.sig(id="second-claim", observed_date="2026-12-15"), second)],
        "2026-12-15",
        "Fictional Hiring Company",
    )
    assert result["report_ids"] == ["second-claim"]


def test_new_target_association_saved_without_rereport_or_watch_refresh():
    state = f.saved(f.sig(target_ids=["R1"]))
    result = r.review(
        r.make_plan(
            [f.config("R1"), f.config("R2")],
            f.prefs(),
            "2026-12-09",
            "2026-12-15",
            ["R2"],
        ),
        [],
        [f.sig(target_ids=["R2"], observed_date="2026-12-15")],
        state,
        "2026-12-15",
    )
    lead = result["proposed_state"]["leads"]["claim-1"]
    assert set(lead["signal"]["target_ids"]) == {"R1", "R2"}, lead
    assert result["report_ids"] == []
    assert lead["last_material"] == "2026-12-14" and lead["expires_on"] == "2027-01-13"
    followup = r.make_plan(
        [f.config("R1"), f.config("R2")],
        f.prefs(),
        "2026-12-10",
        "2026-12-16",
        ["R2"],
        lead_state=result["proposed_state"],
    )
    assert any(q["employer"] == "Fictional Labs" for q in followup["queries"])


def test_significant_query_identifier_survives_tracking_normalization():
    one = "https://example.test/article?id=first&utm_source=share"
    two = "https://example.test/article?id=second&utm_source=share"
    assert r.url(one) != r.url(two)
    assert r.url(one) == r.url(
        "https://example.test/article?utm_campaign=demo&id=first"
    )


def test_linkedin_post_and_feed_alias_still_match():
    one = "https://www.linkedin.com/posts/fictional_testing-update-activity-1234567890123456789-AbCd?utm_source=share"
    two = "https://linkedin.com/feed/update/urn:li:activity:1234567890123456789/?trk=public_post"
    assert r.url(one) == r.url(two)


def test_material_rule_ignores_cosmetic_facts_and_summary_changes():
    state = f.saved()
    repeat = f.sig(
        functions=[" TESTING ", "reliability"],
        summary="The same observation paraphrased.",
        fit_reason="Same fit phrased differently.",
        observed_date="2026-12-15",
    )
    result = r.update_leads(state, [repeat], "2026-12-15", "Fictional Hiring Company")
    assert result["report_ids"] == []
    assert result["state"]["leads"]["claim-1"]["expires_on"] == "2027-01-13"


def test_social_url_aliases_do_not_supply_independent_corroboration():
    item = f.sig(evidence="independent_reports")
    item["sources"] = [
        {
            "url": "https://twitter.com/fictional/status/123?s=20",
            "origin": "https://twitter.com/fictional/status/123?s=20",
            "platform": "x",
        },
        {
            "url": "https://x.com/fictional/status/123",
            "origin": "https://x.com/fictional/status/123",
            "platform": "x",
        },
    ]
    with pytest.raises(ValueError, match="independent"):
        r.validate_signals([item], ["R1"], "2026-12-14")
