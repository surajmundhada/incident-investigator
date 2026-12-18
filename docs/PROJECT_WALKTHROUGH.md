# Understand and demonstrate the project

## Current version

The default source is evidence-report-v2. Its report-only prompt and advisory citation review were revised locally after the preserved v1 hosted result exposed known gaps. Eight separately approved v2 captured-replay reports have now completed; this is a bounded development comparison with citation gaps and no significant RAG-superiority result. See REPORT_COMPARISON_RESULTS.md. See REPORT_QUALITY.md for reproducible local checks and REPORT_COMPARISON_PROTOCOL.md for the proposed future study.

## What to open

The running review dashboard is http://127.0.0.1:5174 and its API is http://127.0.0.1:18011. This release workspace is E:\incident-investigator-github. The original E:\incident-investigator runtime and .env are preserved. The dashboard is local-only and unauthenticated; keep it on loopback.

The default application helps a developer organize incident evidence. It saves scoped logs, relevant runbooks, cited observations, an event timeline and missing-source information. Optional AI interprets the collected evidence in a single structured report. The old tool-choosing agent remains experimental. Neither path automatically fixes services or proves an underlying cause.

## Follow one incident

1. Register an application with its services, direct dependencies, environment and release. Configuration revisions are immutable so an investigation keeps the reviewed topology it started with. Registration alone does not connect arbitrary live systems. Supply a bounded JSONL capture for other applications; the shopping demo is the built-in live reference.
2. Submit a symptom, affected service and evidence window. Captured-window boundaries retain their original precision. The API validates scope and transactionally creates the incident and durable job. A matching idempotency key returns the prior admission; different input with that key conflicts.
3. A separate worker claims the job with a lease token. Subsequent evidence/checkpoint/finalization writes must still own that token and a valid lease. A stale worker cannot overwrite its replacement. Execution is at least once; read operations may repeat after interruption, and saved receipts reduce unnecessary repeats.
4. The worker collects caller logs and, if configured, runbook retrieval. It persists both before continuing. An unavailable source is kept as unavailable, not an empty successful result.
5. Code inspects structured caller records for an ERROR or a status of at least 500 naming a reviewed direct dependency. It collects at most two such dependencies within the fixed incident window and total tool/time limits. It does not parse log prose as instructions, follow arbitrary URLs or recursively expand the topology.
6. Code builds an evidence report: bounded factual status observations with original record references; source counts/availability; a chronological timeline, measured durations where supplied; retrieved guidance links; and explicit missing evidence. It does not turn a successful HTTP response into a global health assertion or a large duration into a proven timeout.
7. If report AI is explicitly enabled and qualified, the worker redacts recognized credentials before sending a bounded evidence context. The model has no tools in this stage. Its JSON is validated locally, including owned references and narrow service/status consistency. An error, invalid output, cancellation or unknown model outcome stops rather than retrying. The code-generated report remains available when AI analysis fails.
8. PostgreSQL stores the terminal report and progress. The dashboard loads those saved records. Job completion and AI-analysis completion are separate. Citations navigate to the referenced raw record; runbook links open immutable passages.
9. Original archives include the report and evidence. A sharing copy is separate: recognized credentials are redacted and selected source fields omitted. Preview review is required. The local uploader uses leases, checksum verification and reconciliation. S3 is an optional storage backend, not where this application is hosted.

## What RAG actually does

The baseline retrieval query combines the incident title, symptom description and up to two ERROR messages, bounded to 500 characters. The registered application, affected service, environment and release scope the search. Reviewed Markdown is indexed with stable passage references and a recorded corpus revision.

A locked local MiniLM encoder embeds the query. PostgreSQL full-text search and exact pgvector cosine search produce candidates; reciprocal-rank fusion combines their rankings. PostgreSQL FTS is not BM25. The resulting bounded passages are guidance about investigation procedures, not observations that a fault actually happened. The initial retrieval result is persisted, so a resumed worker reuses its recorded revision.

Redis is disposable and optional. Versioned cache identities include retrieval scope/revision/model/profile information, and failures fall back to the underlying retrieval path. It remains off by default. Historical local retrieval-only measurements showed a large repeated-query benefit but overhead for unique queries; those are workload-specific results, not a new end-to-end incident latency measurement. Experimental ranking/reranking was not promoted after mixed held-out outcomes. See evaluation.md, RAG_QUALITY_STUDY.md and CACHE.md; no frozen study was rerun for this redesign.

## Read an example carefully

Caller records can show checkout returning HTTP 502 after a payment dependency returned 503. This supports the observed failure boundary. It does not establish a database failure, a deployment regression, an external provider outage or why payment returned 503. Payment records provide additional evidence; if those records are unavailable, the report says so. Runbooks can suggest a next check but cannot certify its result.

That distinction is central to the project: observations describe supplied records, hypotheses remain reviewable explanations, and missing evidence is explicit. Empty validation findings do not certify all generated meaning.

## Why these components

| Decision | Reason and tradeoff |
| --- | --- |
| PostgreSQL plus pgvector | Admission, jobs, leases, registry revisions, evidence and artifacts need transactions and relationships. Vectors are one query capability inside that source of truth. |
| Exact vector search | Small corpus and simple reproducibility; no approximate-index tuning or large-scale claim. |
| Separate worker | API admission does not wait for retrieval or model inference. PostgreSQL owns durable work and recovery. |
| Leases and fencing | Recover abandoned work and reject stale writes. They do not make external calls exactly once. |
| Deterministic collection first | Basic dependency evidence should not depend on the model choosing a useful tool. Policy reads are counted separately from model-selected actions. |
| One structured AI report | Separates interpretation from tool-call formatting. Provider/network/semantic failures remain possible; the new v2 prompt requires a separate live qualification. The v1 success retains its original identity. |
| Evidence fallback | A provider failure should not erase useful collected evidence or masquerade as a completed AI diagnosis. |
| Redis off by default | Most incident queries may be unique; repeated-query speedups do not justify paying cache overhead on every request. |
| Local storage plus optional S3 | Database state and object delivery have separate failure modes. Leases, checksums and reconciliation address interrupted exports. |
| Experimental agent | Retains bounded tool-use work for investigation, while native final-tool failures are preserved rather than hidden by retries. |

## Evidence you can defend

The latest counts and environment are in STATUS.md and verification files. The full local integration suite uses real PostgreSQL/Redis with all SDKs. Browser checks include loading/error states, onboarding, reviewed sharing, responsive layouts and failed AI reporting. These checks validate behavior under controlled conditions; they do not establish useful diagnosis on independent real-user incidents.

Actual review-stack acceptance uses already-seen controlled healthy and failure windows, plus a derived missing-source fixture. Those are correlated examples, not independent evaluation cases. Provider-failure handling and accepted structured replies are additionally exercised with mocked providers. Do not describe a mocked report as a successful hosted call. Earlier v7 live success and subsequent v8 native-tool failure retain their original versions. The new JSON-report path completed one approved actual dashboard request with 4,538 reported tokens. Assistant review found incomplete per-claim citation coverage; it is not independent semantic certification or a broad reliability result. See verification/json-dashboard-report-v1.json.

The real S3 checksum round trip is historical and separately documented. Current review acceptance writes only local archives and makes no AWS calls. Sustained refresh qualification, independent semantic/usefulness review and a complete fair hosted comparison remain open. No new source changes are pushed automatically.

## Explain the redesign in an interview

Native report tool generation failed on real requests even after evidence collection succeeded. The response was to reduce model responsibility, preserve failures, separate structured reporting from tool use, and make the no-AI result independently useful. This is an engineering decision about dependable application behavior; it is not evidence that the new model report is semantically superior.

Walk through a saved evidence case, open a citation, inspect measured durations and source availability, open a runbook, and download a reviewed sharing copy. Explain the lease/checkpoint behavior and what happens on a provider timeout. Then clearly identify which hosted-model checks succeeded historically and which remain unqualified for the current source.

## Where to look next

- RELIABLE_REPORTS.md: current workflow, configuration and acceptance gate.
- ARCHITECTURE.md and DECISIONS.md: diagrams, alternatives and tradeoffs.
- SECURITY.md: model boundary and privacy limitations; this is self-review, not an independent audit.
- APPLICATIONS.md: registered configurations, captures and onboarding limits.
- RELEASE_READINESS.md: current qualification inventory and unresolved gates.
- EVALUATION_PROGRESS.md and evaluation.md: historical measured results and limits.

When troubleshooting, first distinguish an unreachable UI/API, missing data, unavailable retrieval, a stopped provider call and rejected model output. Inspect the saved termination reason and safe HTTP/code metadata. Do not paste keys or raw provider errors into chat. Do not restart the original runtime to repair the separate review stack.

Report usage counts hosted generative-model requests. The local MiniLM embedding model is a separate retrieval component and consumes no Gemini/Groq generation requests. The base fixture-only setup was also booted from a fresh source export with its own database/password: migrations and the README sample incident completed without the optional FastEmbed, LangGraph, MCP or AWS SDK packages. RAG was explicitly marked not_configured. This is a local cached-image/source verification, not an independent new-machine setup.
