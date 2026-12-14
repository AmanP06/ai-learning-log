import csv
import os
import re
import time
from datetime import datetime
import ollama
import pandas as pd
import pynvml

DATA_FILE = "Formula1_2026Season_RaceResults.csv"
RESULTS_FILE = "day3_results.csv"
MODELS =  ["qwen3.5:0.8b", "qwen3.5:4b", "qwen3.5:9b", "qwen3.5:27b"]
RUNS = 3
PENCE_PER_KWH = 26  # pence per kWh

OPTIONS = {"num_ctx": 40960, "num_predict": 16384,}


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
     "question": "Using season points totals, which driver scored the most points more than their teammate, and by how many points?",
     "expected": ["Verstappen", 177]},
    {"id": "Q8",
     "question": "What was the longest run of consecutive races in which a driver scored points? Give the driver and the number of races. A race the driver did not take part in ends the run.",
     "expected": ["Antonelli", 14]},
    {"id": "Q9",
     "question": "At Ferrari, in how many races did Lewis Hamilton finish ahead of Charles Leclerc? A classified finish beats a non-classified one; if neither was classified, it counts for neither.",
     "expected": [13]},
]

PROMPT_TEMPLATE = """Here is a table of Formula 1 race results from the 2026 season, in CSV format:

{data}

Answer this question using only the data in the table above.
Question: {question}

Think it through, then finish your reply with one final line in exactly this format:
ANSWER: <your answer>"""




def gpu_energy_joules():
    # Total energy the GPU has used since the driver loaded (reported in millijoules)
    return pynvml.nvmlDeviceGetTotalEnergyConsumption(gpu) / 1000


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




data_text = pd.read_csv(DATA_FILE).to_csv(index=False)
run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

pynvml.nvmlInit()
gpu = pynvml.nvmlDeviceGetHandleByIndex(0)

e0 = gpu_energy_joules()
time.sleep(10)
idle_watts = (gpu_energy_joules() - e0) / 10
print(f"Idle GPU power: {idle_watts:.0f} W")

write_header = not os.path.exists(RESULTS_FILE)
with open(RESULTS_FILE, "a", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    if write_header:
        writer.writerow(["run_time", "model", "question_id", "run", "correct",
                         "model_answer", "expected", "total_seconds", "prompt_tokens",
                         "output_tokens", "energy_wh", "done_reason", "full_reply"])

    # Models on the OUTSIDE loop, so each model loads once and answers everything
    for m in MODELS:
        print(f"\n######## {m} ########")
        for q in QUESTIONS:
            prompt = PROMPT_TEMPLATE.format(data=data_text, question=q["question"])
            for run in range(1, RUNS + 1):
                try:
                    e_start = gpu_energy_joules()
                    start = time.time()
                    r = ollama.generate(model=m, prompt=prompt, options=OPTIONS)
                    total = time.time() - start
                    energy_wh = (gpu_energy_joules() - e_start) / 3600
                except Exception as err:
                    print(f"{q['id']} run {run}: FAILED ({err})")
                    continue

                reply = r["response"].strip()
                answer = extract_answer(reply)
                correct = is_correct(answer, q["expected"])
                prompt_tokens = r.get("prompt_eval_count", 0)
                done_reason = r.get("done_reason", "")

                writer.writerow([run_time, m, q["id"], run, correct, answer,
                                 q["expected"], round(total, 1), prompt_tokens,
                                 r["eval_count"], round(energy_wh, 3), done_reason, reply])
                f.flush()  # save each row straight away, in case of a crash

                mark = "RIGHT" if correct else "WRONG"
                print(f"{q['id']} run {run}: {mark} | {total:.1f}s | {energy_wh:.3f} Wh | "
                      f"{r['eval_count']} tokens | answer: {answer}")
                if done_reason == "length":
                    print("   ^ hit the num_predict limit before finishing")

pynvml.nvmlShutdown()

# ---------------------------------------------------------------------------
# Summary for this run
# ---------------------------------------------------------------------------
df = pd.read_csv(RESULTS_FILE)
df = df[df["run_time"] == run_time]
summary = df.groupby("model", sort=False).agg(
    attempts=("correct", "size"),
    correct=("correct", "sum"),
    avg_seconds=("total_seconds", "mean"),
    total_wh=("energy_wh", "sum"),
)
summary["accuracy_%"] = (100 * summary["correct"] / summary["attempts"]).round(0)
summary["wh_per_correct"] = (summary["total_wh"] / summary["correct"]).round(3)
summary["pence_per_correct"] = (summary["wh_per_correct"] / 1000 * PENCE_PER_KWH).round(4)
print("\n" + summary.round(2).to_string())
print(f"\nResults added to {RESULTS_FILE}")
