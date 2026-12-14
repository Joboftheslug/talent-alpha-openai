# SOURCING MATRIX: TALENT ALPHA

What each category pulls, how, and what it is allowed to claim. Add a new
ranked-event category by documenting its fetch/normalize step and provenance.
Ranked events use EVENT_PIPELINE_SCHEMA.md; early/employee leads use the separate
PUBLIC_SOURCE_RESEARCH.md contract and must never be forced into a layoff event.

## Category 1 of N: WARN Act layoffs and closures

**Retrieval, legacy n8n reference (excluded from the OpenAI package).** `HTTP Request` (header auth) against
`https://warnfirehose.com/api/records` with `date_from` set to 3 days back and
`limit=100`. Requires a free API key (header `X-API-Key`; get one at
warnfirehose.com/account, 25 calls/day).

**Retrieval, in-session.** This plugin ships no authenticated WARN connector.
Do not assume that a page-fetching tool supplies authenticated API access.
A credential-bearing integration requires separate setup and testing.
This plugin uses `native web search`: search for recent
WARN Act notices in the target industries and states, e.g. "WARN Act notice
filed layoff <industry> <state>" over roughly the last 3 days. This is a real
tradeoff, not a silent downgrade: state it plainly to the user during setup
(see `talent-alpha-setup`'s tools step) and note it again in the README.

**Provenance tier, per path.** The n8n path (official API, header-authenticated)
is **Filed**: highest confidence, an official state filing, always dated,
always employer-attributed. The in-session native web search path defaults to
**Reported**: news coverage of a filing is not the filing itself. Upgrade a
native web search result to Filed only when the result page IS the government notice
or the state labor department's own filing list, never from news coverage
alone, and never upgrade retroactively just because a story cites a filing
number.

**Normalize.** Company name, city/state, layoff vs. closure classification, and
employees-affected count come straight off the record (n8n) or the search
result (in-session, extracted by the scanner agent from title/snippet). Drop
any row missing a company name, and drop obvious PDF-artifact rows (a company
field that is actually a filename). Assign `event_id = "warn-" + <record id>`
(n8n) or `event_id = "warn-" + sha256(url.encode('utf-8')).hexdigest()` (in-session, same full-string hash
as the funding-distress category) so re-runs recognize the same event.

## Category 2 of N: funding distress

**Retrieval, in-session.** `native web search` for companies (scope the query to your
target industries; the default profile targets hard-tech/hardware, not general
SaaS) facing layoffs tied to a down round, missed earnings, or restructuring,
reported in roughly the last 7 days. Prefer named single-company stories over
industry roundups or tracker pages.

**Retrieval, legacy n8n reference (excluded from the OpenAI package).** The bundled workflow uses a Perplexity Search node with a
domain filter (cnbc.com, bloomberg.com, reuters.com, techcrunch.com,
crunchbase.com) and a 7-day recency filter. This costs a paid Perplexity key.
**In-session, native web search covers the same need with no paid key.** See
`references/EVENT_PIPELINE_SCHEMA.md` §4 for the exact query shape. This is a
real cost reduction versus the n8n path, not a degraded substitute; note it to
the user during setup.

**Normalize.** Title, URL, and a snippet come off the search result. Compute
`event_id = "fund-" + sha256(url.encode('utf-8')).hexdigest()` (a full deterministic hash of the whole URL
string, never a truncated prefix, so two articles sharing a domain never
collide). Drop any result missing a title, URL, or a snippet under 40
characters (too thin to score).

**Provenance tier.** Reported. Single-source until a second search corroborates
it. Never let a Reported item's `why` read as confidently as a Filed one.

## Trust boundary (enforced in `scripts/render.py`, not by the agents)

An agent's output is only ever a shortlist or a verdict; it is never treated as
a source of truth for company facts. The Python join drops scanner IDs absent
from the raw batch; a nonempty shortlist with no trusted matches fails. The
n8n join fails immediately on an unknown scanner ID. Both paths require each
judge to cover every trusted candidate exactly once; unknown, duplicate or
missing verdict IDs fail before a card is delivered. These checks are enforced
in code because a model can invent a plausible-looking ID.

## Freshness

Every age counts whole calendar days from `published_at` (UTC date) to the
run date, `RUN_DATE` (`--as-of`, default today in UTC; a frozen fixture run
pins the fixture's own date). The source window is a hard cutoff at dedupe:
`state.py dedupe` drops, counts and names any event older than 3 days (WARN
layoffs and shutdowns) or 7 days (funding distress) on the run date, because a
web search returns older articles the n8n feeds would never fetch. Inside the
window, freshness is a **sort tiebreak and a display label**, not a tier
penalty. An event's `event_age_label` (`today`, `1d ago`, `Nd ago`) is
computed at reconcile time; an event older than its window (one that skipped
dedupe) is labelled `Nd ago, outside the Nd window`. A Skeptic may still cite
genuine staleness as a reason to drop a tier; that is a judgment call on the
specific candidate, not an automatic rule.

## Layoffs.fyi discovery

Check https://layoffs.fyi/ on every research run against the saved functions,
industries and locations. Follow matching entries to original company statements,
filings or credible reporting. A tracker row, its date and employee count are
discovery leads; they do not establish affected teams or upgrade provenance.
Deduplicate tracker, news and social coverage of the same event. If its dynamic
table cannot be read, record inaccessible/partial coverage explicitly.

## Public employee posts and early developments

Execute the setup-driven plan in PUBLIC_SOURCE_RESEARCH.md on LinkedIn, X
(including twitter.com) and Reddit. Search every active priority employer on
each platform and discover additional employers through role/function searches.
Public/indexed access only: no-result and could-not-check are different outcomes.

Employee self-reports, anonymous/secondhand posts, acquisition uncertainty and
undated leads remain in a separate untiered companion and verification queue.
Reposts do not corroborate. Do not equate acquisition with redundancies, anxiety
or availability. Record source links, affected functions/location, evidence status
and separate event/publication/observation dates. Only independently supported
workforce events meeting the original contract may proceed to ranked scoring.

## Explicit historical intervals

Use state.py select --start --end and checked build --period-start --period-end
for inclusive user-specified intervals. Preserve the selector audit, ignore daily
dedupe and retain daily history unchanged. Historical labels refer to period end.
Publication dates alone cannot make an older development a current workforce
event; retain old context separately and document new dated evidence explicitly.
