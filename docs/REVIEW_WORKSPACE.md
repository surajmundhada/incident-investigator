# Current local RAG review mode

The review workspace can now enable real local hybrid retrieval while leaving hosted inference disabled and cache off. Prepare the locked embedding artifacts as described in RETRIEVAL.md, then run:

```powershell
python scripts/review_workspace.py start --model-dir <absolute-path-to-prepared-minilm-directory>
```

The launcher validates artifact SHA-256 values against knowledge/embedding-lock.json, stores only the chosen local path under ignored work/, mounts weights read-only and indexes the reference corpus. Later start/stop/status commands retain this selection. No credential is copied from another .env. The API retains both artifact volumes when the embedding mount is enabled. Local paths and weights are excluded from release source.

With the isolated worker running, the connected onboarding/retrieval/export smoke is:

```powershell
docker exec ii-review-workspace-worker-1 python scripts/verify_workspace.py
```

This deliberately creates a new synthetic verification application, runbook revision, captured incident and local archive in this review database. It checks real retrieved guidance and immutable citation metadata, saved progress and archive checksum, with zero hosted calls. Do not repoint it at another stack. A completed evidence-only report is not an AI diagnosis.

## Qualification on 5 November 2026

The connected RAG check passed. A separately authorized six-episode development AI qualification stopped on its first provider request error: one start, zero returned usage records, no successful generated report, five episodes not attempted. The saved terminal investigation is an inconclusive fallback; its complete job status is not a successful model result. There was no retry or fallback. The original failed comparisons remain unchanged.

The new twelve-query retrieval diagnostic checks developer-authored natural-language questions against the same reference documents. Baseline semantic and hybrid each retrieved the expected document in all twelve top-five lists; strict AND lexical retrieval retrieved it in none. Semantic and hybrid had identical document reciprocal-rank results. This demonstrates the semantic path working for these questions, not new hybrid superiority, held-out generalization or report-quality improvement. See INTERVIEW_WALKTHROUGH.md and verification/interview-readiness-measurements.json.

---

# Review the integrated application

This separate local workspace runs the current feature branch against its own new PostgreSQL and artifact volumes. It does not rebuild, restart or migrate the original `incident-investigator` project. It deliberately uses evidence-only mode and local storage: no hosted inference, cloud credentials or AWS calls. Optional retrieval is not enabled in this review profile; the historical model/RAG studies remain separate evidence.

## Start and inspect

From the repository root with Docker Desktop running (Compose 2.24.4+ for `!override`), Python 3.12/3.13, and the README's locked Python development dependencies installed:

```powershell
python scripts/review_workspace.py start
python scripts/review_workspace.py status
python scripts/verify_review_workspace.py --output work/review-workspace/integration.json
```

The API is at `http://127.0.0.1:18011`. The script generates its own ignored database configuration without printing the password or altering `.env`. Migration 0009 is applied only in this new workspace. Starts preserve its existing generated password and volumes. The integration check inspects the actual named worker's Docker configuration before submitting any incident; changing only the client's environment cannot disable a worker's model access. It validates the exact project, running status, disabled inference, empty Gemini key and absent AWS environment.

If `integration.json` already exists, choose a new filename; the check never overwrites a recorded result. Running it again reuses snapshots/incidents through stable identities. It registers fixtures and writes local report/archive data, so do not repoint it at another application. It is hard-coded to the isolated API port.

Start the dashboard in a second terminal:

```powershell
npm --prefix frontend ci
$env:INVESTIGATOR_API_ORIGIN = 'http://127.0.0.1:18011'
npm --prefix frontend run dev -- --port 5174 --strictPort
```

Open `http://127.0.0.1:5174`. The backend override permits only an HTTP `127.0.0.1` origin without credentials/path/query. It is a Vite server setting, not a frontend secret. Ordinary startup still targets port 8001 when this variable is absent. Clear the variable before launching an unrelated ordinary dashboard: `Remove-Item Env:INVESTIGATOR_API_ORIGIN`.

## Three-minute recruiter demonstration

| Time | Show | Explain |
| --- | --- | --- |
| 0:00–0:30 | Applications: booking-example and external-online-boutique | Registered configuration pins service scope. Captures have explicit time/service coverage and provenance; the external excerpt is incomplete. |
| 0:30–1:10 | Completed booking report, original evidence, saved timeline | A durable job collected scoped evidence. This demo makes zero model calls and deliberately remains inconclusive. Historical AI output, if shown separately, must be labelled historical. |
| 1:10–1:50 | Prepare sharing copy; select omissions; preview, acknowledge, download | Original evidence stays local and unchanged. The reviewed checksum binds the delivered bytes; pattern redaction and a checkbox cannot guarantee privacy or authentication. |
| 1:50–2:20 | Archive sharing copy and wait for availability | This workspace uses local objects. The same delivery abstraction has an optional S3 adapter. Explain leases/checksums/reconciliation without presenting a local write as a live cloud upload. |
| 2:20–2:45 | Operations | Counts come from PostgreSQL; heartbeats are process observations. They do not prove a provider is available or grant permission to recover a job. |
| 2:45–3:00 | Evaluation tab and saved study limitations | Repeated-query cache latency improved locally; unique queries became slower. A completed AI comparison or general diagnosis-quality improvement has not been established. |

Use `RESUME_BULLETS.md` for the established measurements. Discuss the new controls as implemented engineering features, not evidence of better diagnosis.

## Interview questions for these additions

- Why database admission rather than Redis rate limits? Matching idempotent replay, rolling admission count and pending-job capacity are coordinated under the same database transaction. Redis remains disposable. This is a global workspace policy, not user authentication or a network perimeter.
- Why preview/checksum before export? A deterministic separate copy keeps evidence/reference positions intact and detects changed content between review and delivery. Hashes do not prove a human reviewed the bytes or that all personal information was removed.
- Why policy flags in the object key? Reconstruction can reproduce the same omission policy and verify the original hash without changing the original report or silently substituting another export.
- Why separate heartbeats? Long model/tool calls should not make an idle main loop appear dead. The diagnostic thread is independent of job ownership and fencing; only the existing lease protocol controls writes.
- What remains limited? No API authentication, public deployment, per-user quotas, comprehensive secret detection or independent semantic review. Original evidence may contain sensitive content. Keep all ports on loopback.

## Stop without deleting data

Stop the dashboard with Ctrl-C. Stop only these containers with:

```powershell
python scripts/review_workspace.py stop
```

No volume or file deletion is part of this workflow. If port 18011 or 5174 is occupied, stop the conflicting review process deliberately; do not silently take over another service.
