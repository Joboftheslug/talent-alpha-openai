# Public employee posts and early signals

This is a research workflow executed by the host's actual public web/search tools.
It is not an authenticated social feed, a crawler, or a promise of exhaustive
LinkedIn/X/Reddit coverage. Never bypass sign-in walls, platform controls or deleted
posts. An indexed snippet is partial evidence; say when the original could not be
read. Public access gaps must remain visible even if every planned query ran.

## Saved setup and source plan

Use the selected targets from talent-alpha-targets.json. Older single-role profiles
can be normalized to a temporary one-target registry using the confirmed profile
and Config schema; do not invent missing criteria or change the active profile.
Private optional talent-alpha-research-settings.json lives beside the registry:

~~~json
{
  "schema_version": 1,
  "organization": "Example Co",
  "employers": [
    {"name": "Example Labs", "priority": "high", "role_ids": ["ENG-01"], "active": true}
  ]
}
~~~

No employer list is required. Missing settings means role-led discovery, not a
hard-coded employer list. Validate organization and role IDs. Preserve exclusions.
An employer can be relevant to several roles; exclusions apply per role. A high
priority means a company-wide public/indexed search on **each of LinkedIn, X
(including twitter.com), and Reddit on every run**. Normal employers also receive
targeted checks. The plan includes broader role/function/skill searches and a
layoffs.fyi check for each role. Never confine discovery to named priorities.

~~~text
<python> "<plugin-root>/skills/talent-alpha/scripts/research.py" plan --targets "<workspace>/talent-alpha-targets.json" --settings "<workspace>/talent-alpha-research-settings.json" --start "<START>" --end "<END>" --out "<run>/research-plan.json"
~~~

On daily runs add --state "<workspace>/talent-alpha-early-state.json" when it
exists. This rechecks active unresolved employers on all three social platforms
until expiry, without changing the saved watchlist. Explicitly inactive employers
stay disabled. Omit --state for historical plans.

Omit --settings only when that file does not exist. Repeat --role ID to narrow the
plan, or omit to include all saved targets. Run this once for the selected scope,
not once per activated role. Preserve the generated plan with its query IDs.
For a daily run use the seven calendar dates ending on RUN_DATE for the early
companion. Ranked events retain their existing 3/7-day rules. For an explicit
historical request use both inclusive user-confirmed dates, never silently clip
them to the daily windows. Do not report future dates as completed research.

Execute each query with actual host tools. Supplement the seed queries using saved
sectors, seniority, eligible geography, work arrangement and priority triggers;
record additional searches in the check note/links. Do not AND every requirement
into a query and miss teams whose posts omit location or skills. Search uncertainty
around acquisitions/integrations, restructurings, funding, team departures and
first-person job seeking. A verified acquisition alone proves none of those staff
impacts. Follow original company/filing/news evidence and original employee posts.
On layoffs.fyi inspect relevant dated entries and click through to their original
source; tracker row dates and counts are leads, never automatic Filed evidence.
If the dynamic tracker cannot be read, report that specific gap; indexed results
are partial coverage, not proof that the tracker itself was checked.

Assess **new and named employers** against the whole saved setup. Include only
plausible company/team leads. Record the affected team/functions and location only
where supported. Headquarters, a sector label or a company-level headcount do not
establish affected engineering roles, country distribution or individual availability.
Unknowns stay unknown. A fit rationale is separate from a source-stated fact.
Do not collect employee profiles, names, contact lists or inferred personal traits.

## Coverage file

Write observations.json as an array of exactly these objects:

~~~json
[{"query_id":"<generated ID>","status":"inaccessible","note":"Original page requires sign-in; public indexed snippet only.","links":[]}]
~~~

Statuses: results (requires observed links), no_result (query completed but found
no relevant indexed results), inaccessible (could not check), deferred (not run).
Every missing plan ID is explicitly deferred. Unknown and duplicate IDs fail.
No-result is limited to the stated query/access; it never means no layoffs or no
employee concerns exist. If some results were accessible but others blocked, use
results with the exact limitation in note. The coverage complete flag means all
planned **public/indexed checks** completed, not unrestricted platform access.
Present source-by-source and priority-employer coverage with the report. Never
say all sources clear when any are inaccessible/deferred. A public-only partial
report may be delivered with its limitations; it cannot be called comprehensive.

## Separate early companion contract

Write signals.json as an array. Required fields (unknown dates are null):

~~~json
[{
  "id":"example-team-change",
  "company":"Example Labs",
  "kind":"employee_report",
  "summary":"An employee reports a team change; the wider impact is unverified.",
  "event_date":null,
  "published_date":"2026-12-10",
  "observed_date":"2026-12-14",
  "target_ids":["ENG-01"],
  "fit_reason":"The post mentions reliability testing; affected location remains unknown.",
  "functions":["reliability testing"],
  "locations":[],
  "evidence":"employee",
  "sources":[{"url":"https://www.linkedin.com/posts/fictional-example","origin":"https://www.linkedin.com/posts/fictional-example","platform":"linkedin"}]
}]
~~~

Use stable IDs for the underlying claim, not each run or repost. kind is
workforce_event, acquisition_uncertainty, employee_report or funding_uncertainty.
evidence is official, independent_reports, employee, anonymous, secondhand or
user_reported. The last permits no public URL when the only source is the user;
label it explicitly. Do not upgrade a first-person report just because it is dated.
platform is linkedin, x, reddit, official, news, layoffs.fyi or other. origin is
the original evidence URL: copies, syndicated articles and reposts share it.
Two URLs repeating one origin do not corroborate. Genuine independent_reports
requires at least two distinct underlying origins **and critic-verified independent
reporting**. Structural validation alone cannot establish authenticity/independence.

Dates have separate meanings: event_date is when the described development
happened; published_date is when its evidence appeared; observed_date is when this
run saw it. Use exact YYYY-MM-DD only. Unknown dates stay null, never guessed from
search rankings or rounded relative labels. A fresh post about an old event is
background unless it substantiates a genuinely new, dated development. Add that
as a specific material update, retaining the older context and original links.

~~~text
<python> "<plugin-root>/skills/talent-alpha/scripts/research.py" review --plan "<run>/research-plan.json" --observations "<run>/observations.json" --signals "<run>/signals.json" --state "<workspace>/talent-alpha-early-state.json" --as-of "<RUN_DATE>" --out "<run>/early-review.json"
~~~

Add --historical for explicit intervals. Review is read-only and produces four
groups: workforce_candidate, early_development, verification_queue and background.
Undated/unverified claims stay in the untiered verification queue; dated supported
non-workforce developments stay early_development. Background is explicitly outside
the selected period, not counted as fresh. workforce_candidate is **not a ranked
card**: it must independently meet the normal event pipeline, judges, critics and
checked builder. Never include early/verification counts in layoffs or tier totals.
Report countries/departments from supported affected locations/functions; show
unknowns separately rather than mapping headquarters to affected teams.

## Independent review, publication and memory

An empty ranked-event batch must still complete early review and coverage. Send a
fresh read-only critic the plan, observations, signals, review and source evidence,
plus this reference and agents/critic.md. Do this even for early-only/no-signal runs.
The critic verifies actual searches, source/date accuracy, employer fit, exclusions,
original-vs-copy independence, no people-level inference and visible access gaps.
It must not receive a desired conclusion. RETURNED blocks publishing/recording the
companion; repair and re-review with at most two laps, then report blocked if needed.

After PASS publish a concise untiered companion with original links, affected
team/location, role fit, three dates, evidence status, uncertainties and coverage.
On daily runs report only newly/materially changed leads selected by report_ids;
match canonical IDs to proposed_state.leads. Mention unchanged watched counts,
not the same allegations again. Keep background outside current counts. Historical
reports include all in-period candidates/early evidence and a clearly labelled
verification queue; ignore daily dedupe and do not record history.

The critic returns a small separate verdict JSON bound to the exact review:
~~~json
{"status":"PASS","review_digest":"<early-review.json review_digest>"}
~~~

~~~text
<python> "<plugin-root>/skills/talent-alpha/scripts/research.py" record --review "<run>/early-review.json" --verdict "<run>/early-critic-pass.json" --state "<workspace>/talent-alpha-early-state.json"
~~~

Only the coordinator records after the real critic PASS. A digest detects changed
artifacts; it does not authenticate the reviewer or replace an actual fresh context.
Historical reviews reject record. The dedicated ledger cannot overwrite ranked
history. Concurrent changes since review require re-review.

Unresolved leads are watched for 30 days after first observation or a material
update. Mere observation, paraphrasing, renamed IDs with the same origin and
reposts do not renew or re-report them. A material change requires changed dated facts/evidence status supported by
original evidence, including a verified update at an existing original URL. The
critic checks substance. Reordering lists, tracking-query URL variants, and X/
Twitter aliases do not count as new evidence. Previously linked roles are retained
when one selected role receives a material update.
Newly matched target links are saved without repeating a claim or extending its
watch. Expired entries are archived, with origin and evidence-version tombstones
retained so older versions cannot replace newer evidence or become new again. A genuine new sourced development can reopen a lead. Do not
prune tombstones as if they were daily ranked-event history. Settings and ledger
are optional private continuity files, organization/role validated, never packaged
or committed. Removing roles requires explicitly migrating their saved lead links.

This repository change does not publish the shared plugin or start a schedule.
