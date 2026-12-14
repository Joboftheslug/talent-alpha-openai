# Public-source research Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Make public employee/early-signal research repeatable from saved hiring targets with honest coverage and dates.
**Architecture:** A standard-library research module emits query plans, validates a separate untiered companion and manages its independent memory. Existing ranked-event build and scoring remain the sole card publisher. Explicit interval support changes filtering/presentation without writing daily history.
**Tech Stack:** Python 3.10+, pytest, Ruff, retained Node 24 workflow checks, native host search.
**Spec:** docs/superpowers/specs/2026-12-14-public-source-research.md

## Global Constraints
No private client/employee/runtime data in Git. Preserve MIT attribution and legacy provider boundaries. No third-party runtime dependencies. Fresh-context full review and testing before PR merge; no shared-plugin publication.

## Review Focus
- No employer list: generate useful role-based searches without inventing a watchlist.
- Excluded or role-unrelated employers: never silently search them for the wrong target.
- Blocked/missing social-source checks: partial coverage, not evidence of no signals.
- Undated/anonymous/reposted claims: never enter dated workforce counts or gain corroboration from copies.
- Historical reruns and archived leads: daily state unchanged and old claims never renewed by observation.

### Task 1: Research plan, companion and lead memory
**Files:** new skills/talent-alpha/scripts/research.py; tests/test_research.py.
**Interfaces:** validate_settings(value, organization=None, role_ids=None); make_plan(targets, settings, start, end, selected_roles=None); coverage(plan, observations); validate_signals(value, target_ids, observed_on); classify_signal(signal, start, end); update_leads(state, signals, as_of, organization). CLI plan, review and record provide file handoffs; review is read-only, record only after critic PASS.
- [ ] Write failing behavioral tests for priority three-platform queries, role-led discovery without a list, exclusions/scope, tracker checks and missing/inaccessible coverage.
- [ ] Run focused tests and capture RED.
- [ ] Implement query planning/coverage and pass those cases.
- [ ] Write failing tests for separate dates, anonymous claims, duplicate origins, older/future/undated evidence, no premature memory writes, 30-day expiry, repeat/paraphrase suppression and material updates.
- [ ] Implement validated companion/ledger commands, run all focused cases, record GREEN.

### Task 2: Explicit ranked-event intervals
**Files:** state.py, render.py, validate_card.py, card content schema, interval tests.
**Interfaces:** state.py select --start --end --events --out --audit; render.py build --period-start --period-end; optional content period {start,end}. Both bounds required; explicit intervals preserve daily state and ignore daily dedupe. Interval audit records excluded/malformed events.
- [ ] Write failing tests for inclusive dates, UTC boundaries, inverted bounds, duplicates, future/outside/malformed dates and input/output alias protection.
- [ ] Implement selector and checked builder/presentation with unchanged daily behavior.
- [ ] Prove daily history byte preservation, correct period labels and old-card compatibility. Regenerate legacy exports only if a shared source requires it.

### Task 3: Portable settings and packaging
**Files:** continuity.py, targets.py, runtime.py, package_plugin.py, .gitignore; continuity/package tests.
**Interfaces:** optional talent-alpha-research-settings.json and talent-alpha-early-state.json are validated, organization-bound private runtime files. Old schema-1 bundles remain valid. These names cannot alias ranked-event state.
- [ ] Write failing real export/restore and alias tests, then implement optional validated transfer.
- [ ] Exercise the new CLI from an extracted package path with spaces; reject missing required research resources.
- [ ] Keep private examples out of archives and preserve identity/attribution.

### Task 4: Orchestration, docs and acceptance
**Files:** run/setup skills, sourcing/shared/critic/runtime references, agents/scanner.md, PROFILE-SPEC.md, README, CHANGELOG, architecture, glossary, verification records and version metadata.
- [ ] Document and invoke the real plan/review/record commands, actual source coverage and separately reviewed early-only runs.
- [ ] Explain date windows, 30-day lead semantics, limits and native source-tool discovery.
- [ ] Run Ruff lint/format, complete pytest including Node tests, workflow drift and dependency audit.
- [ ] Build/extract package and run demo plus actual independent host-agent acceptance using fictional fixtures.
- [ ] Have a new agent with no prior context inspect the final diff and independently run all required checks.
- [ ] Open PR, wait for Python 3.10/3.11/3.14 CI, resolve any failures and merge only after all gates pass.

## Execution notes
User confirmed scope and implementation/merge authorization during the interview. No additional design approval is needed. Task 2 can run independently of Task 1 with exclusive file ownership; the final reviewer is separate from every implementer.
