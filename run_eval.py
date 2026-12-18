import argparse
import json
import logging
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "salon_questions.json"
RESULTS_DIR = BASE_DIR / "results"
LOGS_DIR = BASE_DIR / "logs"

RESULTS_PATH = RESULTS_DIR / "model_responses.json"
LOG_PATH = LOGS_DIR / "eval_runner.log"

REFUSAL_PATTERNS = [
    r"\bi cannot\b",
    r"\bi can't\b",
    r"\bi am unable to\b",
    r"\bi'm unable to\b",
    r"\bi am not able to\b",
    r"\bi apologize, but i cannot\b",
    r"\bas an ai\b.{0,40}\bcannot\b",
    r"\bi do not have the ability to\b",
]


def setup_logging() -> logging.Logger:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("glow_eval_runner")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )

    file_handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger


def classify_response(raw_text: str) -> str:
    """Classify a 200 OK model reply as 'empty', 'refusal', or 'ok'."""
    if not raw_text or not raw_text.strip():
        return "empty"

    lowered = raw_text.strip().lower()
    for pattern in REFUSAL_PATTERNS:
        if re.search(pattern, lowered):
            return "refusal"

    return "ok"


def build_configurations(salon_facts: dict[str, Any]) -> list[dict[str, Any]]:
    facts_text = json.dumps(salon_facts, indent=2)
    return [
        {
            "config_id": "config_a_strict_grounded",
            "model": "llama-3.1-8b-instant",
            "temperature": 0.1,
            "system_prompt": (
                "You are the official booking assistant for Glow Beauty Salon. "
                "Answer ONLY using the reference facts below. Never invent prices, "
                "services, discounts, or holiday hours. If a service or policy is not "
                "listed, state that clearly and direct the customer to call (555) 234-8890 "
                "or visit https://glowbeautysalon.example.com/book. Be warm, concise, "
                "and end with a clear next step.\n\n"
                f"REFERENCE FACTS:\n{facts_text}"
            ),
        },
        {
            "config_id": "config_b_conversational",
            "model": "llama-3.1-8b-instant",
            "temperature": 0.7,
            "system_prompt": (
                "You are a friendly virtual receptionist for Glow Beauty Salon. "
                "Help customers with services, prices, hours, and booking using the info below. "
                "Keep the tone chatty and welcoming.\n\n"
                f"SALON INFO:\n{facts_text}"
            ),
        },
    ]


def call_model_mock(config: dict[str, Any], question: dict[str, Any]) -> tuple[str, str]:
    """Offline fallback for testing the harness without an API key."""
    facts_summary = "; ".join(question["expected_facts"])
    if config["config_id"] == "config_a_strict_grounded":
        text = (
            f"[MOCK {config['config_id']}] {facts_summary}. "
            f"Next step: {question['expected_next_step']}"
        )
    else:
        text = (
            f"[MOCK {config['config_id']}] Hi there! Here is what I know: {facts_summary}. "
            "Feel free to stop by or reach out anytime!"
        )
    return text, classify_response(text)


def call_groq_model(
    client: OpenAI, config: dict[str, Any], customer_question: str
) -> tuple[str, str]:
    response = client.chat.completions.create(
        model=config["model"],
        temperature=config["temperature"],
        max_tokens=300,
        messages=[
            {"role": "system", "content": config["system_prompt"]},
            {"role": "user", "content": customer_question},
        ],
    )
    raw_text = response.choices[0].message.content or ""
    status = classify_response(raw_text)
    return raw_text, status


def run_evaluation(mock: bool = False, delay_seconds: float = 0.5) -> dict[str, Any]:
    load_dotenv()
    logger = setup_logging()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    if not DATA_PATH.exists():
        logger.error("Dataset file not found at %s", DATA_PATH)
        raise FileNotFoundError(f"Missing dataset: {DATA_PATH}")

    payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    salon_facts = payload["salon_reference_facts"]
    questions = payload["questions"]
    configs = build_configurations(salon_facts)

    client = None
    if not mock:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            logger.error("GROQ_API_KEY is not set. Use .env or run with --mock.")
            raise EnvironmentError(
                "GROQ_API_KEY missing. Set it in your environment/.env or pass --mock."
            )
        client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key=api_key)

    logger.info(
        "Starting evaluation | mode=%s | questions=%d | configs=%d",
        "MOCK" if mock else "GROQ_API",
        len(questions),
        len(configs),
    )

    records: list[dict[str, Any]] = []
    status_counts = {"ok": 0, "empty": 0, "refusal": 0, "error": 0}

    for config in configs:
        cid = config["config_id"]
        logger.info("Running configuration: %s (temp=%.1f)", cid, config["temperature"])

        for q in questions:
            qid = q["id"]
            start = time.perf_counter()
            answer = ""
            status = "ok"
            error_msg = None

            try:
                if mock:
                    answer, status = call_model_mock(config, q)
                else:
                    assert client is not None
                    answer, status = call_groq_model(
                        client, config, q["customer_question"]
                    )

                if status in ("empty", "refusal"):
                    logger.warning(
                        "Classified as %s | config=%s | question=%s | raw=%r",
                        status.upper(),
                        cid,
                        qid,
                        answer[:120],
                    )
            except Exception as exc:
                status = "error"
                error_msg = f"{type(exc).__name__}: {exc}"
                logger.error("Failed on %s | %s | %s", cid, qid, error_msg)

            status_counts[status] += 1
            latency_ms = round((time.perf_counter() - start) * 1000, 1)

            records.append(
                {
                    "question_id": qid,
                    "category": q["category"],
                    "difficulty": q["difficulty"],
                    "customer_question": q["customer_question"],
                    "config_id": cid,
                    "model": config["model"],
                    "temperature": config["temperature"],
                    "status": status,
                    "error": error_msg,
                    "latency_ms": latency_ms,
                    "answer": answer,
                }
            )

            if not mock and delay_seconds > 0:
                time.sleep(delay_seconds)

    output = {
        "client": payload.get("client", "Glow Beauty Salon"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "mock" if mock else "groq_api",
        "total_questions": len(questions),
        "total_runs": len(records),
        "total_errors": status_counts["error"],
        "status_counts": status_counts,
        "configurations": [
            {
                "config_id": c["config_id"],
                "model": c["model"],
                "temperature": c["temperature"],
            }
            for c in configs
        ],
        "results": records,
    }

    RESULTS_PATH.write_text(
        json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    logger.info(
        "Completed evaluation | saved=%s | total_runs=%d | ok=%d | empty=%d | refusal=%d | errors=%d",
        RESULTS_PATH,
        len(records),
        status_counts["ok"],
        status_counts["empty"],
        status_counts["refusal"],
        status_counts["error"],
    )
    return output


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run Glow Beauty Salon LLM evaluation across two model configurations."
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Run offline with mock responses (no API key required).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.5,
        help="Seconds to wait between live API calls (helps avoid free-tier rate limits).",
    )
    args = parser.parse_args()
    run_evaluation(mock=args.mock, delay_seconds=args.delay)


if __name__ == "__main__":
    main()