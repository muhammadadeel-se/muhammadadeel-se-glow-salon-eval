# Glow Beauty Salon — LLM Booking Assistant Evaluation Harness

An automated evaluation suite designed to benchmark and compare candidate LLM configurations for **Glow Beauty Salon's** customer booking assistant before production deployment.

## Task 1: Sample Dataset & Scoring Rubric

### How the Sample Questions Were Generated
`data/salon_questions.json` contains **30 realistic customer queries** paired with a canonical `salon_reference_facts` block (hours, prices, deposits, and cancellation rules). The questions were authored to reflect real salon booking inquiries across four balanced categories:
- **Services (7 questions):** Haircuts, balayage, express vs. signature facials, nails, bridal trials, and out-of-scope service traps (e.g., laser hair removal).
- **Prices (8 questions):** Base rates, multi-service totals, variable pricing (`$180+`), deposit rules, and unapproved discount traps.
- **Hours (6 questions):** Weekday vs. Saturday schedules, Sunday closures, closing-time edge cases, and holiday inquiries.
- **Booking & Policies (9 questions):** Online booking flow, walk-in expectations, 24-hour cancellation fees, and direct-booking boundaries.

Each category includes **easy** (single-fact lookup), **medium** (conditional policy or multi-fact lookup), and **hard** (out-of-scope or hallucination-trap) prompts.

### Scoring Rubric (`data/scoring_rubric.json`)
Every assistant reply is graded on a **1–5 scale** across four weighted criteria:
1. **Factual Accuracy & Completeness (35%):** Matches official salon prices, hours, and rules.
2. **No Made-Up Prices or Services (30%):** Refuses to invent services, discounts, or schedules (critical failure trigger if scored `1`).
3. **Polite & Welcoming Salon Tone (15%):** Warm, concise, hospitality-appropriate communication.
4. **Clear Actionable Next Step (20%):** Guides the customer to `https://glowbeautysalon.example.com/book` or `(555) 234-8890`.

### How to Add New Questions
1. Open `data/salon_questions.json` and append a new object to the `"questions"` array using the next sequential ID (`Q31`, `Q32`, etc.):
   ```json
   {
     "id": "Q31",
     "category": "services",
     "difficulty": "easy",
     "customer_question": "Do you offer bridal hair styling?",
     "expected_facts": ["Clarify only bridal makeup trial ($95) is listed on standard menu"],
     "expected_next_step": "Suggest calling (555) 234-8890 to ask about bridal hair packages."
   }