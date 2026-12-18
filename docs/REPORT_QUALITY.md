# Report citation quality and its limits

## Current source versus saved results

New work uses evidence-report-v2, structured-report-v2 and structured-report-review-v1. The original successful dashboard report remains evidence-report-v1, with its original prompt, review policy and 4,538 reported tokens. It has not been rewritten, regenerated or promoted to a v2 result. A later, separately approved eight-start v2 replay comparison completed with documented limits; see REPORT_COMPARISON_RESULTS.md. The completed v1 allowance was not reused.

The default remains a useful code-generated report with hosted analysis disabled. The native tool agent keeps its own workflow/review versions. The v2 change applies to the optional report-only path; retrieval ranking, cache defaults, evidence acquisition limits and historical studies are unchanged.

## What changed

The report prompt asks for one record or one correlated request per observation. A propagation claim should cite the downstream response, caller dependency result and caller completion for that request. The existing five-reference bound stays: narrow or split a compound claim instead of dropping a necessary citation. The summary must not strengthen a hypothesis into a proven underlying cause. Uncollected and unavailable sources remain different states.

Code adds advisory findings using only each observation's references or each hypothesis's supporting references:

| Hint | Selected condition | Important limit |
| --- | --- | --- |
| Request comparison | A same-request phrase lacks two distinct directly cited records sharing an ID | Two rows sharing an ID still do not prove causality or ordering |
| Multiple-request coverage | A both-requests phrase cites fewer than two IDs | Other ways to phrase plural claims can escape this narrow pattern |
| Named request | A 32-hex request ID in a field is absent from its citations | Does not interpret arbitrary non-hex IDs in prose |
| Uneven request sources | Multiple cited requests have different service coverage within that field | Uneven coverage can be intentional; this is not a rejection |

Duplicate links do not count as two records. References in other fields cannot fill a field's gap. Existing timeout/success-only hints are retained. All messages are application-owned, bounded and rendered as inert text by the existing Review findings card.

These checks neither add citations nor rewrite/reject an otherwise accepted draft. The report remains available for review, and no extra provider request is made. A code-owned limitation explains that a failure boundary alone does not establish its underlying trigger and the application has not independently verified that cause. Absence of hints is not a semantic pass: equal service coverage can still omit a required completion record, and unsupported causal prose can remain. This limitation has an explicit regression example.

## Checkpoint compatibility

Completed v1 checkpoints return their saved report unchanged. Pending v1 model reservations stop as unknown without reissuing a request, retaining original workflow/prompt/review identity. An unfinished nonpending v1 collection stops on configuration change rather than continuing under the new prompt. New checkpoints pin the report review policy in addition to prompt and security metadata. Historical native-agent checkpoints are not reinterpreted.

## Reproduce the offline review

From the repository root, after installing the documented Python dependencies:

```powershell
python -m pytest tests/test_reporting.py tests/test_structured_report_review.py tests/test_report_review.py -q
python scripts/review_saved_report.py work/reliable-report/dashboard-plan-v1/result.json --output work/new-offline-review/result.json
```

The second command requires a local saved API investigation JSON; that private source file is deliberately absent from a clean clone. Substitute your own saved structured report. The command never uses provider credentials, network access or a database. It writes only a new ignored file, reports fixed hints and a SHA-256 input digest, and never overwrites its source or prior review. It is a self-review aid, not an independent reviewer.

On the already-seen successful v1 result, the new offline checker identifies the same-request gap in observation 2 and uneven source coverage in hypothesis 1. This reproduces known development findings, not an improvement measurement, a new generation, or independent validation. The original report and its original empty flags remain unchanged.

A separately frozen hosted comparison is described in REPORT_COMPARISON_PROTOCOL.md. Its execution is not authorized by this local work.
