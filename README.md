# Talent Alpha for ChatGPT and Codex

![Version](https://img.shields.io/badge/version-2.1.0-blue)
[![CI](https://github.com/Joboftheslug/talent-alpha-openai/actions/workflows/ci.yml/badge.svg)](https://github.com/Joboftheslug/talent-alpha-openai/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**For recruiters and sourcers:** turn fresh company-level layoffs, closures and
funding distress into a ranked research card for the role you are hiring.

Version 2.1.0 also searches public/indexed **LinkedIn, X and Reddit employee posts**
and checks **layoffs.fyi**, using your saved hiring targets and employer priorities.
A separate untiered companion shows early developments, unverified reports and
access gaps. Every priority employer is checked across all three platforms;
role-led searches discover additional employers. Unresolved leads are watched for
30 days and repeated only when materially changed.

Each card gives you source links, why the signal matters, a suggested opener and
relevant details from your own offer. It identifies companies worth investigating.
It does not establish any individual's skills or availability, and nothing is sent
to candidates automatically.

![Illustrative Talent Alpha card using fictional companies.](assets/sample-card.png)

This community-maintained OpenAI edition lives at
[Joboftheslug/talent-alpha-openai](https://github.com/Joboftheslug/talent-alpha-openai).
It builds on [OnePromptMan's Talent Alpha](https://github.com/onepromptman/talent-alpha)
under the original MIT license. It is not an official OpenAI product.

## Get started

![Install in a supported ChatGPT or Codex environment, set up a hiring target, then run and review the card.](assets/quick-start.svg)

1. **Choose your environment.** Follow [installation for ChatGPT or Codex](docs/INSTALL.md).
   ChatGPT needs an environment that supports installed skill/plugin packages,
   Python files and independent agents. Codex can also use an extracted package
   through the explicit-path instructions. An ordinary chat without those tools
   cannot run the full workflow.
2. **Set up your role.** Ask: **"Set up Talent Alpha for my company and hiring role."**
   Confirm your role, location, target industries and actual offer.
3. **Run and review.** Ask: **"Run Talent Alpha for ENG-01."** Review the ranked card
   and its evidence before deciding where to research people.

Try **"Run the fictional Talent Alpha acceptance case"** before using a real role.
The package needs Python 3.10+, writable working storage, native search for live
research and independent agent contexts. It adds no API key or hosted service.
Missing capabilities are reported explicitly; setup can still save a role when
research tools are unavailable.

## Keep your settings

Use a stable working folder in Codex, separate from the installed package. In a
session-only environment, ask for a **settings/history bundle**, save it, and
provide it when continuing in another chat. A generated file or preview is not
proof of durable storage.

If delivery fails, ask **"Retry delivery of the last Talent Alpha card and settings."**
The workflow checks and reuses the original files without rerunning research or
changing history. Existing `talent-alpha` commands, `onepromptman-profile.md`, target
registries and history filenames remain compatible with the renamed repository.
Optional employer preferences and early-lead history live in
`talent-alpha-research-settings.json` and `talent-alpha-early-state.json` beside
your profile, and are included in validated continuity bundles when present.
They never belong in Git or the plugin package.

Ask for an explicit start/end period to rerun a historical report without changing
daily history. Ranked workforce events, early developments, unverified claims and
older background stay separate; sign-in/indexing gaps remain visible.

## What has been tested

Codex and an installed ChatGPT Work plugin passed fictional setup and research
fixtures, independent reviews, checked card generation, deduplication and settings
restore. ChatGPT also passed date checks, grounding pressure and delivery-only retry.
Independent critics caught and repaired unsupported wording in full-card drafts.

Live-news coverage, production role usefulness and scheduled runs remain unverified.
ChatGPT persistent upload encountered host authentication limits; its card preview
worked, but durable saving across chats remains unconfirmed. Earlier installed-host
workflow tests used 2.0.1. Version 2.1.0 passed fresh-context Codex fixture checks
and independent full-suite review; live source retrieval and ChatGPT 2.1.0 remain
unverified.
The GitHub update does not republish the shared plugin or activate a schedule.
See the dated [acceptance record](docs/ACCEPTANCE.md) for exact results and limits.

## How it works

Research → remove previously seen source IDs → shortlist → restore trusted source
facts → independent Advocate and Skeptic → separate critics → checked HTML card.

Sharp disagreements are held for human review. Each hiring target keeps its own
event history. [Read the workflow explanation](docs/how-it-works.md).

## Contribute

Propose changes through [GitHub Issues](https://github.com/Joboftheslug/talent-alpha-openai/issues)
and pull requests. The repository owner controls merges into `main`; automated
checks must pass. See [repository governance](docs/GOVERNANCE.md) and
[contributing](CONTRIBUTING.md) for the rules and developer setup.

Developers can build the portable ZIP with:

```text
python tools/package_plugin.py --out ../talent-alpha-openai.zip
```

Use a new output path outside the checkout. The runtime uses Python's standard
library. Development checks also use pytest, Ruff and Node for retained workflow
regression tests. [Architecture](docs/architecture.md) and [AGENTS.md](AGENTS.md)
describe the maintained sources.

## Legacy reference

The original Claude/n8n integrations are retained as historical source, with their
original provider dependencies. They are not the supported OpenAI installation and
are excluded from its package. See the [archived integration guide](https://github.com/Joboftheslug/talent-alpha-openai/blob/main/docs/setup.md)
and [legacy workflows](https://github.com/Joboftheslug/talent-alpha-openai/tree/main/n8n)
only when maintaining that separate route. Original credits and license remain.
