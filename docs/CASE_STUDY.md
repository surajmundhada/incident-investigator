# A defensible incident case study

## Question

What additional evidence does the application acquire beyond checkout's initial records, and is an LLM required to acquire it in this small example?

Use the already-seen controlled development windows, never the twelve untouched cases. These are HTTP demo captures, not independent customer incidents. The case names below are operator descriptions, not instructions or fault labels supplied to an agent. This check reads real saved records through the production SnapshotStore, EvidenceTools and Toolset. It makes zero hosted calls and does not generate diagnoses.

## Observed acquisition results

| Window | Approach | Log reads | Records | Independently observed services | Correlated downstream error pairs | Unavailable sources |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| Healthy | Caller only | 1 | 2 | checkout | 0 | 0 |
| Healthy | Eager all-permitted services | 3 | 6 | checkout, inventory, payment | 0 | 0 |
| Healthy | Deterministic dependency follow | 1 | 2 | checkout | 0 | 0 |
| Failure | Caller only | 1 | 4 | checkout | 0 | 0 |
| Failure | Eager all-permitted services | 3 | 8 | checkout, inventory, payment | 2 | 0 |
| Failure | Deterministic dependency follow | 2 | 6 | checkout, payment | 2 | 0 |
| Payment coverage removed | Caller only | 1 | 4 | checkout | 0 | 0 |
| Payment coverage removed | Eager all-permitted services | 3 | 6 | checkout, inventory | 0 | 1 |
| Payment coverage removed | Deterministic dependency follow | 2 | 4 | checkout | 0 | 1 |

The deterministic baseline follows only ERROR-record dependencies that are permitted by reviewed topology. It does not read a fault label or ask a model. A correlated pair requires a separate downstream service record with the same request ID and an error status; a caller merely mentioning a dependency does not count as independent downstream observation.

The missing-coverage variant removes payment records AND its declared coverage from an operator-owned copy of the failure capture. The original input is unchanged. Production tools return service_not_in_snapshot, explicitly unavailable, rather than a successful empty payment query. No underlying cause or healthy payment behavior can be inferred from the missing source.

## What this establishes

The source-access contract works on these variants. Scoped caller evidence alone has no separately collected payment records; following the dependency acquires them. A simple deterministic follower reaches the same correlated error pairs as eager acquisition while reading two services rather than three in this particular failure window. This is neither statistical significance nor incident-resolution speed, and the two pairs are not independent incidents.

It also establishes a useful counterexample to an inflated AI claim: an LLM is NOT necessary to follow the explicit dependency in this tiny topology. The project should not claim agent superiority from this example. An agent's possible value is handling less predictable investigation paths and natural-language guidance; that benefit still needs completed model and user comparisons. For small captures, eager collection or a deterministic policy may be preferable.

The durable workspace remains useful around either policy: scoped evidence, explicit coverage, immutable revisions/references, job recovery, budgets, saved progress and reviewed exports. These are engineering properties, not proof of better diagnosis. Runbooks supply procedures; logs supply observations. Code inspection alone would show possible call paths but would not identify which recorded request failed.

## Hosted comparison and failure

The frozen VALUE_COMPARISON_PROTOCOL.md includes caller-only, caller+RAG, eager logs+RAG and active-agent methods across two already-seen windows. The owner authorized twelve starts across eight episodes. The first initial_logs request returned HTTP 503 after about 15.3 seconds, so the check stopped: one attempted episode, seven not attempted, zero successful generated reports and no returned usage. There was no retry, paid fallback or removal of the failed result.

A separate, previously authorized synthetic function-call diagnostic succeeded with HTTP 200 and 1,786 reported tokens. A successful diagnostic does not establish that full report generation will be available. HTTP 503 and missing usage do not justify reporting zero provider-side work or cost. A paid key is not a proven fix.

No winner can be selected from this incomplete comparison. The strong eager baseline and budgets remain ready for a separately authorized run; previous output directories cannot be reused. Adding more provider attempts without a new explicit cap is not part of this case study.

## Mechanical support audit

A summary-only audit of the historical partial comparison retained all ten attempted episodes, including its failed one and forty-two unattempted episodes. Nine generated reports passed the current narrow reference/status/service checks; this does not grade semantic faithfulness or retroactively change their software version. Summary and suggested-check fields remain pending semantic review. The automated audit emits no semantic percentage or method ranking.

Independent review cannot be created by calling the project's own assistant an independent reviewer. Supply the existing local reviewer packet to another developer, disclose their relationship and retain every failed/unassessable item. No original incident bodies are printed or included in these new public summaries.

## Reproduction

Start with a separate local checkout and locked dependencies. No provider key is needed for the offline commands:

```powershell
python scripts/check_evidence_access.py --output work/new-evidence-access
python scripts/audit_report_support.py --source evaluation/diagnosis-v2/results/workflow-heldout/results.json --output work/new-historical-audit.json
python scripts/value_comparison.py --output work/new-value-comparison
```

The last command is a dry-run: it prints planned methods and caps with zero provider starts. Hosted execution additionally requires --execute, a private credentials-file path, --confirm-free-tier and separate explicit authorization of a new run. It requires the isolated RAG API on loopback port 18011. It is not an ordinary test command.

Source-backed results: verification/evidence-access-v1.json, verification/value-comparison-attempt-v1.json, verification/value-comparison-audit-v1.json and verification/historical-mechanical-audit-v1.json. Each records input/source identities or the audited original hash. Original evaluation files and prior failed batches remain untouched.
