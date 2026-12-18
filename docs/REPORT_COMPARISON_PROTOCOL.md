# Prospective structured-report comparison

Status: the report-only executor and no-call simulation are implemented locally. Hosted execution still needs a separately frozen plan and a new explicit eight-start approval; this document does not grant that approval. The old native-tool comparison plans do not apply to the changed report-only workflow. Do not run them or overwrite their failures. Use scripts/report_comparison.py with its source lock and explicit hosted budget.

## Questions and methods

Measure whether supplied runbooks change the usefulness of reports, and whether bounded dependency evidence adds value beyond caller logs plus runbooks. All arms use the same qualified report-only model, prompt, JSON schema, local checks, output budget, application configuration, incident wording and replay window. No arm has native model tools. Do not infer a tool-agent benefit from this experiment.

| Arm | Caller logs | Identical frozen caller runbooks | Additional logs |
| --- | --- | --- | --- |
| caller_logs | Yes | No | None; policy must be disabled by the executor |
| caller_rag | Yes | Yes | None; policy must be disabled by the executor |
| bounded_rag | Yes | Yes | At most two structured failing direct dependencies |
| eager_rag | Yes | Yes | All reviewed permitted services, with acquisition counted |

The production EvidenceReporter defaults to its bounded collection policy. A comparison-only constructor setting can disable it, is persisted in the checkpoint, and stops on resume mismatch. Simply supplying fewer initial rows would silently contaminate caller-only baselines with downstream policy reads. The executor uses and tests this isolated control for caller-only and eager arms. Never change the production default merely to manufacture a weaker baseline.

## Freeze before calls

Use only the two already-seen development capture IDs 129a2744bd47467ab2ca1f7df457a860 and a2783e843d9b4864a9f9f913a1466de2. Verify capture-lock digests. Do not open or consume reserved case contents or fault labels. These controlled, correlated development cases cannot establish generalization.

Freeze the exact backend/executor/protocol hashes, report workflow and prompt hash, JSON schema, review/security versions, model identifier, configuration revision, captured window, embedding lock and corpus revision. Retrieve once using the neutral query checkout errors dependency troubleshooting on baseline, then freeze the same nonempty guidance bundle for all RAG arms. No outcome-driven passage selection or reranking. If source/corpus changes, invalidate preparation and create a new directory before any execution.

Eight planned episodes: four methods across two cases. Proposed ceiling, subject to NEW approval: eight provider starts, one per episode; 32,000 serialized input bytes and 2,048 requested output tokens per start; 256,000 aggregate input bytes; stop before the next request at 80,000 reported tokens. No truncation to hide a budget overrun: retain an unattempted budget stop. At least 60 seconds between requests, outside each episode's 120-second work window. Recheck ownership and remaining time before reservation and sending. This is not an account-level billing cap.

The executor must exclusively reserve every episode/start before sending, persist returned usage or unknown outcome, and stop the whole batch on its first provider, quota, transport, unknown-outcome, malformed-output or rejected-report error. No repair, retry, resume of stopped model phases, model switch, paid fallback or billing upgrade. Preserve all eight intended rows, including failures and unattempted episodes. Separate approval for a qualification is not approval for this matrix.

## Record and review

Record successful report completion independently from job completion. Include initial reads, policy reads, model starts, request bytes, returned model version, known input/output/reasoning tokens, unknown usage, source availability/omissions and wall time. Separate evidence acquisition, retrieval, provider time and intentional quota pacing. Do not compare retrieval-only cache milliseconds with an end-to-end generation duration.

A disclosed reviewer checks every observation and hypothesis against its own citations, recording supported, partially supported, unsupported or not assessable with a reason. Also review summary overstatement, failure boundary versus underlying trigger, helpful suggested checks and treatment of missing evidence. Mechanical checks are a separate column. Mask arm identifiers where practical and disclose that evidence and writing style can reveal the arm. Assistant self-review is not independent review.

Report per-case paired differences and all failures before any aggregate. Two already-seen cases are a pilot, not a statistical claim of superiority; no target improvement is promised. Keep ranking/prompt unchanged after seeing results. Independent usefulness and generalization require new representative data and another frozen protocol.

## What can be done now

Local citation regressions and saved-report review are executable with no hosted calls; see REPORT_QUALITY.md. The executor is now locally tested. Freeze after final local verification, simulate with no provider, then request fresh approval before using --execute. Keep hosted analysis disabled while the current single-request allowance is consumed. Preserve earlier source/result metadata and negative findings.

## Commands

```powershell
python scripts/report_comparison.py
python scripts/report_comparison.py --freeze --output work/report-comparison-v1/plan
python scripts/report_comparison.py --simulate work/report-comparison-v1/plan/plan.json --output work/report-comparison-v1/simulation
```

Default and simulation have zero hosted starts. Freeze performs only one local retrieval request and reads the two selected development captures. The hosted command additionally requires --execute, --approved-starts 8, --confirm-free-tier and an ignored credentials file. Its plan directory receives an exclusive execution owner before any call, so the same plan cannot be rerun into another directory. Do not remove that owner or overwrite stopped outputs. No current dashboard model is enabled by this runner.

The replay executor uses isolated SQLite with captured evidence and the production EvidenceReporter, not the live PostgreSQL dashboard queue. Real PostgreSQL/Redis checks and dashboard acceptance remain separate integration evidence. Retrieval is frozen once for fairness; episode time does not measure a fresh retrieval request. Code emits masked field-review packets with no prefilled semantic grades, and retains all failed/unattempted rows. Assistant self-review must be labelled as such.
