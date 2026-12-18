# Interview demo checklist

## Before opening the screen

Use the isolated review dashboard at http://127.0.0.1:5174 and API at http://127.0.0.1:18011. Keep both local-only. Current worker source is evidence-report-v2, with hosted reporting disabled. Check STATUS.md for current verification and known limits. Do not show private env files, raw provider errors, AWS setup sessions or original user logs.

## Latest comparison

The Evaluation page now displays the separate eight-report v2 replay comparison and 32,193 reported tokens. Explain that all eight mechanically completed, while author self-review still found twelve partially supported fields. Significant RAG superiority is not established. Raw replay reports stay in ignored local work; these replay results were not injected into the dashboard as newly live-investigated cases. The actual saved v1 dashboard example below keeps its own identity.

## Five-minute walkthrough

1. Open the saved actual JSON report b53dbc98258c4543b35b20d49fe3666e. Explain that this is the preserved v1 controlled example: one real GPT-OSS 120B request, 4,538 reported tokens. Reading it sends no new model request. Disclose incomplete per-claim citation coverage; it is not a v2 qualification or a general quality result.
2. Open one log citation. Distinguish payment's 503, checkout's dependency observation and checkout's own 502. Shared request IDs help correlate events; the underlying trigger still needs evidence. Runbook passages suggest checks rather than prove that a fault occurred.
3. Open a new v2 evidence case. The failing-dependency check is 4b716969e28443b98a145e46f075e6da. It has caller logs, scoped guidance, payment logs, a timeline and zero model calls. The missing-source case 2b94d84aa6b04f2992b377b11d52313f records payment as unavailable, rather than healthy or merely empty. These are already-seen controlled captures, not independent customer incidents.
4. Show Applications: immutable configuration, declared direct dependencies, captured service/time coverage and reviewed Markdown knowledge. Explain that registering a topology does not connect every arbitrary service automatically.
5. Show Operations and Cache status. PostgreSQL owns work/state; process heartbeats alone do not prove readiness. Redis is disposable and default-off. Explain why repeated-query speedups do not justify cache overhead for unique queries.
6. Show a runbook citation and an existing local archive/sharing preview. Original evidence stays intact; omissions and outbound redaction are not complete anonymization. S3 is optional real object storage, not application hosting. Current verification uses local storage.

The IDs above belong to this development review database. A clean clone deliberately has no runtime reports or private captures; create a sample fixture incident using the README to demonstrate its own evidence path. Saved videos provide a read-only fallback if the local stack is stopped.

## Questions to prepare

- Why not paste everything into an LLM? The application adds scoped acquisition, immutable evidence, durable admission, recovery, source states, citations and reviewed exports. Model diagnosis superiority or shorter human resolution time has not been established.
- Why PostgreSQL and pgvector? Transactions protect jobs, idempotency, revisions and artifact metadata; exact vector retrieval fits the small corpus without a separate consistency boundary.
- Why at-least-once? Workers can lose ownership and recover. Fencing rejects stale writes, but external model outcomes can remain unknown. Unknown reservations stop rather than repeat.
- Why change the AI design? Native final-tool generation failed on real requests. Collect useful evidence deterministically, separate optional structured reporting from tools, preserve failed outputs and avoid hiding failure with retries.
- What does validation prove? Shape, ownership and selected status/reference consistency. Advisory request-coverage checks help review; neither citations nor zero flags prove all meaning or an underlying cause.
- Where is the improvement number? Historical retrieval/cache results have exact workloads and files. No significant RAG or diagnosis advantage is claimed from the new prompt. The prospective fair comparison remains separate.

## Claims to avoid

Do not describe script-simulated or mocked replies as hosted results. Do not call all tool reads model-selected. Do not equate a complete job with a conclusive diagnosis. Do not reuse one completed call allowance, relabel v1 as v2, combine retrieval-only milliseconds with generation time, or omit failed episodes from a future comparison. Keep public hosting, independent usefulness, representative semantic evaluation, another-machine setup and sustained S3 refresh qualification as open limits.

PROJECT_WALKTHROUGH.md and INTERVIEW_WALKTHROUGH.md contain the longer explanation. REPORT_QUALITY.md covers the latest local change. Verification files distinguish current checks from historical studies.
