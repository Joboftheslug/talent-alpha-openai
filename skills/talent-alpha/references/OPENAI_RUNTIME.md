# OpenAI execution guide

Read this guide before setup or a run. It applies to Codex and ChatGPT with the required execution tools. Check the actual session, not the product name.

## Resolve resources and Python

The loaded run skill lives at <plugin-root>/skills/talent-alpha/SKILL.md; the setup skill is at <plugin-root>/skills/talent-alpha-setup/SKILL.md. Resolve <plugin-root> from the path supplied by the host. For a cloud skill resource, use the host's skill-reading/materialization tools to obtain the packaged resources before executing scripts. If the resource bundle cannot be read or materialized, report BLOCKED.

All <...> values below are placeholders to replace with observed absolute paths. Do not pass them literally. Do not assume a plugin environment variable exists. Agent briefs are ordinary files under <plugin-root>/agents/, loaded explicitly.

Use the host's bundled-runtime discovery tool when available. In Codex desktop, discover the workspace dependencies and use its Python executable. Otherwise try python3, python, then py -3. Check for Python 3.10+. Do not claim Python is missing merely because PATH discovery failed.

Run commands as an argument list when the host supports it. Quote paths for the actual shell. On PowerShell, use & followed by the quoted executable path; never paste Bash backslash line continuations into PowerShell.

## Check the actual host

Choose a writable <workspace> outside <plugin-root>. Reuse the user's existing working folder only when its organization and role match. Inspect existing settings before creating new ones.

Inspect the exposed tools and write a capabilities JSON file in a task temporary location:

    {"host":"actual client and version if exposed","web_search":true,"independent_agents":true,"persistence":"session","model_ids":[]}

Use observed booleans. Web search means a working search tool, not merely URL fetch. independent_agents means separate fresh contexts can actually be created. persistence is durable only for a known stable working folder; otherwise session. List model IDs only when exposed. This records host observations; the Python checker cannot authenticate them.

Run:

    <python> "<plugin-root>/skills/talent-alpha/scripts/runtime.py" check --work-dir "<workspace>" --capabilities "<capabilities.json>" --mode setup

Use --mode live for live research and --mode fixture only for the explicit frozen acceptance case. Setup can save confirmed settings without search or agents; live_scan_ready will be false. A blocked local requirement stops file operations. A blocked live requirement is not a successful scan with no results.

## Fresh agent contexts

The workflow explicitly requires separate agents. Discover the actual delegation API. In Codex with collaboration.spawn_agent, use a fresh task and fork_turns="none". Pass the absolute brief path, shared-core and schema paths, <plugin-root>, <python>, the exact input paths, output path and a self-contained task. Do not use nonexistent named agent types. Do not inherit the coordinator's conversation, which may include other verdicts.

Use the configured model unless the user has requested another permitted model. Do not carry vendor model aliases from the original implementation into OpenAI calls. Independent contexts are mandatory; different model families are not. Record exposed model identifiers without guessing.

For both judges, supply the same trusted data and role/profile facts. Pass neither the other judge's file path nor its findings. Run both in parallel if available; otherwise use distinct fresh contexts sequentially. Keep role outputs separate. A shared filesystem does not establish enforced access isolation, so briefs restrict reading to supplied inputs and require a narrow output manifest.

Critics receive the one verdict under review, its producer brief, trusted inputs and rubric. Critics return PASS or RETURNED with findings; they do not edit files. Route findings to the owning producer, using at most two repairs. Use the available follow-up/resume tool rather than recreating successful agents. Do not send another judge's output during repair.

## Persistence and delivery

Read DELIVERY.md in this directory for artifact hashes, observed delivery status
and retries. A local file, a working preview and confirmed saved settings are
separate outcomes. Missing file-service authentication does not invalidate a
checked card, and it must not trigger another research run.

Keep profiles, targets, state and output outside the installed package and out of Git. Never overlap jobs using the same paths. For multiple roles, save the active profile bytes before switching, process roles sequentially, and restore those bytes in a finally/cleanup step, including when a later role fails.

A stable Codex working folder can be reused. ChatGPT files are not assumed to persist across chats. For session storage, export settings and history after setup and after a checked run:

    <python> "<plugin-root>/skills/talent-alpha/scripts/continuity.py" export --work-dir "<workspace>" --out "<new settings-and-history.json>"

The file is private user data. Deliver it via the host's file/download mechanism. To restore, inspect before writing:

    <python> "<plugin-root>/skills/talent-alpha/scripts/continuity.py" inspect --bundle "<settings-and-history.json>"

Show its organization and roles, confirm the intended target, then restore into a NEW folder with --organization and one --role for each listed ID:

    <python> "<plugin-root>/skills/talent-alpha/scripts/continuity.py" restore --bundle "<settings-and-history.json>" --work-dir "<new workspace>" --organization "<confirmed organization>" --role "<confirmed ID>"

The tool rejects mismatched identity, extra files, escaping paths, invalid state and existing destinations. Paths to state outside a working folder cannot be transferred; explain that limitation rather than reading unrelated files. Export is explicit manual continuity, not automatic cross-chat storage.

Provide a real link or preview to the checked HTML plus an inline summary. If delivery fails after the local build, preserve the card and history, report the delivery failure and retry that artifact. Do not mark another research run successful to conceal failed delivery.

## Evaluation and processing dates

RUN_DATE / --as-of controls event ages and source windows. New cards expose it as
evaluation_date and display it in "ages as of". The header labelled Generated
uses the actual UTC build time (the legacy run_date field). History first_seen_at,
last_run_at and 30-day pruning also use actual processing time. A historical
fixture is not a frozen host clock. Record build_started_at and build_finished_at
from the actual UTC clock immediately around the checked build for acceptance.


## Public-source research resources

The package includes scripts/research.py and references/PUBLIC_SOURCE_RESEARCH.md.
Use actual native web/search tools for its plan; it does not provide authenticated
LinkedIn/X/Reddit access. Record indexing, sign-in and dynamic-table limits. Never
claim complete source access from a successful query or a runtime READY flag.
Private research settings and early history live alongside the saved profile,
are optional validated continuity files, and remain outside the installed package.
A fresh read-only companion critic is required even for no-ranked-event runs.
Explicit historical reviews and builds never update daily ledgers.
