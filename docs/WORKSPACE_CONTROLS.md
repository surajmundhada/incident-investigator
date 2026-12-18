# Workspace controls

Implemented locally on the codex/workspace-controls branch. These additions preserve the local-only, unauthenticated boundary. They do not establish provider billing limits or comprehensive privacy detection.

## Reviewed sharing copies

A terminal investigation now offers Preview sharing copy. Defaults omit the incident title/description and retrieved runbook passage bodies; log messages remain present after recognized-pattern credential redaction unless explicitly omitted. These omissions concern the selected fields: paraphrases, names, identifiers or copies elsewhere in report prose may remain. Review the entire preview before sharing.

The preview is a separate deterministic JSON copy, not a rewrite of database evidence. Log record positions and evidence/reference IDs are preserved; omitted text is marked rather than deleting records. References still identify the original local investigation and may not be independently verifiable from the sharing copy.

Endpoints:

- POST /api/investigations/{id}/sharing-preview accepts strict omission options and returns content, byte count, SHA-256, options and archive configuration availability. It never calls storage/provider services.
- POST /api/investigations/{id}/sharing-download recomputes the copy from the same options and checks expected_checksum. A mismatch returns 409 and requires another preview. Response bytes match the preview and use no-store.
- POST /api/investigations/{id}/sharing-archive admits those same reviewed bytes through the existing leased local/S3 uploader. It never provisions AWS resources. Existing raw archives remain separately available and labelled original.

The browser requires an explicit review acknowledgement before download/archive and clears the preview when options change. A checksum is a content-consistency check, not authentication or proof that a human reviewed it; the API remains unauthenticated. The policy/version and omission flags are encoded in a dedicated object-key segment so missing-spool reconstruction regenerates the same copy without adding sensitive data or a new artifact column. Reconstruction still verifies the original checksum and fails closed if a policy change prevents exact reproduction. The application name cannot be confused with a policy segment. Existing archives are not retroactively sanitized.

## Admission and request limits

The API accepts at most ADMISSION_MAX_PENDING queued/running jobs (default 100) and ADMISSION_PER_MINUTE newly admitted incidents in a rolling 60-second window (default 60). Both settings are positive integers capped at 10000. Settings are supplied to the API by Compose. API processes sharing a workspace must use consistent settings and synchronized clocks. API processes sharing a workspace must use consistent settings and synchronized clocks. They apply to the whole local database workspace, not per IP/user; a client can consume that shared allowance. They are submission controls, not a provider account spending guarantee.

PostgreSQL uses a schema-scoped transaction advisory lock around idempotency recheck, capacity/rate counts and incident/job insertion. Lock waits are bounded by a two-second lock timeout and statements by five seconds. Exact matching retries return the previous admission before consuming capacity; mismatched key reuse remains a conflict. Cancellation frees pending capacity but does not erase the new-admission count from the rolling window. The incident timestamp index supports window counting. SQLite preview uses BEGIN IMMEDIATE for serialized writes; it is not evidence for PostgreSQL behavior.

Manual and normalized alert rejections return 429 with Retry-After. Native Alertmanager batches retain per-alert commits/results: admitted items stay admitted, limited items include retry guidance, and exact batch retries reuse earlier admissions. No retry is scheduled automatically. Database errors return a generic 503 without SQL/connection details. Counts record successful admissions; invalid input does not consume a persistent admission slot.

ASGI middleware bounds every mutation body before FastAPI parses JSON, including streamed bodies without Content-Length. Default limit is 64000 bytes; snapshots retain 1000000, runbook publication 1100000, normalized alerts 16000 and native Alertmanager 64000. Existing endpoint schema/stream checks still apply. This buffers at most the endpoint byte limit per request; it is not a global connection/concurrency limit or a slow-client timeout. Oversized bodies can be rejected before webhook authentication, without parsing their contents.

## Operations dashboard

Operations displays queued/running/terminal counts, oldest queued-job age, expired running leases, archive counts/oldest backlog and database-derived completed durations/provider-protocol stop counts. Durations include queue time. Report-based stop counts omit errors that never produced a persisted report and do not measure account usage or spending.

GET /api/diagnostics/operations is read-only with no-store. It queries retained database state and performs no Redis, provider, evidence-source or object-storage probes. Counts cover retained metadata, including inactive archive backends. Values can change between statements; this is an operational observation, not an atomic admission decision.

Worker, uploader and indexer entrypoints record opaque process IDs and database heartbeats every five seconds during their work. Recent means observed within 20 seconds; stale does not prove process death and recent does not establish readiness. Clean shutdown records stopped when the heartbeat thread has exited. Heartbeat failures do not grant/revoke job ownership and log only a generic warning. Existing lease fencing remains the correctness boundary. Preview-only worker threads are not included.

The page polls every five seconds and clears old values on error. It shows the newest 50 heartbeat rows observed in the last 24 hours and marks truncation. Historical heartbeat rows are retained; automatic cleanup is deferred. No hostnames, connection URLs, credentials, raw evidence or free-text provider errors appear in this response. Runtime process credentials/network/database access remain trusted local boundaries.

## Migration and verification

Migration 0009 adds runtime_heartbeats and the incident-created-at index. Apply it only as part of an explicit rebuild/migration of the intended local stack, with a backup of valuable data. This work does not migrate the original running application. Existing evidence/results are unchanged. Downgrade removes diagnostic heartbeat observations and the added index; it is not run against user data during feature verification.

Tests cover exact preview/download/archive bytes, recognition/omission behavior, preservation of original evidence, policy-key reconstruction, changed-content rejection, atomic PostgreSQL admission races, replay exemptions, rolling windows, request byte limits, private-data exclusion, heartbeat freshness/shutdown and read-only browser views. Test cloud backends are contract doubles; no hosted-model evaluation or live S3 request is made. See STATUS.md for actual results and any skips. Frozen historical model evaluations are not rerun or relabelled for these source changes.

## Verified checkpoint

Full isolated Linux/PostgreSQL/Redis/SDK suite: 309 passed, no skips ([captured output](verification/workspace-controls-backend.txt)). Browser suite: 20 passed in headless Edge, including sharing-copy download bytes and stale operations-state removal. Build, Prettier, Ruff and 96 historical metric/frozen-input checks passed. A synthetic live HTTP check confirmed identical preview/download/local-archive bytes, unchanged original evidence, observed worker/uploader heartbeats, 413 for an oversized request and no-store diagnostics, with zero model calls. The local indexer entrypoint also ingested the locked corpus and recorded a stopped heartbeat. Desktop/mobile review found no page errors or horizontal overflow. No live S3 request, hosted evaluation, original-runtime migration, commit or push was performed.

## Verified checkpoint

Full isolated Linux/PostgreSQL/Redis/SDK suite: 309 passed, no skips ([captured output](verification/workspace-controls-backend.txt)). Browser suite: 20 passed in headless Edge, including sharing-copy download bytes and stale operations-state removal. Build, Prettier, Ruff and 96 historical metric/frozen-input checks passed. A synthetic live HTTP check confirmed identical preview/download/local-archive bytes, unchanged original evidence, observed worker/uploader heartbeats, 413 for an oversized request and no-store diagnostics, with zero model calls. The local indexer entrypoint also ingested the locked corpus and recorded a stopped heartbeat. Desktop/mobile review found no page errors or horizontal overflow. No live S3 request, hosted evaluation, original-runtime migration, commit or push was performed.
