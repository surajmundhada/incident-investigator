# Reviewed local release candidate

**Status: dependency remediation and local verification passed; awaiting owner publication approval.** No remote addition, push, publication or visibility change is performed. Candidate: E:/incident-investigator-release-candidate-1. Its external RELEASE_MANIFEST.json pins the exact local snapshot and files. Source is the reviewed newer cleaned workspace based on d704487 plus its uncommitted changes. The original source/runtime is preserved.

## Dependency fixes

Filelock 4.2.7 -> 4.3.0; Vite 8.3.5 -> 8.3.7; LangSmith 0.14.17 -> 0.16.12; LangGraph SDK 0.4.12 -> 0.4.17. The latter upstream releases use meteorjson 3.13.0, allowing removal of vulnerable orjson 3.13.0. No compatibility extra or resolver-conflict override is used. Actual rebuilt image has no importable orjson and passes pip check. Licenses/notices reflect the serializer replacement. CI now checks dependency consistency and rejects installed orjson.

The pre-fix 34 Python advisory entries and critical Vite advisory are preserved in release-dependency-findings.json. They are resolved in this local candidate, not silently suppressed. Updated audit: zero known Python advisories/no skipped packages and zero npm advisories. See dependency-remediation.json and ../DEPENDENCY_REMEDIATION.md. Advisory-feed checks do not guarantee absence of all vulnerabilities or cover OS/image packages.

## Actual verification

- Rebuilt all-SDK candidate image: 483 tests passed, no skips, real isolated PostgreSQL/Redis (180.43s).
- Clean locked frontend install, TypeScript/build, formatting and 31 Edge checks passed. Initial minimal-environment Edge launch failure and package formatting correction are retained in local logs.
- pip check and actual installed serializer/version probes passed. No application logic or model prompt was changed.
- Local retrieval with existing checksum-locked read-only weights indexed 13 documents/32 passages and returned six scoped hits (410 context tokens); zero hosted calls and no frozen benchmark rerun.
- Candidate README quickstart previously passed migrations/readiness and a two-record fixture report with zero model calls. Its base dependencies did not change; the affected retrieval/agent paths were separately rebuilt and tested after remediation.
- Exact README lint/format and historical metric/frozen-input checks passed; new aggregate comparison arithmetic passed. All 87 protected evaluation files stay byte-identical.
- Temporary Docker verification used a separate ii-release-rc1 project and loopback port 18061. Automatic address-pool exhaustion required a private unused-subnet IPAM override. No existing network, volume or user file was deleted. The original runtime was not started or rebuilt.

The historical 286/18 source-release record and earlier 249 checks remain historical, superseded by the explicit newer records above. Remote CI and another physical machine are not claimed.

## Source/privacy review

Only reviewed source, fixtures, evaluation inputs/results, knowledge, docs, licenses, CI and labelled saved-demo assets are included. Source .git, .env/.aws, runtime work/data, databases/dumps/logs, weight binaries, dependencies/build outputs and new private raw comparison reports are excluded. Root /data/ is ignored; evaluation/data is retained. MIT, RCAEval MIT attribution, Redis server/client distinction, shadcn and Inter notices are preserved; Aurora/HolmesGPT are inspiration, not vendored code.

No configured secret/cloud identifier matched the reviewed source. Gitleaks source alerts are retained and individually classified as filename/SHA-256 metadata, without broad suppression. A full working-directory scan additionally detected the generated ignored test .env; it was never staged. Final scans use the exact exported/staged source, not runtime directories. Redacted logs and inventories remain in local private review storage; final manifest gives exact counts. This is author/AI self-review, not independent security certification.

One screenshot and sampled video contact sheets were inspected; no observed credentials, audio or personal path metadata. Historical UI/report versions remain labelled. Sampling does not provide frame-exhaustive privacy certification. Checked local Markdown links resolve; unchanged diagrams retain their prior documented render evidence, not a newly claimed render. Source provenance is reviewed but is not a forensic originality proof or full binary license inventory.

## Existing GitHub repository

Read-only main review: commit 28f9ce8b1421d36e8f0c8b207f7122a6178c8084, 323 files and one fetched reachable commit. No matched configured secret/cloud identifier or private-path candidate; 14 tree/history alerts each classified as digest metadata. Public Actions reported success for that existing commit. Its vulnerable old dependency pins remain until the owner approves updating it. Private secret-scanning alerts and branch protection were inaccessible anonymously. See github-repository-review.json; no blanket safety guarantee is made.

## Limits and owner next steps

The app remains unauthenticated and loopback-only, with default container users/shared privileged DB roles. Model field/citation checks do not certify meaning. The separate eight-report development pilot does not establish significant RAG superiority; the older held-out comparison is incomplete, errors retained and untouched cases preserved. Independent semantic/usefulness review, sustained S3 refresh, OS advisory scanning and remote/different-machine qualification remain explicit limits.

Review the exact manifest, snapshot, ignored boundaries, licenses and media. Only after separate explicit owner approval should the existing GitHub repository receive the reviewed changes. No new GitHub repository is needed. Preserve its existing history through a reviewed branch/update strategy; this isolated snapshot must not be force-pushed over existing main. Observe actual remote CI/security results after the owner-approved update. Temporary candidate services are stopped with volumes retained at completion.
