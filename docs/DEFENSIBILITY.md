# What you can defend in an interview

## The central claim

“I built a local, evidence-backed incident investigation workspace with optional AI reasoning. It gathers scoped runtime evidence and applicable runbooks, preserves references and makes incomplete evidence explicit. Its strongest established results are durable workflow behavior and retrieval/cache measurements. I do not claim that an agent beats a well-provided LLM or an experienced engineer.”

## Evidence completeness decision

The successful v7 demo stopped at caller logs. Prospective v8 adds a deterministic gate that follows structured failing dependency edges within the reviewed scope, capped at two services and the existing job budgets. It records unavailable and uncollected evidence explicitly. These are policy-selected reads, not proof of agent reasoning or superior diagnosis. Scripted-model integration tests verify the control flow; v8 has not received a new hosted-model qualification.

## Evidence map

| Claim | Inspectable implementation/check | Limit |
| --- | --- | --- |
| Duplicate admission is controlled | repository.py; tests/test_admission.py, test_postgres.py | Matching idempotency identity is required; not exactly-once external execution. |
| Interrupted/stale workers cannot overwrite a new owner | repository.py and agent/lease.py; test_worker.py, test_agent.py, test_postgres.py | Reads can repeat. Leases/fencing do not protect unrelated external systems. |
| Model starts are bounded and ambiguous outcomes stop | agent/workflow.py; test_agent.py, test_gemini.py; new test_value_comparison.py | Local reservation is not an account billing limit. Provider can fail. |
| Logs/runbooks remain distinct and scoped | snapshots.py, knowledge/store.py, agent/tools.py; test_snapshots.py, test_knowledge_postgres.py, test_agent_security.py | Scope is not authentication or a tenant isolation guarantee. |
| The local RAG path works | connected REVIEW_WORKSPACE.md smoke; verification/interview-readiness-measurements.json | Twelve authored questions do not establish general quality or hybrid superiority. |
| Caching avoids repeated work | knowledge/cache.py; test_cache.py, test_cache_postgres.py; two source-backed latency measurements | Unique queries became slower; cache stays optional and off. |
| Missing dependency evidence is explicit | CASE_STUDY.md; verification/evidence-access-v1.json; test_evidence_access.py | Unavailable is not healthy. The deterministic acquisition baseline is not an LLM agent. |
| Reports have owned references and narrow consistency checks | agent/contracts.py; test_report_grounding.py | Valid references do not prove all written claims or root cause. |
| Exports reconcile separate database/object state | artifacts.py, uploader.py; test_artifacts.py, test_s3_contract.py | Current review exports are local; historical private S3 qualification is separate. |
| Public-source/privacy boundaries were considered | SECURITY.md; test_release_security.py, test_sharing_exports.py | Self-review, unauthenticated loopback app, pattern redaction and original-evidence limits remain. |

Paths in the implementation column are under backend/investigator unless stated otherwise. Tests prove the specified behaviors, not an independent security or product certification.

## Answer the difficult questions

**Why not just use a coding assistant?** A coding assistant is often better for implementation bugs. This workspace connects incident-specific time/service evidence and operational guidance, preserving acquisition/provenance and recovery. If a coding assistant is given the same tools and workflow, it can do similar work. The application is that controlled integration, not a novel general reasoning model.

**Why use an LLM at all?** Natural-language symptoms and guidance interpretation can benefit from a model, but current tiny demo dependency following also works deterministically. Agent mode is optional and is not promoted as universally better. Compare it with eager and deterministic baselines before claiming an advantage.

**What improved?** Historical exact-repeat retrieval median fell 81.7% in the original forty-request local study; the separate reproduction fell 75.0%. Unique-query medians became worse in both. These are separate runs, retrieval-only, not whole-incident resolution or diagnosis quality. State which result you use and keep its workload caveat.

**Did you get 90% diagnosis quality?** No. The small internal retrieval study has section recall/MRR; it is not diagnosis quality. Mixed held-out metrics prevented experimental ranking promotion. The new generation comparison stopped at its first HTTP 503, so it has no winner.

**Why is a complete job not always a successful AI report?** The job may finish with an explicit inconclusive provider-error fallback. Check mode, termination_reason and usage. The new comparison and audit distinguish that from report_completed.

**Where did a simple method win?** In the offline failure capture, deterministic dependency following acquired the same two corroborated error pairs as eager collection with two log reads rather than three. That is useful baseline evidence, not an agent win. It motivates simplicity for small explicit topologies.

**What would you do next with more time?** Stable-provider comparison under a new frozen cap, semantic review by another developer, an independent application's complete incident window and a timed operator task. Only then decide whether further agents, reranking or extra infrastructure earn their cost.

## Interview demonstration

1. Open the isolated dashboard and a known evidence-only RAG investigation. State the mode before discussing its output.
2. Show application revision, service/time coverage, original saved records and immutable retrieved guidance.
3. Walk through CASE_STUDY.md's caller, eager and deterministic results. Explain what a missing dependency source prevents you from claiming.
4. Show one durability test and the event/checkpoint sequence in ARCHITECTURE.md.
5. Show sharing review/checksum/local archive and distinguish it from the historical S3 check.
6. Show one favorable AND one unfavorable measured tradeoff. Finish with the failed model comparison and what evidence is still missing.

Use the previous actual-model smoke only as a historical two-call example. Do not present a scripted test, saved screenshot or evidence-only report as a new live AI result. No need to purchase a model merely to increase the number of technologies on the resume.

## Resume wording

“Built a local incident-investigation workspace using FastAPI, PostgreSQL/pgvector and a bounded LangGraph agent, with scoped log/runbook tools, lease-fenced jobs and evidence-linked reports.”

“Implemented optional Redis retrieval caching; measured repeated-query p50 of 9.245 to 1.694 ms in forty sequential local requests per mode, while documenting higher unique-query latency.”

“Implemented leased report exports with SHA-256 checks and interrupted-upload reconciliation; qualified a synthetic private-S3 round trip and preserved local/cloud backend identity.”

Do not add claims of independent user adoption, comparative agent superiority or a completed diagnosis evaluation. The code and explicit negative results are part of the engineering story.
