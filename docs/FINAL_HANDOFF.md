# Local project handoff

## Open the app

Dashboard: http://127.0.0.1:5174. API: http://127.0.0.1:18011. This is the isolated review stack, not the original development runtime. It is unauthenticated and must stay on loopback. No GitHub push or publication is authorized.

Start with Overview, then Investigations and Evaluation. The latest completed report-only development comparison has eight real reports and 32,193 reported tokens. The older reserved workflow comparison is still incomplete. Never merge those outcomes or call this a held-out result.

Ordinary new jobs currently collect scoped logs, RAG guidance and bounded dependency evidence into a code-generated report. Hosted analysis is deliberately disabled after the completed call allowance. Saved actual AI reports remain readable without another request. A separate current-version one-case dashboard plan is prepared in ignored work/dashboard-v2-demo-v1; it is not permission to send a request. STATUS.md records its latest authorization and outcome.

## Explain it in one minute

“I built a local evidence-first incident investigation workspace. A developer registers an application, supplies scoped logs and reviewed runbooks, then submits a symptom and time window. PostgreSQL atomically admits a durable job. A leased worker gathers bounded evidence, retrieves applicable guidance and can request one structured AI report. Citations keep the supporting records inspectable. I focused on duplicate submissions, interrupted workers, stale writes, unavailable sources and artifact reconciliation. I measured retrieval/cache tradeoffs separately from model output, and preserved provider failures and citation gaps rather than claiming a complete diagnosis benchmark.”

The default collector is deterministic. The earlier LangGraph tool-choosing agent is experimental. S3 is optional object storage; the application is not hosted on AWS.

## Walk through the data flow

1. Admission validates the application revision, service, time and idempotency key. Incident and job are committed together; replay with the same body returns the prior result, while a conflicting body is rejected.
2. A worker claims a job with an expiring lease/fencing token. Evidence, checkpoints and final writes must still own it. Work is at least once; a stale worker cannot overwrite its replacement.
3. Initial reads collect caller logs and reviewed runbook guidance. Structured failing direct-dependency edges can add at most two dependency log reads within shared budgets.
4. RAG uses pinned local MiniLM embeddings, scoped PostgreSQL full-text/exact-vector candidates and reciprocal rank fusion. Guidance is not proof of a live fault. Immutable revision/passage identities keep citations resolvable.
5. Code always saves a useful evidence report. Optional AI has one bounded structured JSON request and no native tools. Typed references and selected status checks reject some bad outputs; advisory hints expose selected citation gaps. They do not prove all meaning.
6. Unknown model outcomes stop rather than repeat. Provider errors preserve the code-generated evidence report. Job completion and completed AI analysis are separate states.
7. The dashboard reads saved reports/progress. Local or S3 exports use immutable bytes, leases, checksums and reconciliation. Sharing copies do not change originals and still need privacy review.

## Decisions to defend

| Interview question | Defensible answer |
| --- | --- |
| Why not just paste a codebase into an LLM? | Code does not show all incident-time evidence. This app adds scoped acquisition, durable execution, saved source states, citations and reviewed exports. Superior diagnosis or faster human resolution is not established. |
| Why PostgreSQL instead of only a vector store? | Transactions and relationships own jobs, admission, leases, revisions and artifact state. pgvector adds retrieval without another state-consistency boundary. |
| Why exact vector search? | The corpus is small. Simplicity and reproducibility fit current measurements; there is no large-corpus capacity claim. |
| Why Redis off? | Local repeated retrieval became faster, but unique queries incurred overhead. Redis is disposable; failures fall back to the source path. |
| Why fencing as well as leases? | Expiry enables recovery; a changing token rejects writes from an old owner. This does not make external calls exactly once. |
| Why separate deterministic collection from AI? | Native final-tool output failed on real requests. Useful evidence should survive model format, network and semantic failures. |
| Why not Kubernetes? | No current cluster-specific workflow or measured multi-node requirement justifies it for this local scope. |
| Are valid citations proof? | They prove selected ownership/status constraints. Full semantic support and the underlying trigger still require review. |
| Is read-only guaranteed for suggestions? | Tools cannot mutate services. Generated text can still suggest a business request; the UI asks for review and no suggestion is automatically executed. |
| What is unfinished? | Independent semantic/user review, representative new cases, the older stopped comparison, another physical machine/remote CI and sustained S3 session-refresh observation. |

## Evidence to show

- The latest 483 backend checks used real PostgreSQL/Redis and all optional SDKs with no skips. Thirty-one current browser checks, build, lint and format passed; STATUS.md pins the environment and counts.
- Historical retrieval-only cache p50 was 9.245 to 1.694 ms for repeated queries, while unique-query p50 rose from 9.781 to 12.466 ms. Each main workload/mode had 40 sequential requests. This is not whole-investigation speed.
- The eight-report comparison completed mechanically, but disclosed author self-review found twelve partially supported fields. It did not establish significant RAG superiority.
- A real S3 synthetic checksum round trip was qualified historically; current review exports are local. Do not claim current AWS-hosted execution or sustained session qualification.

Use the exact three bullets in RESUME_BULLETS.md. Keep the cache workload limits ready to explain. Link the repository only after the user chooses to publish the current local changes; this work has not been pushed.

## Demo fallback and failure handling

If a live provider fails, show the preserved evidence report, termination reason, source availability and unknown-usage distinction. Do not retry a stopped call to get a better-looking demo. If Docker is unavailable, check C: space and Desktop readiness first; new local temp/build/cache output can use E:. Do not delete volumes or original evidence. Existing read-only recordings and saved reports are fallback material, not new model activity.

PROJECT_WALKTHROUGH.md explains the project in more detail. DEMO_CHECKLIST.md is the shorter screen sequence. REPORT_COMPARISON_RESULTS.md contains the measured tradeoffs. INDEPENDENT_REVIEW.md describes the remaining review without claiming it has happened.
