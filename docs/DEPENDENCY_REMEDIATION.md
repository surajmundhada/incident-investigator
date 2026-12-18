# Candidate dependency remediation

The earlier findings in verification/release-dependency-findings.json are preserved as the baseline. This authorized candidate-only remediation updates filelock 4.2.7 to 4.3.0 and Vite 8.3.5 to 8.3.7. LangSmith 0.16.12 and compatible LangGraph SDK 0.4.17 replace the old orjson dependency with meteorjson 3.13.0, following their upstream transition. The core LangGraph version and application behavior remain unchanged. The orjson compatibility extra is not installed.

Official sources: [Vite patched versions](https://github.com/vitejs/vite/security/advisories/GHSA-p4f5-76q4-ffq7), [filelock fix](https://github.com/tox-dev/filelock/releases/tag/4.3.0), [LangSmith serializer replacement](https://github.com/langchain-ai/langsmith-python/blob/main/CHANGELOG.md), [LangGraph SDK release](https://github.com/langchain-ai/langgraph/releases/tag/sdk%3D%3D0.4.17). Exact package requirements were checked against official PyPI metadata and resolver output.

The candidate's Python audit now reports zero known advisories with no skipped packages, and npm audit reports zero. The rebuilt all-SDK image passes pip check and an actual import-discovery check confirms orjson is absent. These results do not imply exhaustive security assurance or container OS scanning. No broad ignore list, dependency conflict override or audit suppression was applied. CI now runs pip check and rejects an installed orjson module to catch transitive reintroduction.

Full regression and final candidate status are recorded in verification/dependency-remediation.json and verification/RELEASE_CANDIDATE.md. The earlier pre-fix audit remains visible; frozen model studies retain original dependency provenance and were not regenerated or relabelled. This dependency change does not qualify new hosted-model behavior or establish a RAG quality improvement.

Changes are local to E:/incident-investigator-release-candidate-1. Original workspaces, .env/runtime data, remote settings and frozen evaluation inputs/results are preserved. No publishing, GitHub push or new hosted/cloud operation is performed.
