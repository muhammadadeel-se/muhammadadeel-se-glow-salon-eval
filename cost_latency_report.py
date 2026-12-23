import json
import math
from pathlib import Path
from typing import Any

RESPONSES_PATH = Path("results/model_responses.json")
REPORT_PATH = Path("reports/evaluation_report.md")

# Estimated pricing per 1,000,000 tokens (USD) for openai/gpt-oss-20b on Groq
# Update these rates if your provider pricing changes.
INPUT_COST_PER_1M = 0.075
OUTPUT_COST_PER_1M = 0.30
PRICING_NOTE = "Estimated using Groq reference rate ($0.075 / 1M input, $0.30 / 1M output tokens)"
MONTHLY_VOLUME = 10_000


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil((p / 100.0) * len(ordered)) - 1))
    return ordered[idx]


def extract_tokens(record: dict[str, Any]) -> tuple[int, int, str]:
    """Return (prompt_tokens, completion_tokens, 'measured' | 'estimated')."""
    usage = record.get("usage") or {}
    in_tok = (
        record.get("prompt_tokens")
        or record.get("input_tokens")
        or usage.get("prompt_tokens")
        or usage.get("input_tokens")
    )
    out_tok = (
        record.get("completion_tokens")
        or record.get("output_tokens")
        or usage.get("completion_tokens")
        or usage.get("output_tokens")
    )
    if in_tok is not None and out_tok is not None:
        return int(in_tok), int(out_tok), "measured"

    # Fallback heuristic (~4 chars per token) when usage metadata is missing
    q_text = str(record.get("customer_question", ""))
    a_text = str(record.get("answer", ""))
    est_in = max(1, round(len(q_text) / 4))
    est_out = max(1, round(len(a_text) / 4))
    return est_in, est_out, "estimated"


def build_table() -> str:
    raw = json.loads(RESPONSES_PATH.read_text(encoding="utf-8"))
    rows = raw if isinstance(raw, list) else raw.get("responses", raw.get("results", []))

    grouped: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        cfg = r.get("config_id", "unknown")
        grouped.setdefault(cfg, []).append(r)

    lines = [
        "## Cost & Latency Comparison",
        "",
        f"*{PRICING_NOTE}. All token counts and costs explicitly state their unit and whether they are measured or estimated.*",
        "",
        "| Config | Requests (n) | Avg Latency (ms / req, measured) | P95 Latency (ms / req, measured) | Avg Input Tokens (tok / req) | Avg Output Tokens (tok / req) | Est. Cost (USD / req) | Est. Cost (USD / 1,000 req) | Est. Monthly Cost (USD / 10k req) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for cfg, items in sorted(grouped.items()):
        latencies = [float(i.get("latency_ms", 0.0)) for i in items]
        avg_lat = sum(latencies) / len(latencies) if latencies else 0.0
        p95_lat = percentile(latencies, 95)

        tok_data = [extract_tokens(i) for i in items]
        avg_in = sum(t[0] for t in tok_data) / len(tok_data) if tok_data else 0.0
        avg_out = sum(t[1] for t in tok_data) / len(tok_data) if tok_data else 0.0
        tok_kind = "measured" if all(t[2] == "measured" for t in tok_data) else "estimated"

        cost_per_req = (
            (avg_in / 1_000_000) * INPUT_COST_PER_1M
            + (avg_out / 1_000_000) * OUTPUT_COST_PER_1M
        )
        cost_per_1k = cost_per_req * 1_000
        cost_monthly = cost_per_req * MONTHLY_VOLUME

        lines.append(
            f"| `{cfg}` | {len(items)} | {avg_lat:.1f} ms | {p95_lat:.1f} ms | "
            f"{avg_in:.1f} ({tok_kind}) | {avg_out:.1f} ({tok_kind}) | "
            f"${cost_per_req:.6f} | ${cost_per_1k:.4f} | ${cost_monthly:.2f} |"
        )

    fallback_notes = []
    for cfg, items in sorted(grouped.items()):
        tok_data = [extract_tokens(i) for i in items]
        est_count = sum(1 for t in tok_data if t[2] == "estimated")
        fallback_notes.append(
            f"- **Fallback count (`{cfg}`):** {est_count}/{len(items)} records used the `~4 chars/token` heuristic."
        )

    lines.extend([
        "",
        "### Unit & Method Notes",
        "- **Latency:** Measured wall-clock response time per API call in milliseconds (`ms / req`).",
        "- **Tokens:** Average prompt and completion tokens **per single request** (`tok / req`), marked as `measured` when returned by the API or `estimated` (~4 chars/token) otherwise.",
        "- **Cost:** Calculated from average tokens/request using the reference rates above, shown **per request**, **per 1,000 requests**, and projected for **10,000 requests/month**.",
        *fallback_notes,
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    section = build_table()
    print(section)

    if REPORT_PATH.exists():
        report = REPORT_PATH.read_text(encoding="utf-8")
        marker = "## Cost & Latency Comparison"
        if marker in report:
            report = report.split(marker)[0].rstrip() + "\n\n" + section
        else:
            report = report.rstrip() + "\n\n" + section
        REPORT_PATH.write_text(report, encoding="utf-8")
        print(f"\nUpdated {REPORT_PATH}")


if __name__ == "__main__":
    main()