# Latest recorded outcome

The 6 November GPT-OSS 120B dashboard run completed in one request with 4,745 reported tokens. Initial collection supplied four checkout records and six RAG passages; the model made no additional tool lookup. It stated that the downstream payment boundary was implicated and the underlying cause remained unconfirmed. See verification/gptoss-dashboard-demo-v1.json. The accepted saved report is a single controlled example, not a multi-step demonstration or comparative result. The earlier Qwen two-start run remains partial and preserved. Both approvals are finished; do not reuse remaining capacity. The normal credential-free worker is restored.

# One selected dashboard AI investigation

## Why this mode

The ordinary review worker stays credential-free and inference-disabled. For a controlled demonstration, pause that worker while idle, submit an incident through the real dashboard and run a one-off agent worker for exactly that queued investigation ID. This avoids enabling an unrestricted AI queue or consuming unrelated cases. It reuses PostgreSQL admission, leases/fencing, checkpoints, scoped captured evidence, real RAG and the existing graph; no migration or second queue is added.

## Bounds and ownership

- One approved queued incident, tied to the prepared already-seen controlled snapshot, shopping-demo/local/demo-v1/checkout and its configuration revision. No untouched capture or fault label is opened.
- At most two model-request reservations in the job's persisted graph state; six tool starts, 120 active seconds, 32,000 serialized input bytes/request, 64,000 aggregate bytes, 2,048 requested output tokens/request and 4,096 aggregate requested output tokens. Stop before another call after 16,000 reported tokens; this threshold cannot prevent a returned call crossing it.
- Sixty seconds between completed calls and the next request preparation accommodates the documented Free-plan token limit, but cannot guarantee quota availability. Time spent waiting counts toward the episode's wall-time budget. The graph rechecks its lease and time after request preparation and before reserving/sending, so cancellation/ownership loss during pacing prevents that send.
- A provider/transport/unknown outcome or rejected final draft stops the graph; no automatic retry, repair or provider fallback. A partial/inconclusive report remains a valid terminal workflow outcome, not a fully accepted model report.
- The one-off worker receives only its explicitly generated DB/Groq configuration. API/uploader/regular worker get no provider key. No AWS credentials, S3 SDK mounts or host .aws files are supplied. Credentials stay in ignored work/ and are never command-line values or printed.
- PostgreSQL is authoritative for job ownership and per-job call reservations. An exclusive local owner file prevents an operator command from silently running another selected job under that demo plan; it is not a tenant boundary or account billing cap.

## Procedure

After source/tests are verified, prepare a NEW ignored directory:

```powershell
python scripts/manual_demo.py prepare --directory work/manual-demo/session-v1
```

Preparation validates locked weights/capture bytes and the locally confirmed qualified Groq configuration, builds an agent image without credentials, uploads the controlled capture through the real API and verifies there is no active review work. It creates an ignored private worker.env and a source/image-pinned plan, then pauses ONLY the regular ii-review-workspace worker. It starts no model call and submits no incident. The API, frontend, PostgreSQL, RAG and local archive services remain running. Other submissions will queue until the normal worker is restored.

In http://127.0.0.1:5174/ choose New investigation, shopping-demo/local, captured source controlled-demo-recording.jsonl and service checkout. Use a neutral symptom such as Checkout errors and describe the observed behavior. The capture supplies its time window; do not invent incident causes. Submit ONCE and note the investigation ID. The pending state is expected while the regular worker is paused.

Only after explicit approval of this separate two-start Free-plan demo, the operator runs:

```powershell
python scripts/manual_demo.py run --directory work/manual-demo/session-v1 --investigation-id <queued-id> --approved-two-start-free-demo
```

The operator checks exact snapshot/configuration/service and queued state, atomically reserves the single demo owner, then starts an immutable-image one-off worker with an exact investigation-ID claim filter. Its result/events appear in the real dashboard. Native Toolset decisions remain model-selected and scope-checked; unlike the earlier eager report qualification, this starts with caller logs and runbooks. It does not guarantee the model will select a useful tool or finish within two calls.

The one-off container exits after that selected job and is retained for inspection. The regular evidence-only worker restarts only after the selected job is terminal. A process error or unknown/nonterminal outcome leaves it paused; do not automatically rerun. Inspect/cancel/recover deliberately before restoration. A safe explicit restoration command is:

```powershell
python scripts/manual_demo.py restore --directory work/manual-demo/session-v1
```

Restoration refuses a reserved demo without a result or a nonterminal result. No files, containers or volumes are deleted. Repeated demonstrations require a new plan and separately approved cap; an existing owner file is never removed to reuse a budget.

## Qualification versus comparison

A dashboard demonstration verifies the deployed flow and failure behavior. It does not establish comparative quality, independent usefulness, calibrated confidence or incident-resolution speed. Preserve provider errors, rejected/partial reports, tokens, timing and code/corpus/model identities. Do not pool it with original studies or silently reuse their remaining budgets. No paid fallback or billing change is authorized by preparation.
