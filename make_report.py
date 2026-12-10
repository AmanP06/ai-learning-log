"""
Turn quiz results into a readable Markdown report.

Usage:
    python make_report.py                      # reads quiz_results.csv
    python make_report.py day3_results.csv     # or any results file you name

It reports on the most recent run in the file (set RUN_TIME to pick another)
and writes <results name>_report.md. Open it in VS Code and press
Ctrl+Shift+V to see it formatted, or view it on GitHub.
"""

import json
import sys
from pathlib import Path

import pandas as pd

RESULTS_FILE = sys.argv[1] if len(sys.argv) > 1 else "quiz_results.csv"
REPLIES_FILE = RESULTS_FILE.replace(".csv", "_replies.jsonl")
REPORT_FILE = RESULTS_FILE.replace(".csv", "_report.md")
RUN_TIME = None   # None = the latest run. Or paste one, e.g. "2026-12-10 15:02:54"


def md_table(rows, headers):
    """Build a Markdown table from a list of rows."""
    def clean(v):
        return str(v).replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(clean(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def collapsible(title, text):
    """A section that stays folded until clicked (works on GitHub and in VS Code preview)."""
    return f"<details>\n<summary>{title}</summary>\n\n```text\n{text}\n```\n\n</details>\n"


# ---------------------------------------------------------------------------
# Load the results for one run
# ---------------------------------------------------------------------------
df = pd.read_csv(RESULTS_FILE)
run_time = RUN_TIME or df["run_time"].max()
df = df[df["run_time"] == run_time].copy()
models = list(df["model"].unique())        # keeps the order they were run in
questions = list(df["question_id"].unique())

# Full replies and thinking: from the replies file if there is one,
# otherwise from the old full_reply column.
replies = {}
if Path(REPLIES_FILE).exists():
    with open(REPLIES_FILE, encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            replies[(rec["run_time"], rec["model"], rec["question_id"], rec["run"])] = rec

def get_text(row):
    rec = replies.get((row["run_time"], row["model"], row["question_id"], row["run"]), {})
    reply = rec.get("reply") or row.get("full_reply")
    reply = "" if pd.isna(reply) else str(reply)
    return reply.strip(), rec.get("thinking", "")


# ---------------------------------------------------------------------------
# Build the report
# ---------------------------------------------------------------------------
out = [f"# Quiz results: run of {run_time}\n",
       f"Results file: `{RESULTS_FILE}`. Each question was asked "
       f"{int(df['run'].max())} time(s) per model.\n"]

# 1. Summary per model
out.append("## Summary\n")
rows = []
for m in models:
    d = df[df["model"] == m]
    n_correct = int(d["correct"].sum())
    wh = d["energy_wh"].sum()
    rows.append([m, f"{n_correct}/{len(d)}", f"{100 * n_correct / len(d):.0f}%",
                 f"{d['total_seconds'].mean():.1f}", f"{wh:.1f}",
                 f"{wh / n_correct:.2f}" if n_correct else "n/a",
                 int((d["done_reason"] == "length").sum())])
out.append(md_table(rows, ["Model", "Correct", "Accuracy", "Avg seconds",
                           "Total Wh", "Wh per correct", "Hit token limit"]) + "\n")

# 2. Scoreboard: questions down the side, models across the top
out.append("## Scoreboard (correct / attempts)\n")
rows = []
for q in questions:
    row = [q]
    for m in models:
        d = df[(df["question_id"] == q) & (df["model"] == m)]
        row.append(f"{int(d['correct'].sum())}/{len(d)}")
    rows.append(row)
out.append(md_table(rows, ["Question"] + models) + "\n")

# 3. Every attempt, grouped by model, then question
out.append("## Every attempt\n")
for m in models:
    out.append(f"### {m}\n")
    for q in questions:
        d = df[(df["question_id"] == q) & (df["model"] == m)].sort_values("run")
        if d.empty:
            continue
        first = d.iloc[0]
        heading = f"#### {q}: {first['question']}" if "question" in d.columns else f"#### {q}"
        out.append(heading + "\n")
        out.append(f"**Expected:** {first['expected']}\n")
        rows = []
        for _, r in d.iterrows():
            answer = r["model_answer"] if pd.notna(r["model_answer"]) else "(no answer)"
            finished = "yes" if r["done_reason"] == "stop" else "no, hit token limit"
            rows.append([int(r["run"]), "RIGHT" if r["correct"] else "WRONG", answer,
                         r["total_seconds"], int(r["output_tokens"]), r["energy_wh"], finished])
        out.append(md_table(rows, ["Run", "Result", "Model's answer", "Seconds",
                                   "Tokens", "Wh", "Finished?"]) + "\n")
        for _, r in d.iterrows():
            reply, thinking = get_text(r)
            if thinking:
                out.append(collapsible(f"Run {int(r['run'])}: thinking", thinking))
            out.append(collapsible(f"Run {int(r['run'])}: reply", reply or "(empty: the model "
                                   "ran out of tokens while still thinking)"))

Path(REPORT_FILE).write_text("\n".join(out), encoding="utf-8")
print(f"Report written to {REPORT_FILE} ({len(df)} attempts, {len(models)} models)")