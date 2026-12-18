## Task 2: Automated Evaluation Runner (`run_eval.py`)

Runs every question in `data/salon_questions.json` against **two model configurations** using the **Groq free tier** (`llama-3.1-8b-instant` via OpenAI-compatible endpoint) and saves outputs to `results/model_responses.json` with full execution and error logs in `logs/eval_runner.log`.

### Model Configurations Compared
1. **`config_a_strict_grounded`** (`temperature=0.1`): Strict grounding prompt prohibiting invented prices, services, discounts, or holiday hours.
2. **`config_b_conversational`** (`temperature=0.7`): Relaxed, friendly receptionist prompt to test whether higher creativity introduces hallucinations.

### Setup & Run Instructions (Windows PowerShell)
```powershell
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and paste your free GROQ_API_KEY from [https://console.groq.com/keys](https://console.groq.com/keys)