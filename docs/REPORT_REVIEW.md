# Report review and partial observations — workflow v7

## What changed

The already-seen Groq development qualification produced a structurally valid v5 report but assistant review found three issues. Prospective bounded-investigator-v6 adds a narrow direct-citation guard, code-owned review hints and corresponding report UI. The approved original output remains unchanged and attributed to v5. This is a development-selected correction, not tuning against held-out cases or evidence of a measured generation improvement.

| Finding | Prospective behavior | Boundary |
| --- | --- | --- |
| A compound hypothesis mentioned inventory returning 200 without direct inventory references | Reject an explicit reviewed service + response/log verb + status phrase unless the field's own references contain that status from the appropriate service/dependency role | Limited phrase patterns, not general entailment, entity recognition or comprehensive compound-claim coverage |
| A short service duration was used to rule out a timeout generally | Add timeout_exclusion_needs_review to matching unqualified exclusion phrases | Advisory pattern; context/negation coverage is incomplete and a reviewer must assess the actual claim |
| Healthy inventory behavior was placed in hypotheses | Flag hypotheses citing only 2xx/non-ERROR responses | Advisory, because successful-but-slow requests can legitimately support a latency hypothesis |

The named-status guard distinguishes a caller's dependency-status record from that caller's own HTTP response. A payment 503 observed in checkout's dependency field can support Payment returned HTTP 503; it cannot alone support Checkout returned HTTP 503. Payment logged HTTP 503 requires an actual payment-service record. Matching requires the exact reviewed service identifier; a service ID prefix does not match a longer hyphenated ID. This remains a narrow consistency rule, not proof of causality.

Prompt instructions now ask for narrow hypotheses, healthy-neighbor observations and qualified timeout reasoning. The existing typed schema and five-reference bound remain unchanged. Unknown underlying causes must remain unknown. The workflow version and prompt hash change prospectively; historical scores/results are not relabeled.

## Code-owned hints

agent/review.py produces bounded fixed-code/message flags from the validated draft and saved evidence. They are added to the saved report with review_policy_version=report-review-v1 after the model draft is processed. Model-supplied review_flags are forbidden by the strict draft schema. The model cannot suppress a code-owned finding by returning an empty flags list.

The dashboard shows Review findings with the affected field and fixed explanation. It renders text inertly, using the approved shared card/typography; it does not rewrite the report or silently remove a hypothesis. A job's Complete status remains workflow state, not proof that a report is correct. No flags also does not imply a semantic pass. Full semantic review is still required.

A direct-reference rejection stops the existing workflow with invalid_model_action; it does not automatically retry the provider, spend more tokens or repair the draft. Future qualification records retain the declared function action before downstream validation so rejected outputs can be inspected locally, without retaining reasoning text. Original incident privacy limits still apply.

## Offline verification and limits

The existing v5 controlled report was rechecked locally: the v6 named-service guard rejects its incomplete direct citation; the two other review hints identify the timeout phrase and successful-status hypothesis. The original bytes and old qualification outcome are unchanged. Source hash and findings are in verification/report-review-v6-development.json. This check used zero hosted calls and is not a new successful v6 model report.

Tests include crossed service/status references, compound citations, dependency versus caller response ownership, exact service-name boundaries, negated timeout exclusions, slow successful calls, retained evidence and model attempts to supply their own flags. Browser verification covers visible/inert findings and mobile overflow. These are selected deterministic checks, not independent semantic certification.

Any v6 hosted qualification needs a separately approved cap and a new output directory. Earlier successful or failed budgets cannot be resumed. After final verification the separate review backend was rebuilt at v7 with hosted inference disabled and no provider key in the worker. The original runtime is untouched. The versioned model qualifications below retain their original v5/v6 scope; there is no live v7 model qualification.

## Separately approved live v6 qualification

One new Groq request returned a draft using 7,650 reported tokens (5,825 input, 1,825 output, zero reasoning). It did not complete a validated report: v6 rejected the hypothesis for mentioning inventory's 200 without a matching direct citation in that field. Seven observation fields passed the narrow checks. The separate healthy-inventory hypothesis and categorical timeout-exclusion phrase were absent in this particular draft, but no quality improvement is inferred from one sample. Advisory flags were empty and the direct-reference guard still failed, demonstrating why no hints is not a semantic or validation pass. The declared action is retained in the ignored qualification record, with no hidden reasoning. No automatic repair call or retry occurred. verification/groq-v6-qualification.json records the result.

## Workflow v7: preserve checked observations after final-draft rejection

The live v6 result showed why rejecting the whole report is unhelpful: all seven observations passed narrow checks, but one compound hypothesis failed. Prospective v7 retains only independently checked observation fields in an explicitly agent_partial/inconclusive result. It discards the model summary, all hypotheses, suggested checks and runbook claims from the rejected final draft. A fixed application summary and final_draft_rejected review flag explain the limited output. It never adds missing citations, rewrites a model claim, accepts a cause, retries the provider or changes terminal invalid_model_action.

Partial observations and rejection state are lease-fenced checkpoint fields. The graph can resume the completed checkpoint without another model call. Success-only/timeout advisory hints still apply to retained observations. Neither retained fields nor absence of hints establishes semantic faithfulness. The policy is report-review-v2, with prospective workflow bounded-investigator-v7; v5 and v6 results retain their original identity. The prompt remains the v6 candidate prompt.

An offline replay of the recorded v6 response retained seven observations and zero hypotheses under v7, with zero new hosted calls. This is not a live v7 diagnosis or a newly accepted final report. Source hash and outcome are in verification/report-retention-v7-replay.json. Tests cover mixed valid/invalid observations, no prose/reference repair, inconclusive output and checkpoint resume with no additional provider call.
