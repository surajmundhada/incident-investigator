# Development value comparison v1

Freeze this protocol and candidate source hashes before provider calls. New runner: scripts/value_comparison.py. Output must be a new ignored work directory; previous pilots, failed phases and twelve untouched cases are excluded. No ranking or prompt is selected from this check.

## Question and competing approaches

Does selectively gathering evidence add useful observations beyond the caller's initial logs? Can an ordinary one-shot LLM with eagerly gathered permitted logs do as well? This is not a codebase-scanning comparison, because neither method is given source code. The two previously seen development windows are healthy 129a2744bd47467ab2ca1f7df457a860 and unavailable a2783e843d9b4864a9f9f913a1466de2. The runner opens only those capture files, verifies their locked hashes and never supplies fault labels.

For each window run four methods, always using identical incident wording, model, schema, trusted context, snapshot and pinned baseline corpus:

1. initial_logs: one final-report request with initial caller logs only.
2. initial_rag: one final-report request with the same caller logs plus initial scoped runbook retrieval.
3. eager_context: one final-report request with every topology-permitted service's bounded logs gathered up front, plus the same caller runbook retrieval. This is a strong simple automation baseline, not a human time measurement or all-corpus stuffing.
4. agent: caller logs plus the same initial guidance; up to three requests and six read-only tool starts to gather further scoped evidence.

The first three may only finish. Function declaration schemas are retained identically; only allowed actions differ. All use production report schemas, validation and the actual bounded Investigator graph. Eager context is an operator baseline, not a new production worker behavior. The replay uses isolated SQLite for its own records and the real local PostgreSQL retrieval API; it is not a PostgreSQL concurrency qualification.

## Strict limits

Eight episodes, twelve provider starts total; 32,000 serialized input bytes/start, 384,000 aggregate bytes; 1,024 requested output tokens/start. Stop before another call once 80,000 reported tokens are reached; a returned request can cross this threshold, so it is a stopping threshold rather than a provider-enforced total. Starts are spaced at least five seconds; each episode has a 120-second bound. Reserve each start durably before sending. Preserve unknown usage and all failures. Stop the entire check on the first provider/transport/unknown outcome, budget breach or insufficient time. No retry, model fallback, paid tier or billing change. Existing earlier authorization does not authorize this new batch. Execute only after explicit approval of this protocol's cap.

## Outcomes and honest interpretation

Keep all eight planned episodes in denominators; distinguish not attempted, terminal fallback and validated generated report. Report initial/context record counts, acquired service/status evidence, tool starts, wall time and reported tokens separately. Validate citation ownership and narrow existing status/service consistency. Do not equate those checks with semantic faithfulness. A separate disclosed reviewer must inspect per-claim support and abstention before making quality claims. Automatic audits only identify checkable patterns and pending review.

These are two correlated controlled development examples already seen before. Descriptive differences cannot establish statistical significance, independent generalization or incident-resolution speed. If eager context matches the agent with fewer calls, say so and prefer the simpler approach for small captures; selective tools are justified only where their access/cost behavior is useful. Root-cause certainty is not the objective: a generic downstream 503 does not establish its underlying cause. No failure is removed or rerun to improve the result.

The one separately approved synthetic provider diagnostic succeeded with HTTP 200 and 1,786 reported tokens before preparing this protocol. That does not prove the full comparison will succeed or explain the earlier failed request.
