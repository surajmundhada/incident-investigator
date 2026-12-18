# Latest qualification result

The separately approved candidate matrix stopped after its FIRST candidate produced a structurally validated report: qwen/qwen3.8-27b, one request, 5,777 input + 1,755 output tokens, zero reported reasoning tokens, 7,532 total. GPT-OSS 20B/120B were not called. Qwen used documented reasoning_effort=none/reasoning_format=hidden and a 2,048-token output allowance. Because both options and budget changed, no single root-cause fix is isolated. Earlier failed outputs remain unchanged. This is one eager-evidence RAG report, not active-agent qualification or method superiority.

An assistant self-review found incomplete direct citation coverage in a compound hypothesis, overly broad timeout exclusion and healthy inventory behavior placed in hypotheses. Keep these defects visible; validators did not certify semantics. No prompt/ranking change was selected and the review app remains hosted-inference disabled. The source record and self-review are in verification/groq-qualified-report-v1.json. Runtime enablement is a separate step; no further calls are authorized by the stopped matrix.

# Explicit alternative provider: Groq

## Qualification state

The Groq adapter is implemented locally and mocked contract tests cover fixed endpoint/header-only credentials, required single typed tool calls, strict usage, malformed responses, redaction and no retry/redirect/fallback. Initial live qualifications failed: the initial report request returned HTTP 400, and a separately authorized diagnostic returned tool_use_failed. Both are preserved with no generated report or returned usage. A metadata-only check accepted the key and listed the configured model. See verification/groq-qualification-attempts.json. Gemini's earlier failed runs remain unchanged. This source introduces model-boundary-v4 for Groq credential-pattern redaction; historical results retain their original version. Do not restart the original runtime or infer a better report from adding an adapter.

Groq's Free plan has per-model and organization limits. Confirm the selected model's tool calling and your console allowance; an environment flag records operator confirmation, not independent proof of billing state. Reference docs: https://console.groq.com/docs/rate-limits and https://console.groq.com/docs/tool-use/overview . The current API endpoint is fixed, with no arbitrary base URL or proxy inheritance.

## Private qualification configuration

Create a Free-plan key at https://console.groq.com/keys . Save it only in ignored work/provider-qualification/groq.env, never in chat/source. Set GROQ_API_KEY, the exact GROQ_MODEL and GROQ_FREE_TIER_CONFIRMED=1 after checking your plan. A prepared placeholder suggests qwen/qwen3.8-27b from the documented free-model list; actual access is unqualified. No .env/runtime data is overwritten. Saving settings does not start calls.

## Zero-call preflight

```powershell
python scripts/qualify_groq.py --output work/new-groq-qualification
```

This prints the one-start cap and performs no provider access. A separately approved live qualification adds --execute --confirm-free-tier --credentials-file work/provider-qualification/groq.env. It requires the isolated RAG API on loopback port 18011 and a new output directory. Never repeat a stopped run over its directory.

The proposed qualification permits exactly one provider start, 32,000 serialized input bytes and 1,024 requested output tokens, with no automatic retry or paid fallback. It uses the already-seen controlled failure capture and production SnapshotStore, bounded Investigator and report validators in an isolated operator database. Logs from permitted services are gathered eagerly and the model may only finish. This can qualify one report; it does not establish active tool selection, method superiority or semantic correctness. Any subsequent evaluation needs its own explicit cap/protocol. Earlier Gemini budgets do not apply to Groq.

## Explicit runtime selection after qualification

In a separately configured runtime, AGENT_MODE=groq selects Groq; AGENT_MODE=gemini selects Gemini; disabled makes zero model calls. Missing credentials/plan confirmation fail configuration. There is no silent switch between providers. compose.agent.yaml passes each provider's variables only to the worker; API/uploader do not receive them. The current review workspace remains disabled. No runtime or cloud change is implied by installing this source.

GROQ_QUALIFICATION_MATRIX.md defines an unexecuted separately approved candidate protocol with documented model-specific reasoning controls and an optional 2,048-token output cap. No candidate call is authorized merely by this documentation.

Each adapter returns the same typed Decision/Reply to the bounded graph. PostgreSQL job ownership, scope, evidence references and budgets are unchanged. Groq uses an OpenAI-format chat/tool request with application-executed local functions only, not Groq built-in browsing, shell or remote tools. Reasoning text and raw error bodies are not persisted. Reasoning-token details, when present, are separated from output counts without double counting total usage.

## Prospective policy qualification

qualify_groq.py now records qualification-v2 metadata and accepts --evidence-mode policy. It starts with caller logs and guidance, lets the bounded code policy gather observed dependencies, and permits only one finish action. Both provider tool choice and the returned action are checked; a returned search action is stopped, not executed. Default --evidence-mode eager retains eager acquisition for new operator checks. Neither setting reclassifies older qualifications. Without --execute the command makes no call. New execution requires a separately approved one-start cap and a new output directory; see EVIDENCE_COMPARISON_PROTOCOL.md.

## Actual v8 policy qualification outcome

The separately approved 6 November one-start GPT-OSS 120B policy check stopped at HTTP 400 / tool_use_failed after correctly collecting payment evidence. No report draft or token usage returned; usage is unknown, not zero. No retry or fallback occurred. See verification/groq-v8-policy-qualification.json. The proposed broader comparison remains unapproved and unexecuted. Earlier v7 accepted examples do not qualify this changed prompt/workflow.
