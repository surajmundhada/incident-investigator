# AI Incident Investigator

> **Reviewed local release candidate.** Dependency findings were addressed and the updated Python/npm audits and local regression checks pass. See [remediation and limits](docs/DEPENDENCY_REMEDIATION.md). This candidate has not been pushed or published.

The default workflow now creates an evidence report with cited log observations, a timeline and runbook links without a generative LLM. Optional one-shot structured AI reporting is disabled by default; one separately approved controlled dashboard run completed, with citation limitations recorded in the verification notes. The previous tool-using agent is experimental. Current source is evidence-report-v2. The saved dashboard example is v1; a separate eight-episode v2 captured-replay comparison completed with citation/semantic limits. See [measured comparison results](docs/REPORT_COMPARISON_RESULTS.md). See [report workflow and limits](docs/RELIABLE_REPORTS.md) and [citation review](docs/REPORT_QUALITY.md). Historical measurements and saved demos retain their original versions.

AI Incident Investigator gathers scoped logs and versioned runbooks into a saved evidence report with a timeline, citations and missing-source information. Optional structured AI analysis proposes reviewable hypotheses; a bounded tool-using agent remains experimental. PostgreSQL stores incidents, durable jobs, observations and reports; optional Redis caches retrieval, and optional private S3 stores report exports.

> **Local-only and unauthenticated. Do not expose the API, dashboard or demo controls to a network.** Keep the supplied loopback bindings. This is a local portfolio application, not an AWS-hosted service. Only the optional S3 integration uses real AWS storage; it is disabled in the quickstart. The security review was an author/AI-assisted self-review, not an independent audit. Original incident text and live/legacy evidence may remain in local database records and original exports despite outbound model redaction. A separate sharing copy is available for review; it cannot detect every secret or personal detail. Never publish your runtime data or assume an export is sanitized.

Inspired by [Aurora](https://github.com/Arvo-AI/aurora) and [HolmesGPT](https://github.com/HolmesGPT/holmesgpt). This is an independently developed focused application, not a fork. These projects are architectural references; their capabilities are not claims about this implementation.

![Local workspace](docs/assets/overview.png)

[Evidence report walkthrough (WebM)](docs/assets/evidence-report-walkthrough.webm): actual local UI, controlled captured logs, runbook navigation and verified local/sharing exports. AI was disabled during this recording.

[Understand the project end to end](docs/PROJECT_WALKTHROUGH.md) and use the [interview demo checklist](docs/DEMO_CHECKLIST.md).

[Saved actual JSON report (WebM)](docs/assets/json-report-walkthrough.webm): one approved GPT-OSS 120B request, 4,538 reported tokens, controlled captured data. The recording is read-only. [Claim-level review and limits](docs/verification/json-dashboard-report-v1.json).

[Saved-workspace walkthrough](docs/assets/demo.webm): a previously saved report and operator views, without a new model request.

[Accepted GPT-OSS saved-report walkthrough](docs/assets/gptoss-saved-report.webm): read-only recording of one real controlled dashboard result. It completed in one request using initial logs and RAG; no additional model-selected tool was used. Earlier failures and quality limits remain in [current feature status](docs/FEATURE_STATUS.md).

Local release-candidate scope and exact verification: [candidate checklist](docs/verification/RELEASE_CANDIDATE.md). Historical source-release counts are preserved separately; this candidate does not imply remote CI or public hosting.

## Features

- Versioned application/service registration, bounded captured-log onboarding and Markdown runbook publication.
- Atomic incident/job admission, idempotency keys, leased workers, fenced state writes, cancellation and replayable persisted progress.
- Application/release-scoped PostgreSQL full-text plus exact pgvector retrieval, reciprocal rank fusion and immutable passage references.
- A default deterministic evidence report, optional one-request structured AI analysis, and a separate experimental LangGraph tool workflow; all hosted inference is opt-in.
- Optional Redis embedding/retrieval caches, default off, with API-process cache diagnostics and database fallback.
- Normalized and native Alertmanager admission with a separately configured shared token; selected read-only tools exposed over local stdio MCP.
- Local or private-S3 report exports with leased delivery, SHA-256 verification, reconciliation and short-lived download links.
- Reviewed sharing-copy previews/downloads/archives, global admission limits, bounded mutation bodies and a read-only Operations dashboard.
- React dashboard, a small shopping-service demo, frozen evaluation artifacts and documented negative results.

## Stack

Python / FastAPI / Pydantic / SQLAlchemy / Alembic; PostgreSQL + pgvector; FastEmbed with pinned CPU MiniLM artifacts; experimental LangGraph/native Gemini and Groq adapters, plus an optional Groq JSON-report adapter; Redis; boto3 / S3; React / TypeScript / Vite; Docker Compose; pytest / Playwright / Ruff / Prettier. Full metrics/traces/deployment connectors, Kubernetes and automatic remediation are outside the implemented scope.

## Quickstart

Prerequisites: Docker with a running Linux engine and Compose v2+, Python 3.12 or 3.13, and Node.js 22.12+ with npm for the dashboard. Commands below use PowerShell from the repository root. Use a new local checkout; do not copy someone else's `.env` or Docker volumes.

```powershell
python scripts/init_local_env.py
docker compose --profile fixture up --build -d --wait
powershell -ExecutionPolicy Bypass -File scripts/create-sample-incident.ps1 -BaseUrl http://127.0.0.1:8001
```

The initializer generates a random local database password without printing it and never overwrites an existing `.env`. Compose constructs `DATABASE_URL` explicitly and runs `alembic upgrade head` in the `migrate` service before API/worker startup. The quickstart needs no Gemini or AWS credentials and uses clearly marked fictional log evidence, not a live target incident. Open [API documentation](http://127.0.0.1:8001/docs). To check migrations and readiness:

```powershell
docker compose logs migrate
Invoke-RestMethod http://127.0.0.1:8001/readyz
```

Start the dashboard in another terminal:

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open [the dashboard](http://127.0.0.1:5173). Its development proxy targets API port 8001. If API_PORT is changed, adjust the local Vite proxy as well; API port overrides alone do not reconfigure the dashboard. Stop a stack with `docker compose stop`; keep volumes when preserving evidence. There is no instruction here to delete volumes or runtime data.

To review the feature branch alongside an existing installation, use the [isolated review workspace](docs/REVIEW_WORKSPACE.md): separate volumes, API port 18011 and dashboard port 5174, hosted inference disabled, and local archives. `INVESTIGATOR_API_ORIGIN` selects an HTTP loopback API for Vite without changing the normal default. The [semantic review guide and proposed continuation](docs/NEXT_EVALUATION.md) preserve the incomplete model comparison; new model calls are not part of ordinary verification.

### Optional RAG and AI

Prepare the checksum-locked embedding artifacts into this checkout's ignored data directory, then enable retrieval. The first command starts only the already configured worker dependencies; it does not invoke a model:

```powershell
docker compose --profile fixture run --rm -v "${PWD}/data:/app/data" worker python scripts/prepare_embeddings.py
docker compose -f compose.yaml -f compose.knowledge.yaml --profile fixture up --build -d --wait
```

For the three-service live shopping demo instead of fixtures, use `scripts/start-stack.ps1 -LiveDemo -Knowledge`. That command also publishes demo checkout/controller on loopback ports 8002/8003. Do not start it over another running demo using those ports. Downloads require network access; embedding at runtime uses the prepared local files.

For optional report-only AI, see [report configuration](docs/RELIABLE_REPORTS.md) and `compose.report.yaml`. It remains disabled by default and needs its own applicable provider/call allowance. No new model call is required to use the evidence workspace.

The experimental native-tool workflow is a separate opt-in: configure `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FREE_TIER_CONFIRMED=1` and `AGENT_MODE=gemini` in your private local configuration, then use `scripts/start-stack.ps1 -LiveDemo -Knowledge -Agent`. Verify current provider access/quota yourself; no billing tier or spending guarantee is implied. Tests do not need a provider key. See [agent setup](docs/AGENT.md), [application onboarding](docs/APPLICATIONS.md) and [S3 setup](docs/S3_CONNECTION.md). The ordinary startup never provisions AWS resources. Native-tool results and failures are historical; do not confuse this experimental path with the default structured-report workflow.

## Run tests and checks

The verification image installs all optional SDKs and runs against separate test schemas/database and disposable Redis. Its runtime has no provider/AWS credentials. From the root after generating local configuration:

```powershell
docker compose -p investigator-checks -f compose.yaml -f compose.knowledge.yaml -f compose.cache.yaml -f compose.verify.yaml --profile verification run --build --rm verify
```

This runs `tests` plus the workflow-grader checks, including PostgreSQL/Redis and actual local MCP SDK/stdio checks. Evaluation data is mounted read-only into this operator test container, never into the runtime agent image. No embedding weights, hosted model or S3 account are needed for these checks. The test runner creates `investigator_test` and removes only its own temporary test schemas/keys; it does not test against an existing application's state. Existing checks intentionally test interrupted writes, replay, conflicting admission and unavailable dependencies.

For host Python checks, first create a virtual environment and install locked dependencies:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-agent.lock -r requirements-cache.lock -r requirements-mcp.lock -r requirements-artifacts.lock
.venv/Scripts/python.exe -m pytest -q tests evaluation/diagnosis-v2/test_scoring.py
.venv/Scripts/python.exe -m ruff check backend demo-app tests scripts evaluation/run.py evaluation/build_dataset.py evaluation/answers.py evaluation/diagnosis-v2
.venv/Scripts/python.exe -m ruff format --check backend demo-app tests scripts evaluation/run.py evaluation/build_dataset.py evaluation/answers.py evaluation/diagnosis-v2
.venv/Scripts/python.exe scripts/verify_documented_metrics.py
```

Without explicit `TEST_POSTGRES_URL` and `TEST_REDIS_URL`, host tests skip the corresponding external-service checks. Use the Docker command for the complete integration run. Host application processes require an explicit `DATABASE_URL`; imports do not connect to a database. Start a host API with `python -m uvicorn investigator.api:create_app --factory --host 127.0.0.1 --port 8001` after setting `PYTHONPATH=backend` and the intended private database URL.

```powershell
npm --prefix frontend run build
npm --prefix frontend run format:check
npm --prefix frontend exec -- playwright install chromium
$env:CI = '1'
npm --prefix frontend test
```

Playwright starts a fresh loopback-bound Vite server. If port 5173 is already used, set `TEST_DASHBOARD_PORT` to an unused local port before testing. An already installed compatible Edge can be selected with `BROWSER_CHANNEL=msedge`; Chromium is the default. Browser tests use controlled API responses and do not prove real-model behavior.

For the new preview/export, admission and operations flows, see [workspace controls](docs/WORKSPACE_CONTROLS.md).

## Configuration

`.env.example` documents placeholders only. Keep secrets in private environment configuration. Compose injects only the explicitly listed variables into each service; the worker receives no S3 credentials.

| Variable | Purpose / safe default |
|---|---|
| POSTGRES_USER / POSTGRES_DB | Local database identity; initializer supplies local values |
| POSTGRES_PASSWORD | Generated by `scripts/init_local_env.py`; no runtime password fallback |
| DATABASE_URL | Required for host database processes; explicitly constructed inside Compose |
| API_PORT | Loopback API port, default 8001 |
| ADMISSION_MAX_PENDING / ADMISSION_PER_MINUTE | Global pending/new-admission limits; defaults 100 / 60 |
| EVIDENCE_BASE_URL | Operator-owned fixed evidence source; incident inputs cannot set URLs |
| AGENT_MODE | `disabled` by default; `gemini` requires explicit provider configuration |
| GEMINI_API_KEY / GEMINI_MODEL | Private provider credential / selected supported model |
| GEMINI_FREE_TIER_CONFIRMED | Explicit operator acknowledgement; default 0 |
| KNOWLEDGE_ENABLED / KNOWLEDGE_MODEL_DIR | Set by the retrieval override; local prepared model directory |
| CACHE_ENABLED / CACHE_URL / CACHE_NAMESPACE | Cache off by default; opt into isolated local Redis with `-Cache` |
| ALERT_WEBHOOK_TOKEN | Blank disables both alert ingress endpoints; configured token must be at least 32 characters |
| ARTIFACT_BACKEND | `disabled`, `local` or `s3`; archives require explicit selection |
| ARTIFACT_SPOOL_DIR / ARTIFACT_LOCAL_DIR | Operator-owned directories, supplied by archive Compose override |
| ARTIFACT_S3_BUCKET / AWS_REGION | Private bucket / region chosen by the operator; no real values in source |
| ARTIFACT_S3_PRIVATE_CONFIRMED | Required S3 acknowledgement after private-bucket checks |
| AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY / AWS_SESSION_TOKEN | Temporary scoped API/uploader credentials only; never send them to the model worker |
| MCP_API_BASE_URL | Fixed local investigator API for the optional stdio adapter |
| TEST_POSTGRES_URL / TEST_REDIS_URL | Explicit disposable integration-test services |
| TEST_DASHBOARD_PORT / BROWSER_CHANNEL | Optional browser-test port/browser overrides |

## Default evidence reports and optional AI

The worker defaults to `INVESTIGATION_WORKFLOW=evidence_report`. It retains a code-generated evidence report when optional AI reporting fails. `REPORT_MODE=disabled` makes no model calls. `compose.report.yaml` carries worker-only report settings; combine it with the base and optional knowledge overrides. `REPORT_MODE=groq`, an explicit `REPORT_MODEL` and locally confirmed Free-plan credentials are required for separately qualified hosted use. Do not enable an ongoing model worker under a one-request evaluation allowance.

The older native-tool workflow requires `INVESTIGATION_WORKFLOW=experimental_agent` and its explicit `AGENT_MODE`. See [report workflow, failure behavior and qualification](docs/RELIABLE_REPORTS.md). Structured-JSON reporting has mocked-provider checks and one completed real controlled dashboard request. This does not establish general reliability or complete semantic support. Historical demos and metrics are not results for this redesigned workflow.

## Design guarantees and limits

- Jobs have **at-least-once execution, not exactly-once execution**. Reads can repeat after interruption; durable admission and fenced state updates prevent stale attempts from advancing owned state.
- A model request with an unknown outcome stops rather than automatically retrying. The system does not hide an unknown provider charge or regenerate a successful replacement result.
- Report/reference checks do not prove semantic faithfulness or correct root-cause identification. Evidence and hypotheses remain distinguishable; unsupported conclusions can still pass structural checks.
- PostgreSQL FTS uses `plainto_tsquery` / `ts_rank_cd`; it is **not BM25**. Vector search is exact over the small corpus, with RRF combining candidates.
- Cache is **optional and off by default**. It is not a queue, authority or readiness dependency. Hits help repeated queries; unique queries can become slower.
- Database state and object storage are separate transactions. Leased exports reconcile an object written before database finalization; integrity checking does not sanitize its contents.

## Measured results

Historical measurements and failures are preserved, not rerun to improve resume claims. [Evaluation and reproduction](docs/evaluation.md) links every result to its source artifact. The local retrieval-only cache experiment measured warm p50 **9.245 to 1.694 ms**, while unique-query p50 increased **9.781 to 12.466 ms**. These are sequential local retrieval measurements, not whole-investigation speed or model quality. The experimental ranking was not promoted; the reserved workflow comparison remains incomplete.

[Local release verification and resolved failures](docs/RELEASE_VERIFICATION.md) records what was actually checked, including remaining scanner alerts.

## Known limitations

The application is unauthenticated and has no tenant isolation. Containers currently use their default user; separate least-privilege runtime/migration database roles are not implemented. These limitations are retained explicitly instead of claiming an unverified hardening change. Global admission limits bound newly accepted work; per-investigation budgets do not provide an account-wide billing cap. Redaction is pattern based and cannot find every secret, encoding or personal datum. Local database records and exports may retain original incident/live evidence. Full provider comparison, independent usefulness review, clean-machine setup and remote CI remain unestablished. The revised S3 credential watcher has unit coverage and an initial session check, but a sustained timed renewal of that revised watcher remains unobserved. No public hosting is configured.

## Project structure and documentation

```text
backend/investigator/   API, jobs, agent, retrieval, snapshots and archives
backend/migrations/     PostgreSQL schema migrations
demo-app/               Shopping services and isolated fault controls
frontend/               React dashboard and browser tests
knowledge/              Reviewed runbooks and pinned model metadata
examples/               Sanitized authored fixtures and attributed external excerpt
evaluation/             Frozen questions, captures, protocols and results
scripts/                Operator setup, verification and benchmark commands
infra/                  Dockerfile and parameterized IAM policy template
docs/                   Architecture, decisions, evaluations and operating guides
```

[Current feature status and limits](docs/FEATURE_STATUS.md) · [Understand the project](docs/INTERVIEW_WALKTHROUGH.md) · [Defensible claims](docs/DEFENSIBILITY.md) · [Case study and baselines](docs/CASE_STUDY.md) · [Architecture](docs/ARCHITECTURE.md) Â· [Decisions](docs/DECISIONS.md) Â· [Evaluation](docs/evaluation.md) Â· [Security boundaries](docs/SECURITY.md) Â· [Current status](docs/STATUS.md) Â· [Runbooks](docs/RUNBOOK_UPLOADS.md) Â· [Caching](docs/CACHE.md) Â· [Archives](docs/ARTIFACTS.md) Â· [Alerts](docs/ALERTS.md) Â· [MCP](docs/MCP.md).

The existing uppercase architecture/decision filenames are retained for case-sensitive link compatibility. Older planning/status sections are historical and must not be read as a current feature inventory; the architecture and README describe the release scope. Original code is [MIT licensed](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES) and the adjacent [RCAEval license](examples/external-online-boutique/LICENSE-RCAEval.txt).
