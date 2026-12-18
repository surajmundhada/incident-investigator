# Bounded dependency evidence policy

Prospective workflow: `bounded-investigator-v8`; policy: `dependency-evidence-v1`.

Before a reasoning request, inspect saved structured caller logs. An ERROR record or HTTP status of at least 500 that names a direct reviewed dependency triggers a full-window log lookup for that dependency. Free text, runbook instructions, unknown services and edges originating at other services do not expand collection. At most two distinct automatic services are allowed per investigation, sharing the existing tool/time budgets. Ordering is alphabetical and deterministic, not a causal ranking.

A structurally valid final draft implicating an uncollected permitted dependency can also trigger collection and one subsequent reasoning turn, only while the normal budgets permit. The provisional draft is not published as though it used those newly collected records. The provider still has no automatic error retry, repair or fallback. A valid report arriving at a limit may be saved with explicit uncollected-evidence limitations. An unavailable/empty result is retained and is not automatically retried.

The policy uses the same typed tools, pinned snapshot/time window, application configuration, persisted call keys, leases/fencing and checkpoints. Automatic service selections are checkpointed before execution. A saved read is reused after interruption; cancellation/lease loss prevents further reads. There is no new provider allowance or separate queue.

Reports expose code-owned `evidence_completeness`: policy version, automatically selected services and per-service status (`collected`, `empty`, `unavailable`, `uncollected`), saved IDs and truncation. Non-collected/truncated states also appear in visible missing-evidence and limitations text. Collected means a saved nonempty batch, not complete telemetry, semantic support or causal proof. Filtered results, the adapter's record cap and the model-context record cap still limit coverage. Existing model-generated missing-evidence text is not automatically corrected or treated as authoritative.

Policy reads must be counted separately from model-selected tool calls in future comparisons. This deterministic acquisition may be enough for simple cases; it is not evidence of an agent advantage. Further reasoning may consume another bounded model request when a provisional draft first identifies a dependency. Initial automatic reads can increase latency and context size. No historical study or saved v7 report is reclassified.

## Verification and rollout

Local scripted-model tests cover early finish, valid provisional drafts, scope/free-text restrictions, healthy edges, empty/unavailable batches, tool/model/reported-token/output limits, interruption reuse and cancellation. No new hosted request is authorized or performed for this change. Full integration results are recorded in STATUS.md. The existing running review demo remains v7 with hosted inference disabled; v8 is tested source, not newly qualified live-model behavior. Original runtime and frozen evaluation artifacts remain untouched.

## Next evaluation gate

Before live evaluation, freeze a new protocol pinning v8 source/prompt/model/corpus/snapshot and budgets. Compare caller-only, caller plus RAG, deterministic dependency acquisition plus RAG, and optional model-selected tools, with identical evidence access and separate acquisition counters. Preserve prior failures and report unattempted episodes. Use development cases only for implementation checks; new held-out use and hosted starts need their own explicit authorization. No superiority claim follows from offline coverage or a single successful report.

## Comparison isolation and read accounting

Fresh checkpoints now record initial tool starts, policy-selected tool starts and model-selected tool starts separately. Their sum equals total tool starts; interrupted saved reads are reused without a second reservation. This is provenance accounting, not a source-quality score. Evaluation callers can explicitly select disabled_for_comparison; the normal constructor default remains bounded. The mode is persisted, exposed in evidence_completeness and checked at resume. It is not a frontend setting. The new EVIDENCE_COMPARISON_PROTOCOL.md freezes five methods; legacy protocol executors stop under the changed workflow rather than silently changing their baselines.
