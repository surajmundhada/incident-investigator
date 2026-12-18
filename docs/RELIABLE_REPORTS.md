# Evidence reports with optional structured AI analysis

## Source and qualification identity

Current source is evidence-report-v2, with a revised report prompt and report-only advisory citation hints. See REPORT_QUALITY.md. The saved successful hosted report is v1 and remains unchanged; it is not qualification of v2. Eight separately approved v2 captured-replay reports subsequently completed; see REPORT_COMPARISON_RESULTS.md for counts and limitations. That eight-start allowance is now consumed. New hosted calls require a new explicit allowance. Native experimental-agent metadata is separate.

## Current behavior and boundaries

The default worker workflow is `evidence_report` (`evidence-report-v2`). It collects caller logs and scoped runbooks, follows at most two structured failing caller dependencies, and saves a code-generated evidence summary, cited status observations, source availability, a bounded chronological timeline and runbook links. No model is needed for this path. Empty, unavailable, truncated and uncollected evidence are explicit. A nonempty batch does not establish complete telemetry, service health or an underlying cause.

AI analysis is a separately configured optional single request. `REPORT_MODE=disabled` is the default. With an explicitly qualified Free-plan configuration, `REPORT_MODE=groq` and `REPORT_MODEL=openai/gpt-oss-120b` select a report-only adapter. It sends no tools. A strict JSON wire schema is followed by local bounded-schema, ownership, reference and narrow status/service validation. These checks do not certify semantic support or causal conclusions. Invalid, rejected, unavailable, timed-out or interrupted output leaves the deterministic report intact, with no accepted model hypotheses. No repair, retry, cross-provider fallback or paid access is automatic.

Groq documents strict structured output for GPT-OSS models separately from tool use, requiring closed objects and required fields. The adapter uses that separation; local field limits and citation checks remain authoritative. Documented format support is not a successful live qualification of this application. Source: [Groq structured outputs](https://console.groq.com/docs/structured-outputs), checked 6 November 2026.

## State, ownership and budgets

The report workflow has its own versioned checkpoint. Saved reads survive interruption, and policy read reservations count once when a saved receipt is reused. Writes require the existing lease/fencing predicates. A pending model reservation on resume stops with an unknown-outcome report rather than sending again. The completed report is checkpointed before job finalization. An old agent checkpoint is not reinterpreted or overwritten. Cancellation or lease loss prevents subsequent sends and writes.

Default bounds are six or fewer source reads under the configured tool budget, at most two automatic dependency services, one report request, 32,000 serialized input bytes, 2,048 requested output tokens and a 120-second episode stopping bound. Provider transport uses bounded responses and timeouts. Initial read counts, policy-selected reads, model starts and returned usage are recorded separately. Missing usage is unknown; zero reported counters do not establish zero consumption. Adapter and model-context record limits remain; the model sees at most twenty prioritized records per log batch and six passages per runbook batch. The saved timeline shows up to one hundred events and states omissions.

## Configuration and compatibility

`INVESTIGATION_WORKFLOW=evidence_report` selects the default. `REPORT_MODE=disabled` performs no hosted calls even when legacy AGENT_MODE/Groq credentials are present. Enable hosted reporting only under the applicable explicit call/spending allowance; enabling an ongoing worker is not an account-level budget cap.

The previous bounded LangGraph/native-tool agent remains available only through `INVESTIGATION_WORKFLOW=experimental_agent` and the existing explicit AGENT_MODE configuration. Legacy selected-job demo scripts pass that workflow explicitly. Historical reports/results remain unchanged. The frozen v8 comparison plan was created before this redesign and must not be executed against changed source or reclassified as results for evidence-report-v1.

The local review launcher explicitly disables both model modes and clears worker provider credentials. This application is unauthenticated, loopback-only and must not be exposed to a network. Review-stack deployment is separate from the original development runtime; no original .env or frozen evaluation data is changed.

## Qualification and reproduction

Run unit/integration checks and browser tests using the repository commands. Tests include useful no-AI evidence reports, provider HTTP errors, malformed JSON, duplicate fields, foreign citations, interrupted reservations, saved-read recovery, cancellation and responsive fallback presentation. Mocked structured replies verify plumbing, not hosted reliability.

The separately bounded command `python scripts/qualify_report.py --output work/<new-run>` defaults to a dry run. A future explicitly approved live execution additionally requires `--execute --confirm-free-tier --credentials-file <ignored-private-file>`. It fixes one already-seen controlled development case, collects real scoped RAG/captured evidence, makes at most one GPT-OSS 120B JSON request with no native tools, and saves success/failure separately. It does not run the proposed comparison batch or authorize further requests. New directories are mandatory; prior failures are never replaced.

## End-to-end acceptance gate

Verify the real local API/worker/dashboard using healthy, failing-dependency and missing-source captured windows. Verify provider failures with clearly labelled mocked-provider tests. Check citations, timeline, runbook navigation, source statuses and mobile layout; preserve logs/screenshots. Distinguish a saved evidence report, a mocked accepted model report and an actual hosted report. A job completing does not imply AI completed. Record counts and any failed steps in STATUS.md. No broader quality improvement may be claimed until a new frozen, fair evaluation is completed and semantically reviewed.

## Sharing-copy source omissions

Export checks found that report.retrieved_guidance duplicated source passage bodies. Omit-runbook-content now removes both source and report copies. Omit-log-messages also removes raw observation text from the two legacy evidence-collection report formats, retaining citation IDs. Original DB evidence/reports remain unchanged. Generated narrative can still contain sensitive context; recognized-pattern redaction and source-field omissions are not complete anonymization. Sharing preview and explicit human review remain required.

## Report-only Compose override

Use compose.report.yaml with compose.yaml and, when configured, compose.knowledge.yaml. This exposes report settings only to the worker and does not install or enable the experimental agent. REPORT_MODE still defaults to disabled. The local review launcher does not enable this override. Provider error reports retain only safe code/status metadata; raw error messages and failed generations are not published. Missing and available-but-empty RAG are reported separately.

The timeline preserves supplied request durations as measured values. It does not infer an SLO breach or timeout from a duration alone, and a 200 response is not automatically labelled healthy. This keeps latency evidence visible even when AI is disabled.

## One selected dashboard check

The worker CLI supports --once --investigation-id with a strictly validated 32-character ID. Selected scope without --once is rejected before loading configuration. The evidence-report path still reserves at most one model request. A separately approved one-off container can receive only its worker DB/Groq configuration and local encoder mount, claim only that queued case, save its outcome in PostgreSQL and exit. The normal credential-free worker is paused only while that selected run owns the queue handoff, then restored after a terminal outcome. Preparation alone is not permission to send. This can qualify the actual dashboard path under one new approved start without an additional standalone provider test.

## Actual single-request dashboard result

One separately approved controlled GPT-OSS 120B JSON report completed in the real dashboard using 4,538 reported tokens and no retry. The recorded observations align with their cited records, while a compound hypothesis has incomplete direct citation coverage and the underlying trigger is not established. The report is preserved unchanged; see verification/json-dashboard-report-v1.json. This qualifies one end-to-end mechanical path, not general semantic reliability. The normal worker remains disabled for hosted generation and its key is empty. The approved single-request plan is consumed; no additional standalone qualification or comparison is authorized by that success.
