---
name: talent-alpha-setup
description: "Use when setting up Talent Alpha, adding or changing hiring targets, updating saved research priorities, or restoring settings and history in ChatGPT or Codex."
---

# Talent Alpha setup

If asked only to retry delivery of already saved settings, use
../talent-alpha/references/DELIVERY.md with the existing manifest and export and
return. Do not re-enter setup, change roles or require research capabilities.

Read [the OpenAI execution guide](../talent-alpha/references/OPENAI_RUNTIME.md), then resolve the plugin root and Python. Read <plugin-root>/PROFILE-SPEC.md and the [targeting playbook](../talent-alpha/references/03_TARGETING_PLAYBOOK.md).

Use the host's user-input tool when available, otherwise ordinary conversation. Accept a pasted job description. Keep optional unknowns empty and preserve existing shared fields and other kits.

## 0. Read existing settings

Inspect onepromptman-profile.md, talent-alpha-targets.json and optional talent-alpha-research-settings.json in the chosen working folder. Reuse the confirmed organization and roles, and resume any setup_incomplete marker rather than restarting the interview. If a settings-and-history bundle is supplied, follow the execution guide's inspect/confirm/restore flow into a new folder.

## 1. Explain and check

Run the execution guide's runtime check in setup mode. Missing search or independent agents permits saving confirmed settings, but live_scan_ready=false must be reported: a research run is blocked until those tools are available. Missing Python, packaged resources or writable storage prevents a completed saved setup; offer the collected plan as a draft instead.

Explain that Talent Alpha finds fresh company-level layoff, closure and funding-distress signals. It produces research leads, not people proven available. S/A means investigate, B means watch or verify, C means poor fit. A human reviews the result; setup starts neither research, outreach nor a schedule.

## 2. Confirm the organization

Ask whether the company already on file is still the hiring organization; a yes
is sufficient. Never silently select it from chat history. On a first setup,
ask the company name and optional website. For a different organization, explain
the conflict and use a separate working folder unless the user explicitly wants
to replace the shared company. Do not leave old roles attached to a new company.

Fill missing `## Organization` name, domain, descriptor and locations only with
stated facts or optional web research confirmed by the user. Tag provenance.
Do not research compensation or relocation promises into the profile. If web
research happens, stamp `researched:` with its date.

## 3. Ask which roles they want to target

Ask: "Which roles or role families do you want to source for, and where can you
hire them? A job description works too." Start with their highest-priority role;
offer to save others in the same pass. For each, collect or confirm:

- Title and adjacent functions, seniority and essential skills.
- Location and on-site, hybrid or remote terms. For remote, eligible countries,
  regions or time zones; for on-site, commute area and whether relocation exists.
- Any company exclusions or other explicit sourcing constraints.

Propose adjacent titles from the role, not a generic chip list. Ask only for
missing essentials. Seniority, skills and optional constraints may stay unknown;
role title/functions and a stated location scope are required. Do not interpret
an empty location as worldwide. Assign stable role IDs such as `ENG-01` and
`SALES-01`. Preserve IDs when editing existing targets.

## 4. Explain and propose the daily search plan

For each role, use the playbook to propose transferable source industries,
priority triggers and enabled event types. Explain why each would surface
relevant work. Ask the recruiter to accept or adjust the proposal, rather than
asking them to invent the feed taxonomy. Confirm at least one source industry.

Show one hypothetical fit and one non-fit for their role. For example, a local
plant closure could justify researching process engineers; a funding announcement
without evidence of workforce impact does not. Keep hypotheses distinct from
news found during an actual run. Acquisition/integration uncertainty and employee reports can be investigated using
public/indexed LinkedIn, X (including twitter.com) and Reddit. They stay untiered
until supported; acquisition itself does not prove redundancies or availability.
Check layoffs.fyi and follow original evidence. Explain sign-in/indexing gaps and
that no-result differs from could-not-check.

Offer an optional employer watchlist tied to role IDs with high/normal priority
and active status. High priorities are checked on all three social platforms every
run, alongside broader discovery matched to the setup. Save only confirmed names;
an empty list still produces role-based discovery. See the exact settings contract
and plan validation in ../talent-alpha/references/PUBLIC_SOURCE_RESEARCH.md.

Explain the three-day WARN window, seven-day funding-news and early-signal windows,
and explicit inclusive historical intervals that preserve daily history. Unresolved
early leads are watched for 30 days, archived without erasing dedupe tombstones,
and repeated only on material new evidence. In-session,
WARN searches are Reported unless the actual government source is read and supports a Filed classification. Geography and work arrangement are assessed from evidence, not inferred
from a company's headquarters. An unclear affected function becomes a research
question, not a claim that the source named it.

## 5. Capture the offer and shared preferences

Invite one open-text paragraph: "What can your company actually offer someone
who moves: compensation stance, equity, ownership, remote terms or relocation?
Only include promises you can stand behind; you can skip this."
Save the paragraph verbatim as `companyProfile` and the kit's `leverage`, with
`(stated by user)` in Markdown only. Never copy leverage from a sample. Do not
pressure the recruiter to supply confidential pay details.

Ask optional company size and stage; empty means neutral fit. Fill missing
shared `## Hiring` fields only with their general hiring information, and ask
missing `## Brand` voice/credit fields once (plain voice; credit on by default).
Ask the most cards to show (default 10, 1-12), whether funding-distress is enabled
(default yes), and a byline only if credit is on. Respect skipped fields.

## 6. Confirm, save and validate

Show one compact plan per role: role/skills, geography, industries, priority
triggers, event types, exclusions and unknowns. Ask for one confirmation of the
plan and which role to run first. Preserve shared fields; show any conflict
instead of overwriting it. During incomplete setup mark this kit's block with
`setup_incomplete: <section>`, and never replace completed targets with partial
answers.

Write `talent-alpha-targets.json` as `{"targets": [Config, ...]}` using
`<plugin-root>/skills/talent-alpha/references/content-schemas/n8n-config.schema.json`.
Each Config contains `companyName`, `companyProfile`, `companyFacts` (size/stage,
empty if unknown), `openRole` (id/title/functions/location), `targetSectors` (the
confirmed industries joined by commas), `sourcingCriteria` (the fields in the
playbook), `maxShown`, `includeFundingDistress`, and `author`. Use an empty author
when shared credit is off. Unknown optional criteria are empty strings/arrays;
omit eventTypes for all supported types or supply a nonempty enabled subset.

For new roles, set `stateNamespace` to the stable role ID. When upgrading a
single-role install, use `stateNamespace: ""` for its existing role to preserve
`talent-alpha-state.json` and legacy n8n IDs. Other roles need unique namespaces.
Never change an existing namespace casually: it changes the dedupe memory.
If the original profile has a custom `state_file`, save that exact path as
`stateFile` on its target so switching roles preserves that memory too.

Use <python> and <plugin-root> resolved by the OpenAI execution guide. Run from <workspace>, replacing placeholders with actual paths and quoting them for the current shell:

```text
<python> "<plugin-root>/skills/talent-alpha/scripts/targets.py" --targets talent-alpha-targets.json --out-dir . --role <selected-id> --profile onepromptman-profile.md
<python> "<plugin-root>/skills/talent-alpha/scripts/render.py" check-config --config talent-alpha-n8n-config.json
```

`targets.py` validates every role before writing, exports one n8n config per role,
and activates the selected role by replacing only this kit's block. Shared
Organization/Brand/Hiring and other kits are preserved. It writes role-specific
state paths and clears setup_incomplete only after successful validation. Fix
reported setup errors; do not call an invalid export a finished setup.


Before finishing, save the optional employer preferences in
<workspace>/talent-alpha-research-settings.json, never in the installed plugin.
Run research.py plan using the confirmed targets, optional settings and a valid
current date window to validate the organization and role links; generating a plan
does not execute searches. Keep talent-alpha-early-state.json independent from
ranked-event state. Continuity includes both optional private files when present.

## 7. Finish and preserve continuity

Follow ../talent-alpha/references/DELIVERY.md with a settings-only manifest. Check
the export, actual download route and saving confirmation separately. Missing
file-service authentication means partial delivery, not a failed saved setup or
permission to promise cross-chat storage. Retain the export for a delivery-only retry.

State the active organization, role and where settings were saved. For session storage, export the confirmed settings using continuity.py and deliver the bundle. Explain whether the next session can reuse the folder or must restore that bundle. Do not claim persistence that has not been tested.

Offer a first on-demand run using "run talent alpha for <role>" or "run all my targets". Run only if the user asks or accepts. n8n and automatic sourcing are legacy/separate work, not part of this setup. Existing filenames containing n8n are retained for saved-data compatibility; they do not start or configure an external service.
