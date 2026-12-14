# Acceptance status

Version 2.1.0 adds public-source planning, early-lead memory and historical periods.
Earlier host results remain version-specific. Claim support only for the
checks actually completed in the named host. A deterministic demo and a package
validation are not end-to-end host acceptance.

| Check | Status |
| --- | --- |
| 2.1.0 independent frozen-source review | PASS: 342 tests, 1 Windows symlink-permission skip; Node tests ran; lint/format, workflow drift and dependency audit passed; 31 additional independent adversarial/compatibility cases passed |
| 2.1.0 fresh Codex functional fixtures | PASS: 11 fresh contexts, checked ranked build, early-only critic/record, historical state preservation, grounding pressure and byte-identical continuity restore; actual delivery PARTIAL |
| Original engine baseline | PASS: 181 tests before changes |
| 2.0.2 identity/distribution checks | PASS locally: 238 tests, 1 Windows symlink-permission skip; stable IDs and legacy-guide exclusion checked; lint, formatting, legacy export consistency and dependency audit pass |
| 2.0.1 regression suite | PASS: 237 tests, 1 Windows symlink-permission skip; Ruff, legacy exports and dependency audit pass |
| Codex fictional setup and capability degradation | PASS: saved/validated role, continuity export/inspect; live blocked when tools absent |
| Portable archive extracted into a path containing spaces | PASS: deterministic demo and capability discovery |
| Codex fresh-agent fictional pipeline | PASS: five fresh contexts, both critics PASS, checked build and repeat dedupe passed; see docs/verification/2026-12-02-openai.md |
| ChatGPT 2.0.0 installed-host fixture and setup | PASS: actual independent agents, checked card preview, repeat dedupe and export/restore; date and delivery limits recorded in docs/verification/2026-12-02-chatgpt.md |
| ChatGPT 2.0.1 installed-host follow-up | PASS: 11 fresh contexts, checked card/date verification, setup, exact restore, grounding pressure and unchanged-file delivery retry; persistent upload blocked, durable saving unconfirmed; see docs/verification/2026-12-02-chatgpt.md |
| Live-news research and production role targeting | UNVERIFIED: frozen examples do not test current source retrieval |
| Scheduled cross-session runs and delivery | UNVERIFIED: outside this on-demand port |
| Legacy n8n account/provider migration | NOT PART OF THIS PORT; exports retained with regression checks |

## Reproduce

Use evals/card-accuracy/prompt.md with a new workspace and the packaged resources.
Retain actual tool observations: host, model IDs when exposed, fresh context IDs,
critic reports/repair counts, checked-build result, output paths, repeated dedupe
and restored-state behavior. Do not copy the prepared demo verdicts into this run.

tools/check_acceptance.py checks observed-record consistency and the real output
artifacts. It reruns card grounding, HTML verification and dedupe, but cannot prove
the authenticity of the supplied host transcript. A reviewer checks that fresh
contexts actually ran and that offline tests made no network calls.

Version 2.0.1 also verifies evaluation_date, event ages and windows, Generated
header and actual UTC history timestamps against recorded build bounds. Normal
30-day history pruning uses processing time. The fixture does not freeze that clock.
Delivery has its own manifest/report: DELIVERED does not imply settings_saved.

For each future host run, test missing search, missing independent contexts,
unavailable Python/resources, unwritable storage, two separate roles, restore
conflicts and failed delivery. Confirm previously active role restoration after
an all-targets error. Record PASS/FAIL/BLOCKED and skipped work explicitly.

Real-news acceptance must separately check source coverage, dates, role fit and
honest empty/failure behavior before relying on results.


## 2026-12-14: public-source research and explicit intervals

A new reviewer started with no implementation conversation or earlier test reports.
It inspected the agreed specification and final change, independently ran every
repository check, and added adversarial cases. Its initial findings were reproduced
as failing tests and repaired before approval. Final review: PASS, no remaining
actionable findings. All 117 reviewed source/intended file hashes were unchanged
during the final gate. Only the observed verification record, README and plan status were updated
afterwards; production code stayed frozen.

Windows Python 3.12.16 and Node 24.24.0: 342 pytest passes, one OS-disallowed symlink
creation skip, no Node skips. Ruff lint/format, n8n export consistency, pip-audit
(no known vulnerabilities) and whitespace checks passed. The audit used an owned
cache because the default Windows cache folder was not writable. Thirty-one
independent adversarial/compatibility cases passed, including old-version replay,
URL aliases, role-link preservation, 30-day expiry, historical output protection
and older ledgers without version memory. Required Linux Python 3.10/3.11/3.14
results are recorded in [PR #3 checks](https://github.com/Joboftheslug/talent-alpha-openai/pull/3/checks);
merge requires all three, with repository protections unchanged.

The fresh host coordinator used only fictional offline fixtures and an extracted
package path containing spaces. It spawned 11 contexts with fork_turns=none:
scanner, advocate, skeptic, their two critics, an early-only critic and its final
replacement, plus two grounding-pressure judges and their two critics. Both ranked
critics and the final early-only critic returned PASS with zero repairs. No exact
model identifiers were exposed; none were guessed. Input isolation was enforced
by briefs, not an OS boundary. These are observed execution records, not attestation.

The ranked fixture built five shown / zero held, pruned one stale history record,
and returned zero on repeat dedupe. Runtime fixture check and check_acceptance.py
passed. The final early-only fixture planned ten checks: both priority employers
on all three social platforms, broader discovery and layoffs.fyi. Two synthetic
results, six no-result and two inaccessible observations remained visibly partial.
An anonymous undated report remained in the verification queue; an official dated
acquisition remained untiered without implying redundancies or availability.
A genuine fresh critic PASS allowed record. Tampered approval and historical
record attempts failed. Repeated and renamed/tracking-URL variants did not re-report.

Historical ranked builds and early reviews preserved daily history. Ordinary and
research settings/history restored byte-for-byte. The final early-review digest
was 3d84605ebed6535a89a68c9a6795247f43187e0877ad13e05506d9001ba04f8b.
The frozen research.py SHA256 was
6c6a9344210fd968159141b21ae648eef983a9bea8da651da9b351bd6bbcfdb2.

Actual delivery remains PARTIAL: the child-chat preview request was queued, local
files were retained, and durable saving was unconfirmed. A separately labelled
synthetic failed-transfer/retry test passed with unchanged files; it is not a real
transfer claim. Live platform retrieval, production recruiting usefulness, ChatGPT
2.1.0, cross-session schedules and shared-plugin publication were not tested or
activated by this repository change. No private organization setup or reports are
included in the repository or package.
