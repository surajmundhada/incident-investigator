"""Authored development diagnostic: no held-out data, hosted model, or ranking changes."""

import argparse
import hashlib
import json
import statistics
import time
from pathlib import Path

import httpx

CASES = [
    (
        "checkout",
        "Customers receive a bad gateway while placing their order; which downstream boundary should I inspect?",
        "checkout-downstream",
    ),
    (
        "payment",
        "The payment endpoint is temporarily unavailable and returns 503; what evidence is needed?",
        "payment-errors",
    ),
    (
        "inventory",
        "Stock lookup is failing during checkout; where should we start investigating?",
        "inventory-errors",
    ),
    (
        "checkout",
        "A dependency takes too long to answer; how do I distinguish timeout from a rejected request?",
        "network-timeouts",
    ),
    (
        "checkout",
        "There are no captured error records for the requested interval; can we conclude the system was healthy?",
        "missing-evidence",
    ),
    (
        "checkout",
        "Errors started near a deployment; does timing alone establish that the new release caused them?",
        "release-correlation",
    ),
    (
        "checkout",
        "An invalid shopping cart gives a client error; should this be diagnosed as a payment outage?",
        "http-validation",
    ),
    (
        "checkout",
        "How do I join the caller and downstream HTTP records for one customer request?",
        "request-correlation",
    ),
    (
        "checkout",
        "The evidence adapter cannot be reached; is missing telemetry the same as a healthy service?",
        "source-failures",
    ),
    (
        "payment",
        "The process health endpoint is green but customer requests fail; what does liveness actually prove?",
        "health-semantics",
    ),
    (
        "payment",
        "Is it safe for an investigation agent to repeat a payment transaction to verify a failure?",
        "retry-safety",
    ),
    (
        "checkout",
        "A runbook belongs to another environment or release; should its guidance be used for this incident?",
        "configuration-scope",
    ),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    if not output.is_relative_to(root / "work"):
        raise ValueError("Use a new ignored work directory")
    output.mkdir(parents=True, exist_ok=False)
    study = dict(
        kind="authored_development_retrieval_diagnostic_v1",
        cases=CASES,
        modes=["lexical", "semantic", "hybrid"],
        cutoff=5,
        profile="baseline",
        rows=[],
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        limits=[
            "Authored from the same reviewed runbooks; not independent or held-out.",
            "Diagnostic only; no ranking/prompt selected or changed from these results.",
            "Document hit rate and reciprocal rank, not section recall or diagnosis quality.",
            "API round-trip latency, sequential local requests, fixed order, no load claim.",
        ],
    )
    target = output / "results.json"

    def persist():
        target.write_text(json.dumps(study, indent=2), encoding="utf-8")

    persist()  # Freeze queries/labels before the first retrieval request.
    with httpx.Client(base_url="http://127.0.0.1:18011", timeout=30, trust_env=False) as client:
        revision = None
        for service, query, expected in CASES:
            for mode in study["modes"]:
                payload = dict(service=service, query=query, mode=mode, profile="baseline", limit=5)
                if revision:
                    payload["revision"] = revision
                started = time.perf_counter()
                response = client.post("/api/knowledge/search", json=payload)
                elapsed = (time.perf_counter() - started) * 1000
                response.raise_for_status()
                result = response.json()
                revision = revision or result["revision"]
                assert result["revision"] == revision
                rank = next(
                    (
                        i
                        for i, hit in enumerate(result["hits"], 1)
                        if hit["document_id"] == expected
                    ),
                    None,
                )
                study["rows"].append(
                    dict(
                        query=query,
                        service=service,
                        expected_document=expected,
                        mode=mode,
                        expected_rank=rank,
                        returned_documents=[h["document_id"] for h in result["hits"]],
                        elapsed_ms=elapsed,
                    )
                )
                persist()
    study["revision"] = revision
    study["summary"] = {}
    for mode in study["modes"]:
        rows = [r for r in study["rows"] if r["mode"] == mode]
        study["summary"][mode] = dict(
            queries=len(rows),
            document_hit_at_5=sum(r["expected_rank"] is not None for r in rows) / len(rows),
            document_mrr_at_5=sum(1 / r["expected_rank"] if r["expected_rank"] else 0 for r in rows)
            / len(rows),
            median_api_ms=statistics.median(r["elapsed_ms"] for r in rows),
        )
    persist()
    print(json.dumps(study["summary"], indent=2))


if __name__ == "__main__":
    main()
