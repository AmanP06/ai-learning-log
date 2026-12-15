import csv
import os
import re
import time
from datetime import datetime

import anthropic
import pandas as pd
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
DATA_FILE = "Formula1_2026Season_RaceResults.csv"
RESULTS_FILE = "day5_results.csv"
MODELS = ["claude-haiku-5-5", "claude-fable-5-2"]
RUNS = 3
QUESTION_IDS = None        # None = all questions, or e.g. ["Q6"] to run just one
MAX_TOKENS = 16384         # same limit as num_predict for the local models (thinking + answer)
EFFORT = "high"            # how hard the model thinks: "low", "medium" or "high"
SPEND_LIMIT_USD = 18.00    # the script stops before a call that could take total spend past this
GBP_PER_USD = 0.78         # CHECK TODAY'S RATE and update this before running

# Price per million tokens, in US dollars (from the Claude pricing page)
PRICES = {
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50, "cache_write": 0.20, "cache_read": 0.01},
    "claude-fable-5-2": {"input": 8.00, "output": 40.00, "cache_write": 16.00, "cache_read": 0.20},
}

QUESTIONS = [
    {"id": "Q1",
     "question": "Which race had the largest time gap between 1st and 2nd place, and how big was the gap in seconds?",
     "expected": ["Qatar", 31.476]},
    {"id": "Q2",
     "question": "Which driver scored the most points across the first 5 races in the table (not including sprint races)? Give the driver's name and their number of points.",
     "expected": ["Antonelli", 118]},
    {"id": "Q3",
     "question": "Which driver had the most DNFs, and how many were there?",
     "expected": ["Stroll", 14]},
    {"id": "Q4",
     "question": "According to the Set Fastest Lap column, which driver set the most fastest laps, and how many?",
     "expected": ["Antonelli", 8]},
    {"id": "Q5",
     "question": "Who won the Monaco Grand Prix?",
     "expected": ["Antonelli"]},
    {"id": "Q6",
     "question": "Work out the drivers' championship standings after each race, using only the points in this table. How many different drivers held 2nd place in the standings at some point, and who were they?",
     "expected": [4, "Russell", "Antonelli", "Verstappen", "Hamilton"]},
    {"id": "Q7",
     "question": "Using season points totals, which driver scored the most points more than their main teammate (the other driver who started the most races for that team), and by how many points?",
     "expected": ["Verstappen", 191]},
    {"id": "Q8",
     "question": "What was the longest run of consecutive races in which a driver scored points? Give the driver and the number of races. A race the driver did not take part in ends the run.",
     "expected": ["Antonelli", 14]},
    {"id": "Q9",
     "question": "At Ferrari, in how many races did Lewis Hamilton finish ahead of Charles Leclerc? A classified finish beats a non-classified one; if neither was classified, it counts for neither.",
     "expected": [13]},
]

# Same wording as F1_dataset_compare.py, split in two so the data part can be cached
DATA_PART = """Here is a table of Formula 1 race results from the 2026 season, in CSV format:

{data}

"""
QUESTION_PART = """Answer this question using only the data in the table above.
Question: {question}

Think it through, then finish your reply with one final line in exactly this format:
ANSWER: <your answer>"""


# ---------------------------------------------------------------------------
# Helpers (extract_answer and is_correct are copied from F1_dataset_compare.py)
# ---------------------------------------------------------------------------
def extract_answer(reply):
    """Return the text after the last 'ANSWER:' in the reply, or None if there isn't one."""
    matches = re.findall(r"ANSWER:\s*(.+)", reply, flags=re.IGNORECASE)
    return matches[-1].strip() if matches else None


def is_correct(answer, expected):
    """True if every item in `expected` appears in the answer."""
    if answer is None:
        return False
    text = answer.lower().replace(",", "")
    numbers = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", text)]
    for item in expected:
        if isinstance(item, (int, float)):
            if not any(abs(n - item) <= 0.01 for n in numbers):
                return False
        elif str(item).lower() not in text:
            return False
    return True


def call_cost_usd(model, usage):
    """Work out what one call cost, from the token counts the API sends back."""
    p = PRICES[model]
    cache_write = usage.cache_creation_input_tokens or 0
    cache_read = usage.cache_read_input_tokens or 0
    return (usage.input_tokens * p["input"]
            + cache_write * p["cache_write"]
            + cache_read * p["cache_read"]
            + usage.output_tokens * p["output"]) / 1_000_000


def worst_case_cost_usd(model, prompt_tokens=25_000):
    """The most one call could cost: full price on the whole prompt plus MAX_TOKENS of output."""
    p = PRICES[model]
    return (prompt_tokens * p["cache_write"] + MAX_TOKENS * p["output"]) / 1_000_000


# ---------------------------------------------------------------------------
# Run the quiz
# ---------------------------------------------------------------------------
load_dotenv()
client = anthropic.Anthropic()

data_text = pd.read_csv(DATA_FILE).to_csv(index=False)
data_part = DATA_PART.format(data=data_text)
run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
questions = [q for q in QUESTIONS if QUESTION_IDS is None or q["id"] in QUESTION_IDS]
spent_usd = 0.0
stopped_early = False

write_header = not os.path.exists(RESULTS_FILE)
with open(RESULTS_FILE, "a", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    if write_header:
        writer.writerow(["run_time", "model", "question_id", "run", "correct",
                         "model_answer", "expected", "total_seconds", "input_tokens",
                         "cache_write_tokens", "cache_read_tokens", "output_tokens",
                         "thinking_tokens", "cost_usd", "stop_reason", "full_reply",
                         "thinking_summary"])

    for m in MODELS:
        print(f"\n######## {m} ########")
        for q in questions:
            for run in range(1, RUNS + 1):

                # Spend guard: don't start a call that could push us past the limit
                if spent_usd + worst_case_cost_usd(m) > SPEND_LIMIT_USD:
                    print(f"\nSTOPPED: the next call could take spend past ${SPEND_LIMIT_USD:.2f} "
                          f"(spent so far: ${spent_usd:.4f})")
                    stopped_early = True
                    break

                start = time.time()
                with client.messages.stream(
                    model=m,
                    max_tokens=MAX_TOKENS,
                    thinking={"type": "adaptive"},
                    output_config={"effort": EFFORT},
                    messages=[{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": data_part,
                             "cache_control": {"type": "ephemeral", "ttl": "1h"}},
                            {"type": "text", "text": QUESTION_PART.format(question=q["question"])},
                        ],
                    }],
                ) as stream:
                    r = stream.get_final_message()
                total = time.time() - start

                reply = "".join(b.text for b in r.content if b.type == "text").strip()
                thinking_summary = "".join(b.thinking for b in r.content if b.type == "thinking").strip()
                answer = extract_answer(reply)
                correct = is_correct(answer, q["expected"])

                u = r.usage
                details = getattr(u, "output_tokens_details", None)
                thinking_tokens = getattr(details, "thinking_tokens", None)
                cost = call_cost_usd(m, u)
                spent_usd += cost

                writer.writerow([run_time, m, q["id"], run, correct, answer, q["expected"],
                                 round(total, 1), u.input_tokens,
                                 u.cache_creation_input_tokens or 0,
                                 u.cache_read_input_tokens or 0, u.output_tokens,
                                 thinking_tokens, round(cost, 6), r.stop_reason, reply,
                                 thinking_summary])
                f.flush()  # save each row straight away, in case of a crash

                mark = "RIGHT" if correct else "WRONG"
                print(f"{q['id']} run {run}: {mark} | {total:.1f}s | {u.output_tokens} tokens | "
                      f"${cost:.4f} (total ${spent_usd:.4f}) | answer: {answer}")
                if r.stop_reason == "max_tokens":
                    print("   ^ hit the max_tokens limit before finishing")

            if stopped_early:
                break
        if stopped_early:
            break

# ---------------------------------------------------------------------------
# Summary for this run
# ---------------------------------------------------------------------------
df = pd.read_csv(RESULTS_FILE)
df = df[df["run_time"] == run_time]
if len(df) > 0:
    summary = df.groupby("model", sort=False).agg(
        attempts=("correct", "size"),
        correct=("correct", "sum"),
        cut_off=("stop_reason", lambda s: (s == "max_tokens").sum()),
        avg_seconds=("total_seconds", "mean"),
        total_usd=("cost_usd", "sum"),
    )
    summary["accuracy_%"] = (100 * summary["correct"] / summary["attempts"]).round(0)
    summary["usd_per_correct"] = (summary["total_usd"] / summary["correct"]).round(4)
    summary["pence_per_correct"] = (summary["usd_per_correct"] * GBP_PER_USD * 100).round(2)
    print("\n" + summary.round(4).to_string())

print(f"\nTotal spent this run: ${spent_usd:.4f} (about {spent_usd * GBP_PER_USD * 100:.1f}p)")
print(f"Results added to {RESULTS_FILE}")