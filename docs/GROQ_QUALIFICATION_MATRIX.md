# Candidate report qualification matrix

## Background

The initial one-start Groq qualification returned HTTP 400 with no generated report or returned usage. A separately authorized one-start diagnostic recorded the allowlisted code tool_use_failed. Both stopped and remain unchanged. Metadata GET returned 200 and listed all three candidate models below. This does not establish remaining quota or successful tool/report generation.

The code now applies documented controls: Qwen 3.8 uses reasoning_effort=none and reasoning_format=hidden; GPT-OSS uses reasoning_effort=low and include_reasoning=false, without the unsupported reasoning_format parameter. A candidate qualification may explicitly request 2,048 output tokens instead of the earlier 1,024. This is a candidate compatibility/output-budget change, not a proven explanation or fix for the previous failures.

Official references: https://console.groq.com/docs/reasoning , https://console.groq.com/docs/rate-limits . No extra SDK, account, paid tier or automatic runtime fallback is introduced.

## Proposed explicit new cap

Run at most three distinct, ordered one-start configurations against the same already-seen controlled failure and pinned reference corpus: qwen/qwen3.8-27b, openai/gpt-oss-20b, openai/gpt-oss-120b. Each is an explicit CLI --model override; do not modify the private key file. Use --output-tokens 2048. Each starts at most once and writes a new output directory/source manifest before sending. Maximum aggregate starts is three, serialized input at most 32,000 bytes/start (96,000 total), requested output at most 2,048/start (6,144 total). Stop before another candidate once 30,000 reported tokens are reached; returned usage may cross a stopping threshold. No paid access or billing changes.

Stop at the first validated generated report, or immediately on an unknown outcome, transport/server/authentication/quota error, input budget breach or unexpected failure. Advance to a DIFFERENT candidate only if the previous result is a known tool_use_failed/invalid_model_action outcome; preserve that failure. Never repeat the same configuration automatically. Wait at least sixty seconds between starts to respect the documented per-minute token allowance; account limits still need operator confirmation and may differ.

This is a development qualification to find a compatible report backend, not a quality tournament, active-agent test or held-out evaluation. Completing one report does not establish general reliability or better diagnosis. Current report validators still do not prove semantic faithfulness. All earlier failed Gemini/Groq studies remain separate; no output directory is overwritten and no result is dropped.

Execution requires separate explicit approval of this new cap. Preparing/testing this protocol does not authorize live calls or enable a worker. Review runtime remains hosted-inference disabled.
