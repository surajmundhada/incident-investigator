# Understand and defend Incident Investigator

## Current interview boundary

Current source uses evidence-report-v2. The saved actual structured report is v1 (one request, 4,538 reported tokens), with known citation gaps preserved. V2 adds local hints and a revised prompt; its eight-episode controlled replay comparison completed with known citation/semantic limits. It is not a new dashboard run or independent quality qualification. Do not claim better diagnosis from the added unit tests. PROJECT_WALKTHROUGH.md is the current full application explanation; REPORT_QUALITY.md explains the latest change.

## Start with the problem

A developer sees checkout failures. The useful questions are: what failed, which dependency was involved, what evidence supports that conclusion, and what is still unknown? Logs and runbooks live in different places. An LLM given a short symptom alone can invent an explanation. This application gathers a bounded evidence set, retrieves applicable operational guidance and optionally asks a model for one structured report after bounded code-owned evidence collection. The old tool-choosing graph is experimental.

The audience is a developer or on-call engineer for a small service application. Register its services/dependencies, supply time-bounded captured JSONL logs and publish reviewed Markdown guidance. The built-in shopping simulation demonstrates live HTTP failures; it is not a real payment platform. The application is local, unauthenticated and loopback-only. S3 is an optional real storage integration, not AWS application hosting.

## Your 45-second introduction

“I built an evidence-first incident investigation workspace. It combines PostgreSQL-backed durable jobs, scoped hybrid runbook retrieval, bounded dependency collection and optional one-request AI reporting. The earlier LangGraph tool agent remains experimental. Reports preserve the evidence and citation identities used during investigation. I focused on duplicate admission, interrupted workers, stale writes, unavailable sources, cache outages and interrupted artifact uploads. I evaluated retrieval and cache tradeoffs separately from model output. I also kept failed AI evaluations visible rather than claiming a completed diagnosis benchmark.”

## Walk through one incident

1. Register an application: reviewed service topology, environment and release receive a configuration revision. This is application scope, not user authentication or tenant security.
2. Upload a capture with declared time/service coverage, or use the fixed live adapter. Missing coverage is recorded explicitly. Recognized patterns are redacted on new snapshot storage, but original/legacy incident evidence and exports may still contain sensitive content.
3. Submit a service, symptom and interval. The API validates scope and idempotency. One database transaction inserts the incident and pending job. Replaying a matching key returns the same admission; changing its payload is a conflict. Pending/rolling workspace limits are coordinated in PostgreSQL.
4. A worker claims a job with a lease and fencing token. It gathers initial scoped logs and runbook guidance. Evidence and progress events are saved. Long work renews ownership; every advancing write still checks token and expiry.
5. The default evidence-report workflow follows at most two structured failing direct dependencies, then saves cited observations, source states, a chronological timeline and guidance links without a generative-model call. Optional structured AI receives that bounded context once and has no native tools. Provider errors retain the code-generated report. The experimental native graph is a separate mode.
6. The read-only tool layer supports logs, scoped runbooks and declared dependencies; default automatic collection uses only reviewed direct edges. The model cannot run shell commands, change infrastructure or perform remediation. Repeated actions and call/tool/time/byte/token budgets stop the loop.
7. A final model draft must satisfy the schema and reference investigation-owned records/passages. Additional checks reject certain inconsistent HTTP/service claims. These checks do not prove full natural-language entailment or a true underlying cause.
8. PostgreSQL saves the terminal report and events. SSE replays saved progress, with frontend polling fallback. A complete job may contain an inconclusive provider-error fallback; always inspect termination and usage.
9. An explicit export creates immutable bytes and a checksum. The uploader leases work, writes to local storage or private S3 and reconciles ambiguous interruptions. A sharing copy uses a reviewed omission policy and preserves the original report.

## The exact RAG pipeline

**Ingestion:** reviewed Markdown plus application/service/environment/release metadata is validated and split at headings. Chunks preserve source lines/whitespace, target at most 180 embedding tokens and use bounded overlap. A checksum-locked local all-MiniLM-L6-v2 encoder runs on CPU through FastEmbed/ONNX, producing 384-dimensional vectors. PostgreSQL stores passage text, metadata, vectors and weighted English full-text indexes. A complete immutable corpus revision is published before its active pointer changes atomically. An investigation pins its revision/profile so later publications do not silently change its citations.

**Retrieval:** validate the query and applicability, resolve the authoritative revision/model identity in PostgreSQL, and optionally check Redis. On a miss, encode the query locally. Run filtered full-text search and exact cosine pgvector search, each bounded to twenty candidates. Baseline full-text uses plainto_tsquery/ts_rank_cd, not BM25; multiple terms act as AND terms. Semantic distance has a heuristic cutoff, not calibrated confidence. Reciprocal rank fusion uses k=60; the final context has at most six passages and 1,200 tokens. Return passage IDs, revision, checksums, line metadata and citation URLs.

**Generation:** runbook passages are operational advice, not observations proving this incident happened. Actual observations come from saved log evidence. The default pipeline retrieves guidance before optional report generation. Its report-only model cannot request further tools. The experimental agent can ask a further scoped read-only question. Both must cite saved identities. It does not gain general internet or arbitrary repository access.

**Why not embed every log?** Current incident logs already have an exact service/time/request scope and coverage contract. Typed reads preserve their record positions and support references. Runbooks benefit from natural-language semantic search. Embedding every log line would add ingestion, retention and scope complexity without demonstrated need here.

## Why these technologies

| Decision | Reason and alternative |
| --- | --- |
| FastAPI/Python | Typed validation plus the same language as retrieval/model tooling. FastAPI does not automatically make the workflow asynchronous or secure. |
| PostgreSQL plus pgvector | Transactions own jobs, idempotency, relationships and evidence; vectors sit beside applicability metadata. A dedicated vector service adds another consistency boundary before this small corpus needs one. |
| Exact vector search | The reference corpus is tiny. Exact filtered search avoids approximate-index recall/parameter tradeoffs; reconsider only after size and latency measurements. |
| Redis optional, off by default | Disposable exact-repeat embedding/result caches can avoid computation. Unique queries can become slower. PostgreSQL is checked even on a hit; Redis failure falls back. |
| One bounded LangGraph agent | An inspectable plan/action loop with application-owned durable checkpoints. Multiple agents add coordination and provider cost without demonstrated benefit. |
| PostgreSQL jobs instead of a broker | Admission/job state commits together. A broker would require handling queue/database dual writes. Revisit for measured scheduling/throughput needs. |
| S3 for exported objects | Immutable byte objects suit object storage; queryable lifecycle metadata stays in PostgreSQL. Local objects allow cloud-free review. |
| Docker Compose | Reproducible local services and separate review/test projects fit one 16 GB development machine. Kubernetes is deferred. |
| React/shared dashboard components | Shared tokens, tables, state components and a collapsing shell maintain consistent presentation across all views. |
| MCP adapter | Read-only interoperability with compatible local clients; it is not a separate reasoning engine. |

## Recovery questions interviewers ask

**Why at-least-once?** A worker may die after a read but before committing. The read can repeat. Idempotent admission and lease-fenced writes protect durable state; they do not magically make external execution exactly once.

**Why is a lease insufficient?** An old worker can wake after expiry. A new owner has a different token, so the old worker's state writes are rejected even if its process is alive.

**What if a model request times out?** A start is durably reserved before sending. Unknown outcomes stop rather than blindly spending again. There is no automatic provider retry or paid fallback.

**How do Redis keys avoid stale/wrong guidance?** Scope includes application, service, environment/release, revision, model/profile and query parameters. Cached envelopes are validated, while PostgreSQL remains authoritative. Cache data can be discarded.

**Why reconciliation for S3?** PostgreSQL and S3 do not share a transaction. A process can die after upload but before recording success. Stable identity, checksum/metadata checks, leases and reconciliation resolve the state. Migration 0008 changed uniqueness to backend plus key because local and S3 copies may legitimately share a key.

**How are injections handled?** Logs/runbooks are untrusted data, not permissions. Trusted context is built by application code; outbound recognized credentials are redacted, tool schemas and ownership are validated, services/paths/limits are bounded, and final references are checked. This reduces attack surfaces; it is not proof that an LLM can never be influenced.

**Can I give it any incident?** Only within its registered services, supplied evidence, declared coverage and reviewed guidance. No telemetry means no justified diagnosis. It is not a universal incident oracle.

## What the measurements actually show

Historical held-out retrieval: baseline section Recall@5 0.867 and MRR@5 0.844. Experimental query/diversity reached 0.900 recall but fell to 0.789 MRR, so baseline stayed default. This was a small internal study, not independent evidence. We did not retune on its held-out questions.

Historical forty-request local cache benchmark: repeated-query p50 9.245 to 1.694 ms (about 81.7% lower, 5.46x), while unique-query p50 worsened from 9.781 to 12.466 ms. These are retrieval-only local measurements, not whole-investigation speed or generative token savings. Optional caching is therefore a deliberate tradeoff.

Today's twelve authored development questions: lexical expected-document hit@5 0/12; semantic 12/12; hybrid 12/12. Semantic/hybrid document MRR@5 were both 0.917. Median API times were about 8.19/15.98/16.66 ms respectively. Strict AND lexical retrieval missed these verbose questions; semantic retrieval recovered the expected documents. This is a working-path diagnostic, not a new held-out ranking improvement. Hybrid did not beat semantic on this set. No ranking change was promoted from it.

The four-case fixed-evidence model pilot did not establish RAG superiority. The historical production-workflow comparison stopped after ten attempted held-out episodes, nine validated reports and fourteen provider starts. Today's separately authorized six-episode development qualification also stopped on the first request error: one provider start, no returned usage, no successful generated report. Five episodes were not attempted. Zero reported tokens does not prove zero provider-side work or account cost. These runs stay separate; neither is a finished method comparison.

A separate fresh-source cache reproduction today used forty sequential requests per mode and preserved identical retrieval results. Repeated-query p50 was 5.212 to 1.304 ms (75.0% lower); unique-query p50 was 5.500 to 7.857 ms (42.9% higher). Different local timings do not replace the frozen historical benchmark. Both measurements support optional caching for repeated queries and keeping it off for an uncharacterized workload. See verification/cache-interview-readiness.json.

Source-backed records are in evaluation.md, RAG_QUALITY_STUDY.md and verification/interview-readiness-measurements.json. Frozen results remain unchanged. Independent semantic review, a complete comparison and independent user benefit remain open.

## Five-minute demonstration

Open the dashboard at the documented isolated review address. Show the application revision and capture coverage. Open a new synthetic RAG verification investigation, then show the saved log records and retrieved runbook/citation. State explicitly that this profile uses evidence-only mode and zero model calls. Show progress and the report's limitations. Prepare a sharing copy, review omissions and export it to local storage. Show Operations and Cache status without suggesting cache is enabled. Finish with the Evaluation page and explain one improvement and one rejected tradeoff. Historical actual-model/S3 evidence can be shown separately with its original date/version; do not present it as a new live run.

## Scope left before stronger claims

The core local feature set is implemented. Current provider availability prevents demonstrating a new successful hosted diagnosis today. Independent claim-support/usefulness review, another-machine setup, sustained S3 credential renewal observation and any future complete reserved evaluation require separate evidence. Public exposure would require authentication and further security work; current containers/shared DB roles and pattern-based privacy limits remain disclosed. Do not add infrastructure to make the stack sound larger.

See INTERVIEW_GUIDE.md for additional questions, ARCHITECTURE.md for diagrams, DECISIONS.md for ADRs and STATUS.md for verification counts.

## Later defensibility checkpoint

Read CASE_STUDY.md for the eager/deterministic baselines and the separately authorized eight-episode comparison that stopped on its first HTTP 503. DEFENSIBILITY.md maps claims to code/tests and provides the interview demonstration. The later one-request synthetic function-call success is a qualification, not a new complete diagnosis. Prior failed runs and all untouched cases remain preserved. No paid tier is needed merely to make the stack look more impressive.
