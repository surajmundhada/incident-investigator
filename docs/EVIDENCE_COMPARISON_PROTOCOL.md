# Dependency evidence comparison v1

This is a new prospective development protocol for bounded-investigator-v8, not a continuation of stopped Gemini/Qwen studies. Freeze it with `scripts/evidence_comparison.py --freeze --output work/<new-plan>` before any hosted execution. The runner currently implements only preparation and scripted simulation; it cannot start hosted inference. All proposed caps below require separate approval and a qualified hosted executor.

## Question and methods

Does deterministic dependency collection add useful evidence beyond caller logs plus RAG, and does model-selected tool use add anything beyond that simpler automation? Include eager permitted-service collection as a strong baseline. This is not a codebase-scanning comparison.

Use only the two already-seen development captures 129a2744bd47467ab2ca1f7df457a860 and a2783e843d9b4864a9f9f913a1466de2. Verify their original capture-lock digests. Do not open reserved held-out capture contents or supply fault labels to providers. These correlated controlled cases do not establish generalization.

| Method | Initial evidence | Automatic dependency policy | Model actions |
| --- | --- | --- | --- |
| initial_logs | Caller logs | Disabled for comparison | One final report |
| initial_rag | Caller logs and frozen caller guidance | Disabled for comparison | One final report |
| deterministic_rag | Same as initial_rag | Bounded, at most two services | One final report |
| eager_rag | All permitted service logs and same guidance | Disabled for comparison | One final report |
| bounded_agent | Same as initial_rag | Same bounded policy | At most two requests with scoped tools |

All arms share incident wording, reviewed configuration, snapshot/time window, source version, model `groq:openai/gpt-oss-120b`, prompt, declaration schemas, validators and evidence presentation limits. Initial evidence differs only as specified. The first four arms must enforce finish-only behavior in code and provider tool choice. Baseline disabling is an evaluation-only constructor setting stored in the checkpoint; it is not a UI/runtime switch. Resume with a different policy stops.

Freeze one nonempty available caller-guidance bundle from a fixed neutral query (`checkout errors dependency troubleshooting`) on the local baseline retrieval endpoint. Store its revision, content and digest. All RAG arms receive that identical bundle in both cases. This deliberately controls initial retrieval variation; it is a workflow comparison, not a new retrieval-ranking benchmark. Further active retrieval must remain pinned to that revision and be counted separately; a future hosted executor must reject changed corpus revisions or unsupported frozen retrieval instead of substituting current results.

## Pins and lifecycle

The new plan includes source hashes for backend code, the runner and supporting scripts, the protocol, selected captures, prompt hash, reviewed configuration revision and full guidance digest. Verify them before simulation/execution. Do not accept a protocol change after seeing outputs. Freeze a new plan after intentional source changes and before any new requests. Do not overwrite, resume or repeat stopped model phases. Use a new ignored output directory; each call's reservation, returned action, status, known usage and unknown outcome must be preserved.

Historical `value_comparison.py` and `development_evaluation.py` executions are blocked under the changed workflow to prevent reusing their old authorization/protocol. Their existing result files are untouched.

## Proposed future hosted cap - NOT authorized

Ten planned episodes: five methods across two cases, at most twelve provider starts total (one per one-shot arm, at most two per agent arm). Up to 32,000 serialized input bytes and 2,048 requested output tokens per start; 384,000 aggregate input bytes; stop before the next call at 80,000 reported tokens. Each episode has six total tool starts and 120 active seconds. Sixty seconds must separate provider requests; recheck ownership/time after waiting and before reservation/sending. Waiting counts against the episode budget. A response may cross a reported-token stopping threshold; this is not an account billing guarantee.

Stop the entire future batch on the first provider, quota, server, transport, unknown-outcome, invalid final-output or budget error. No retry, repair, automatic model switch, paid fallback or billing change. Preserve unattempted episodes in the ten-row denominator. A separate one-request v8 policy qualification can precede this batch only under its own explicit approval; it is not a batch episode or permission to reuse a leftover request.

## Outcomes and review

Record initial reads, policy-selected reads and model-selected reads separately; their started counts must sum to total tool starts for fresh checkpoints. Also record provider starts, known/unknown usage, request bytes, truncation, empty/unavailable/uncollected source states, returned model version, completion/partial/error status and actual wall time including acquisition/pacing. Mechanical citation/ownership checks are not semantic support checks.

A disclosed reviewer must assess each observation and hypothesis against its own citations, separate failure location from underlying cause, and assess appropriate abstention/missing evidence. Record reviewer relationship and unreviewed fields. No diagnosis quality, root-cause success, resolution-time improvement or agent-superiority claim is allowed from simulation or mechanical coverage alone. If deterministic/eager collection matches active tools with fewer requests, report that result plainly. No ranking or prompt tuning is selected from this development comparison; later independent evaluation needs a separately frozen dataset/protocol.

## Reproduction without hosted calls

```powershell
python scripts/evidence_comparison.py
python scripts/evidence_comparison.py --freeze --output work/evidence-comparison-v1/plan
python scripts/evidence_comparison.py --simulate work/evidence-comparison-v1/plan/plan.json --output work/evidence-comparison-v1/simulation
```

Freeze performs one local retrieval POST and reads only selected capture contents. Simulation reads its frozen bundle and captures, uses isolated SQLite and scripted decisions, and never uses credentials, calls a provider or fetches live logs. Its read counters verify control flow only. Its synthetic zero token values are not a token benchmark. Do not present scripted finished reports as successful AI diagnoses.

The optional prospective one-request command is `python scripts/qualify_groq.py --evidence-mode policy --model openai/gpt-oss-120b --output-tokens 2048 --output work/<new-qualification>`. Without `--execute` it prints limits and makes no call. Live use additionally requires private credentials, Free-plan confirmation and a new explicit user approval. It starts with caller logs and RAG, lets the code policy acquire dependencies, and allows one finish-only model request; it does not test model-selected tools or establish comparative benefit.
