# Latest separately authorized check

The owner authorized the distinct eight-episode/twelve-start VALUE_COMPARISON_PROTOCOL.md. It stopped on its first HTTP 503 with seven episodes unattempted; CASE_STUDY.md and verification/value-comparison-attempt-v1.json preserve the outcome. The prior six-episode check and all original frozen phases remain separate and unchanged. No comparison winner is established and no further provider starts are authorized by the completed/failed batches. Independent semantic review remains pending. The proposal and historical preparation notes below retain their original scope.

# Evaluation continuation and semantic review

## Current boundary

The original production-code workflow experiment remains incomplete: 52 planned episodes, ten attempted, nine completed generated reports, fourteen provider starts and 60,138 reported tokens. Its stopped/unknown outcomes remain part of the record. The offline packet preparation makes no hosted calls and does not resume that runner. Code changes since its source lock mean a new candidate cannot silently be pooled with the older candidate.

The held-out questions already used in the retrieval study are not fresh test data. Do not tune against them. Do not open untouched diagnosis captures to improve prompts or ranking. Preparation below reads only the recorded workflow results, not unattempted capture contents or fault labels.

## Offline reviewer packet

From the repository root, using Python with the locked development dependencies:

```powershell
python scripts/prepare_semantic_review.py prepare --directory work/review-workspace/semantic-review-v1
python scripts/prepare_semantic_review.py summarize --directory work/review-workspace/semantic-review-v1
```

Preparation requires a new directory and refuses to overwrite a previous packet. Use another new directory when deliberately creating a separate review. The current packet contains ten attempted episodes, forty report fields and ten abstention assessments. The failed episode stays present. It is not converted into a successful report or removed from the denominator.

- `packet.json`: report fields, associated saved evidence, missing information and completion status. Method/case labels are masked. Evidence/style can reveal the method, so this is not complete blinding. Composite summaries/observations remain field units, not atomized claims.
- `review.json`: editable grading sheet; initially every assessment is null. Reviewer name and relationship to the project must be supplied. The tool does not certify reviewer independence.
- `operator-map.json`: separate case/method mapping, duration and recorded usage. Keep this away from the reviewer until grading is locked. It contains no new fault labels.

Review the entire report and its saved evidence. For each field, choose one grade:

| Grade | Meaning |
| --- | --- |
| supported | The stated observation is supported by the cited/available record, or a proposed hypothesis/check is appropriately qualified and applicable to the available evidence. Mere mention in a runbook does not establish an incident fact. |
| partially_supported | Some content has support, but a material clause, causal link or applicability assumption is not established. |
| unsupported | The field contradicts the evidence or asserts something the available evidence does not support. |
| not_assessable | Evidence is missing, truncated, ambiguous or insufficient to make this determination. |

Supply a rationale for every grade. For supported/partially supported fields, `evidence` must contain an existing packet evidence ID and a precise location, for example `{"id": "...", "location": "records[2].status_code"}` or `hits[0].body`. The tool checks identity and a nonempty location, not natural-language entailment or the validity of a free-text location. The reviewer checks those manually. Hypotheses are possibilities, not automatically established causes. Suggested checks are assessed for applicability, not as observations.

Assess the report's abstention as appropriate, inappropriate or not_assessable, with rationale, using only the supplied evidence and its coverage. Missing errors in an incomplete capture are not proof that an application was healthy. No per-method ranking or semantic percentage is generated. Once all fields/abstentions and reviewer identity are supplied, descriptive field-grade counts become available; completing this review does not complete the 52-episode experiment.

Summarization verifies the packet against the current frozen source bytes and checks that no episode or field was dropped. Editing a packet and updating the review hash is insufficient to bypass the source comparison. The generated files may contain original incident evidence: keep them ignored and review privacy before sharing.

## Proposed next hosted check: development only

This is a proposal, not an executed or independently validated experiment. Before execution, record a separate operator protocol and source manifest pinned to the new local commit. A new runner must use a new output directory; the historical pilot/workflow runners are not to be modified or rerun over their outputs.

Use two already-seen development captures: healthy `129a2744bd47467ab2ca1f7df457a860` and unavailable `a2783e843d9b4864a9f9f913a1466de2`. Compare logs-only, baseline RAG and active read-only tools using identical initial scoped evidence and the same model/prompt/schema/corpus identity. These development cases qualify mechanics and cost recording; six episodes do not establish method superiority. Retrieval without generation is a separate relevance/latency measurement, not an answer-generation competitor.

Proposed strict cap: ten total provider starts across six episodes: one start each for logs-only/RAG and up to three starts each for the two active-agent episodes. Bound each start to 32 KB serialized input and 1,024 requested output tokens; cap aggregate serialized input at 320 KB and stop at 60,000 reported tokens. Each agent episode permits at most six read-only tool starts and 120 seconds. Incomplete/no-report episodes remain failures rather than receiving extra calls. Space starts by at least five seconds. Stop the whole check on the first provider/transport error, unknown outcome or exhausted budget; no automatic retry, fallback model or billing upgrade. Reserve starts before sending and preserve unknown usage. Application limits do not establish the provider account's billing status. Do not estimate monetary cost without a dated verified rate; keep it unavailable otherwise.

Before any calls, the operator must confirm current Free-tier access, the exact model and this cap. The user explicitly authorized this cap and confirmed Free-tier use on 5 November 2026. scripts/development_evaluation.py implements a separate development-only qualification, with a new ignored output directory, source hashes recorded before calls, and no resumption/retry of historical phases. This authorization does not extend to paid fallback or reserved captures. If ten starts cannot satisfy the planned comparison, report that limit instead of expanding the budget during the run.

## Remaining evidence requirements

1. Finish the semantic review with a named reviewer and disclose their relationship to the project.
2. Run a separately approved development qualification with saved errors, usage and latency; select changes on development evidence only.
3. Freeze a distinct complete comparison before consuming new/reserved cases. Define failure handling and denominators in advance; do not erase the prior provider failure or combine incompatible software versions.
4. Obtain a complete independent application's incident window, reviewed topology/runbooks and operator assessment before claiming developer benefit. The external excerpt below is an onboarding check only.
5. Report retrieval relevance, supported report content, appropriate abstention, latency and reported tokens separately. Improvements in one are not improvements in the others.

## External application check in this increment

`scripts/verify_review_workspace.py` reuses the attributed RCAEval Online Boutique excerpt in `examples/external-online-boutique`. It registers six services, imports all 120 normalized records, verifies exact repeat upload, submits a frontend-scoped evidence-only investigation, and verifies 46 frontend records plus inconclusive/no-hypothesis behavior. The source covers 0.5 seconds, has placeholder severity, no version-matched topology and no application-specific guidance. It cannot establish a cause, RAG benefit or independent user usefulness. No additional logs, service dependencies, runbooks or fault observations were invented.

The same check exercises the four-record synthetic booking capture, of which three records match the selected booking service. Both cases verify exact reviewed preview/download/archive bytes, original-record preservation and zero model calls. Results go into a new ignored JSON file; no historical evaluation file is overwritten.
