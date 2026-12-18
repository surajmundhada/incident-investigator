# Completed report-only development comparison

Eight real Groq Free-plan GPT-OSS 120B requests completed under the frozen [protocol](REPORT_COMPARISON_PROTOCOL.md): four methods across two already-seen controlled captures, one sample per method/case. All eight returned typed reports that passed local reference checks. The phase used **32,193 reported tokens** (24,008 input, 7,046 visible output, 1,139 reasoning) and **95,437 serialized request bytes**, with no retry, provider error or unknown usage. The eight-start allowance is consumed; this does not enable the ordinary worker for further calls.

These are development examples, not independent users or held-out generalization. Case A supplied successful observed requests; case B supplied a payment/checkout error boundary. No reserved case was consumed, and no prompt, ranking or acquisition policy was tuned from the outcomes. Older failed and incomplete studies retain their original versions.

## Measured episodes

| Case | Method | Initial + policy reads | Log rows | Tokens | Request bytes | Episode seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | caller_logs | 1 + 0 | 2 | 2,183 | 7,511 | 2.341 |
| A | caller_rag | 2 + 0 | 2 | 3,686 | 11,883 | 3.940 |
| A | bounded_rag | 2 + 0 | 2 | 3,749 | 11,883 | 3.302 |
| A | eager_rag | 4 + 0 | 6 | 4,928 | 14,406 | 3.748 |
| B | caller_logs | 1 + 0 | 4 | 2,769 | 8,196 | 2.644 |
| B | caller_rag | 2 + 0 | 4 | 4,428 | 12,568 | 4.001 |
| B | bounded_rag | 2 + 1 | 6 | 4,847 | 13,863 | 3.909 |
| B | eager_rag | 4 + 0 | 8 | 5,603 | 15,127 | 4.406 |

Timing includes isolated SQLite replay acquisition/report processing and provider time, but excludes intentional 60-second quota pacing, preparation and a fresh per-episode retrieval request. Guidance was frozen once for fairness. One sample per method/case, fixed order and provider variability make this unsuitable as a latency benchmark or capacity claim. Model-selected tool reads were zero in every arm.

## Citation and semantic self-review

The project coding assistant/implementation author reviewed all **46 summary, observation and hypothesis fields**, aware of method labels: **34 supported and 12 partially supported** under the stated field-level rubric. These are subjective field classifications, not an atomic-claim metric, independent certification or a diagnosis-improvement percentage. A complete report and an empty code hint list do not certify its meaning.

- Six observation fields state a same-request comparison while directly citing only one side. Their literal status/ID facts match records, but complete comparison support is missing in that field.
- Three hypothesis fields have partial support: missing caller completions, a stronger runbook mapping claim, or uncited inventory/completion assertions. The bounded failure-case hypothesis cites the two payment records and both caller dependency records and supports the observed boundary only.
- Three summaries have scope/origin wording stronger than the supplied evidence. Payment returning 503 still does not explain its underlying trigger.
- The generated missing-evidence lists in the failure case do not explicitly retain the unknown underlying trigger; the application adds a general causal limitation. Caller-baseline text attributing omitted logs to a collection/time limit is imprecise because those baselines intentionally disabled collection.
- Two generated suggestions propose executing/replaying business requests, which is not inherently read-only. No suggestion was executed. The dashboard now reminds readers to review suggestions before acting; this is a copy change, not a semantic safety guarantee.

## What RAG changed here

In the one failure example, caller-plus-RAG produced a hypothesis citing all four caller dependency/completion records; logs alone cited only the two dependency-error records. This is a concrete local citation-coverage difference. The RAG hypothesis still generalized runbook wording and used report-level rather than claim-specific guidance citations. Both arms retained observation-level gaps, and RAG added input/output tokens. **Significant RAG superiority is not established.**

Bounded dependency collection acquired both payment records using three total source reads in the failure case; eager collection used four and also collected inventory. Their totals were 4,847 versus 5,603 reported tokens for this one pair. Bounded collection therefore used less evidence acquisition here, while leaving inventory uncollected; it did not prove inventory health. Healthy bounded collection made no extra dependency read. Keep the existing bounded default, baseline ranking and default-off cache; no new favorable ranking is promoted.

## Artifacts and reproduction

Allowlisted per-episode numbers are in [the aggregate measurements](verification/report-comparison-v1-summary.json). Original reports, captured evidence, runbooks and the full disclosed self-review remain in ignored local work/report-comparison-v1/hosted. They were not copied into the source tree or uploaded. Aggregate-only documentation cannot provide an independent semantic reproduction without separately reviewed access to the private artifacts.

```powershell
python scripts/verify_report_comparison.py
python scripts/verify_report_comparison.py --private-run work/report-comparison-v1/hosted
```

The first command verifies aggregate arithmetic/denominators; the second also checks the private source digests and that review did not rewrite claims/references. Neither calls a model or judges semantics. A fresh hosted reproduction needs a new byte-pinned plan, new output directory and new explicit budget. Existing source hashes are tied to the recorded working tree; Git newline normalization can require a new freeze even when code meaning is unchanged. Never rerun the completed plan or remove its execution owner.

Independent semantic/usefulness review, representative new captures and sustained S3 session-refresh qualification remain outside this completed local pilot. The older reserved production-workflow comparison is still incomplete; it was not continued or relabelled by these eight report-only requests.
