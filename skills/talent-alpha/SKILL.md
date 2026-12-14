---
name: talent-alpha
description: "Use when asked to run Talent Alpha, scan for layoffs or funding distress, check hiring signals, generate a ranked research card, or retry delivery of an existing Talent Alpha card or settings bundle. For first-time settings use talent-alpha-setup."
---

# Talent Alpha: research and checked hiring cards

## Delivery-only requests: branch here first

For "retry delivery", "download the last card", or "send the existing settings
bundle again", follow references/DELIVERY.md using the original manifest and
files. This also covers setup-only bundles. Do not enter step 0, run a live
capability gate, activate roles, interview again, research, rebuild or record
history. Only Python, existing artifacts and the actual delivery route are needed.
Missing original files block recovery; explain that instead of starting a new scan.
Return after reporting the delivery result. Continue below only for a new scan.

Read `references/OPENAI_RUNTIME.md` first. Resolve the installed resources, Python,
writable workspace and actual host capabilities before using the commands below.
Placeholders are values to substitute and quote, not environment variables.
Use the PowerShell invocation operator `&` when calling a quoted executable there.

The scanner shortlists company events; two independent judges evaluate them;
separate critics review their verdicts; the checked Python builder produces HTML.
Never generate the final HTML yourself or play several independent roles in one
chat. Companies and functions appear on cards, never named individuals. Nothing in
this workflow contacts people, starts sourcing, publishes a plugin or schedules a job.

## 0. Runtime and saved role

Run `runtime.py check` in `live` mode using the host observations described in
OPENAI_RUNTIME. Require a READY result before research. A frozen offline evaluation
uses `fixture` mode only when explicitly requested and is labelled fictional.

Read `<workspace>/onepromptman-profile.md`. If absent or without this kit's block,
offer setup or collect the minimum: confirmed company, role title/functions/location,
and signal-source industries. Never choose a company for the user. Save the minimum
using `<plugin-root>/PROFILE-SPEC.md`, leaving unstated leverage empty.
A `setup_incomplete` marker means resume setup before scanning.

For `talent-alpha-targets.json`, select the named role; for "all my targets", process
roles separately. Otherwise use and name the active role, asking only if ambiguous.
Activate each selected role with:

```text
<python> "<plugin-root>/skills/talent-alpha/scripts/targets.py" --targets "<workspace>/talent-alpha-targets.json" --out-dir "<workspace>" --role "<id>" --profile "<workspace>/onepromptman-profile.md"
```

Before any activation, retain the original profile bytes. Restore them in a finally
step after an all-targets run, including failure or interruption. Do not run two
jobs against the same profile/state concurrently. A role gets its own run folder,
card and history. Older single-role profiles work without a registry.

Read the profile and `references/03_TARGETING_PLAYBOOK.md`. Derive:
- `COMPANY_PROFILE`: kit leverage paragraph verbatim.
- `COMPANY_FACTS`: size and stage from saved fields, empty when absent; drop provenance tags.
- `OPEN_ROLE`: saved title, functions and location as JSON.
- `SOURCING_CRITERIA`: saved JSON or an empty object for older profiles.
- `RUN_DATE`: today in UTC as YYYY-MM-DD, unless a user/evaluation fixes it.
- `state_file`: saved path or `talent-alpha-state.json`, resolved inside the workspace.

State briefly which company/role and saved priorities this run uses. Preserve the
saved max_shown and include_funding_distress unless overridden (older defaults 10
and true). Do not repeat setup questions on a daily run.

## 1. Pull and dedupe

Create a unique `<workspace>/talent-alpha-runs/<RUN_DATE>-<role>/`, adding a suffix
if needed. Never overwrite an existing run. Optional pasted context goes verbatim
in `inputs/braindump-<RUN_DATE>.md`.

Before the ranked-event pull, follow `references/PUBLIC_SOURCE_RESEARCH.md`: generate
one setup-driven plan for the selected scope, execute public/indexed LinkedIn, X,
Reddit and layoffs.fyi checks, and save observations plus early signals. Include
every active priority employer on all three social platforms and broader discovery.
Keep this companion separate from the ranked pipeline. An empty ranked batch does
not skip the companion or its independent critic.

Use actual native web search according to `references/02_SOURCING_MATRIX.md`.
Search the confirmed industries, functions, eligible locations and triggers.
Respect disabled event types, company exclusions and remote geography. Skip the
funding search when disabled. Native search is Reported-tier coverage, not proof
of an authenticated Filed-tier WARN feed. Explain that distinction once.

Normalize results with `references/EVENT_PIPELINE_SCHEMA.md` section 1 into
`<run>/raw_events.json`. Preserve original title, snippet, date and URL. Funding
company names must occur in title/snippet. Unknown locations stay empty.
A failed search is a blocked/partial research run, never "nothing new". Report
which source category failed; do not publish a complete card from a failed pull.
Do not invent facts or replace unavailable research with estimates.

```text
<python> "<plugin-root>/skills/talent-alpha/scripts/state.py" dedupe --events "<run>/raw_events.json" --state "<state>" --as-of "<RUN_DATE>" --out "<run>/new_events.json"
```

The command drops seen IDs and events outside their windows: 3 days for layoffs
and shutdowns, 7 for funding distress. History lives in the workspace, not the run
folder. An empty new batch stops the ranked pipeline, but still completes the
separately reviewed early companion and coverage. Distinguish no search results,
seen IDs, stale events and filtered-out events using actual counts.

For a user-requested historical interval, replace dedupe with the read-only selector:

```text
<python> "<plugin-root>/skills/talent-alpha/scripts/state.py" select --events "<run>/raw_events.json" --start "<START>" --end "<END>" --out "<run>/new_events.json" --audit "<run>/interval-audit.json"
```

Use inclusive UTC dates and preserve the audit. Pass both --period-start and
--period-end to the checked build below; use END as the evaluation date in join
and judge briefs. Historical selection ignores daily seen IDs and the checked
build does not change daily history. Date-uncertain claims belong in the separate
verification queue, not a dated workforce total. Add --historical to early review.

## 2. Scanner and deterministic join

Create a fresh agent context using `agents/scanner.md` as an explicit role brief.
Supply absolute plugin/run/input paths plus COMPANY_PROFILE, COMPANY_FACTS,
OPEN_ROLE, SOURCING_CRITERIA and RUN_DATE. It reads `new_events.json` and writes
`shortlist.json`. Its output manifest must arrive before the join.

If an agent returns NEED_INPUT, collect all missing items into one user question
only where existing context cannot answer them. Resume the halted producer with
the answers. Do not proceed on a partial/missing artifact.

```text
<python> "<plugin-root>/skills/talent-alpha/scripts/render.py" join --raw "<run>/new_events.json" --shortlist "<run>/shortlist.json" --as-of "<RUN_DATE>" --out "<run>/trusted_candidates.json"
```

The join removes invented IDs and restores source facts. Report any drop count.
If the trusted batch is empty, report no relevant ranked events, with no ranked
judges or ranked-history update. Continue early review and source coverage.

## 3. Independent judges

Start two fresh contexts with `agents/advocate.md` and `agents/skeptic.md`.
Use the same trusted candidates, profile variables, sourcing criteria and run date.
Prefer parallel execution; sequential fresh contexts also preserve independence.
Neither receives the other's output, reasoning or verdict path. Give each only its
own output path: `advocate_verdicts.json` or `skeptic_verdicts.json`. Do not allow
directory searches for other judgments. Use host-configured models; do not invent
model names or silently override a user's choice.

Consolidate missing-input requests from both before asking. Resume only producers
that halted. The coordinator does not supply desired scores.

## 4. Separate critics and repairs

Create a new read-only critic context per verdict with `agents/critic.md`, the
owning judge's brief, its one verdict file and the original grounding inputs.
Do not give it the other verdict. Critics may read, but never edit or record state.
Where the host cannot restrict tools, enforce this in the task and audit the result.

RETURNED means any HIGH finding, any MED finding on a `why`, `hook` or `edge`
slot, or at least three MED findings. LOW is advisory. For each RETURNED verdict:
1. Copy its pre-repair bytes to `<run>/laps/<judge>_verdicts.lap<N>.json`, starting at 0.
2. Send findings only to its owning producer: "Fix each finding by removing the
   ungrounded claim; do not substitute an inference, and do not explain a score
   in why, hook or edge."
3. Review the revised file with another fresh critic.

At most two repair laps per verdict. If still RETURNED, stop and report remaining
findings and draft paths. No checked card and no state update. Record critic
reports and any changed tiers. Reconciliation compares the verdicts that passed
the critic, not the initial drafts.

## 5. Checked build

Only after both critics PASS. Set AUTHOR to the saved author exactly, including an
explicitly empty value when credit is off. Use "Your name" only if the author field
is absent, not when it is present and empty. Pass the empty value as an actual
empty argument using the host's argument-list API when necessary.

```text
<python> "<plugin-root>/skills/talent-alpha/scripts/render.py" build --raw "<run>/new_events.json" --trusted "<run>/trusted_candidates.json" --advocate "<run>/advocate_verdicts.json" --skeptic "<run>/skeptic_verdicts.json" --profile "<workspace>/onepromptman-profile.md" --state "<state>" --author "<AUTHOR>" --company-name "<organization>" --role-title "<OPEN_ROLE.title>" --role-location "<OPEN_ROLE.location>" --max-shown <N> --as-of "<RUN_DATE>" --out "<run>/content.json" --html "<run>/overnight_card.html"
```

This requires one unique verdict from each judge for every trusted ID. It checks
grounding and schema, renders temporary outputs, verifies HTML, publishes the
outputs and records shown/held IDs. S/C disagreements are held even in the first
slot. Missing company size/stage requires neutral M axes. Fit-axis names and score
explanations cannot ship as why/hook/edge text.

A failed check leaves existing card/history untouched. Return the diagnostic to
its producer, preserving independent review on changed verdicts. Never bypass a
failed build using low-level render/state-record commands or hand-editing HTML.
The checked build is the only production publishing path.

If the user explicitly requests a sourcing handoff file, add `--sourcing-handoff`.
Deliver the file alongside the card; null targets means no S/A signal qualified.
External sourcing, messaging and scheduling are separate user-authorized tasks.
The retained integrations at https://github.com/Joboftheslug/talent-alpha-openai/blob/main/docs/sourcing-handoff.md are legacy reference, outside this package.

## 6. Deliver and preserve continuity

Complete the independent early-companion critic and daily-only record command in
PUBLIC_SOURCE_RESEARCH.md even when there is no ranked card. Show dated workforce
events, supported early developments, unverified/undated leads and older background
as separate sections with distinct counts. Include actual coverage and access gaps.
For all targets, group by supported affected country and department, retaining an
unknown group; do not infer location or team from headquarters. Keep every ranked
card on the checked-build path. A partial-source companion must say it is partial.

Follow `references/DELIVERY.md`: export and inspect the bundle, prepare the
artifact-hash manifest, observe the actual delivery result and run its checker.
Report generation, preview/download and confirmed saving separately. For retry
requests use that existing manifest and files; do not start again at research.

Use the host's actual file/artifact delivery tool or a usable local link. State
the hero company and why-now, tier counts, shown/held counts and hold reasons,
join drops, state total/pruning, and any repaired tiers. Cards are drafts for
human review. If delivery fails after build success, keep the verified files and
updated history and report their location; do not silently rerun research.

For session-only storage, export settings/history with `continuity.py` and return
the bundle as described in OPENAI_RUNTIME. On a later session inspect it, confirm
organization/roles and restore into a new folder. Exporting is not durable storage
until the user has saved the delivered file.

## Non-negotiables

- Facts trace to source evidence; leverage traces to a specific profile detail or is empty.
- Scanner functions are inference; title chips only name source-stated functions.
- Independent judges and separate read-only critics are mandatory.
- No em dashes, invented identifiers, placeholder or generic filler in card text.
- Scheduling and cross-session durability need separate host acceptance; do not promise them.
- A fixture run does not prove live-news accuracy or ChatGPT host acceptance.

## References

OPENAI_RUNTIME.md describes host discovery and continuity; 00_SHARED_CORE.md
defines shared honesty rules; 02_SOURCING_MATRIX.md defines evidence tiers;
03_TARGETING_PLAYBOOK.md defines role criteria; EVENT_PIPELINE_SCHEMA.md defines
the JSON contracts; PUBLIC_SOURCE_RESEARCH.md defines source planning, early
review and the separate 30-day ledger. All are in this skill's references directory.
