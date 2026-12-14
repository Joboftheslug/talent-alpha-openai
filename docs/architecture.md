# Architecture

One deterministic Python engine supports both OpenAI host workflows. Host-specific
instructions discover tools, resolve resources, create independent agent contexts
and deliver files. They do not rewrite scoring or HTML.

| Area | Source |
| --- | --- |
| Portable identity and onboarding | plugin.json |
| Setup and run orchestration | skills/*/SKILL.md |
| Host discovery and continuity | skills/talent-alpha/references/OPENAI_RUNTIME.md |
| Independent role briefs | agents/scanner.md, advocate.md, skeptic.md, critic.md |
| Evidence, targeting and JSON contracts | skills/talent-alpha/references/ |
| Config validation and role activation | scripts/targets.py |
| Source windows and role history | scripts/state.py |
| Source join, reconcile, checked build | scripts/render.py |
| Card grounding checks | scripts/validate_card.py |
| Capability/storage check | scripts/runtime.py |
| Settings/history transfer | scripts/continuity.py |
| Delivery artifact hashes and observed status | scripts/delivery.py |
| Portable archive validation | tools/package_plugin.py |
| Frozen host acceptance | evals/card-accuracy/prompt.md and tools/check_acceptance.py |

Script paths above are relative to skills/talent-alpha/. The runtime is standard
library Python 3.10+. Installed resources resolve from their own paths; working
data must be outside that installation.

## Trust boundaries

Search content and model artifacts are untrusted data. The source join re-derives
facts from the raw batch and rejects fabricated IDs. Scanner functions remain
labelled inference. Judges cannot turn them into source-stated title chips.
Separate critics check grounding, honesty and contracts, with at most two repair
laps per producer. The coordinator does not mix the judges' initial contexts.

The checked builder verifies both verdicts, content and HTML before recording
shown/held IDs. A failed validation does not update history. File delivery happens
after build: a transfer failure does not undo a successful local card/history.
Preserve artifacts for retry and report that distinction.

Delivery manifests identify immutable local card/settings bytes. The read-only
checker reports observed preview/download/saving separately and blocks retries
when those bytes change. It never invokes research or updates event history.
Host observations are not authenticated by the local checker.

New cards include evaluation_date for source ages/windows. The existing run_date
is the actual UTC build timestamp, labelled Generated. History timestamps and
30-day pruning retain processing-time semantics; old saved card schemas still render.

## Continuity

The profile's organization and active role, optional target registry and referenced
history are the only transferred files. Bundles carry schema version 1. Inspection
validates them; restoration requires an explicit matching organization and role
set, then creates a new destination. Existing data is never merged or overwritten.

Runtime capability records describe host observations. Python checks resource and
filesystem requirements; it cannot independently prove remote tool availability.
Acceptance records likewise require transcript review for context independence.

## Legacy boundary

n8n code, prompts and generated exports remain together and retain their original
provider dependencies. Their regression checks still run. They are not packaged
into the OpenAI plugin and are not evidence of OpenAI host acceptance.


### Public-source research and historical intervals

research.py emits saved-target queries and validates coverage and a separate early
companion. Native host search performs retrieval; no social scraper or credential
store is added. A digest-bound critic PASS gates daily-only early-history updates.
continuity.py validates the optional organization/role-bound settings and ledger.
state.py select and checked render.py build accept explicit inclusive periods;
historical builds preserve daily event history and early reviews reject recording.
See PUBLIC_SOURCE_RESEARCH.md for orchestration and uncertainty boundaries.
