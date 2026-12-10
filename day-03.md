# Day 3 – Testing local models on real data

## Goal
Give the models a task harder than "why is the sky blue": a real dataset and questions with exact right answers. That way I can measure **accuracy** alongside speed and energy, and mark every answer automatically.

## The data
- **Dataset:** 2026 Formula 1 season race results (`Formula1_2026Season_RaceResults.csv`) from the [toUpperCase78/formula1-datasets](https://github.com/toUpperCase78/formula1-datasets) repo.
- One row per driver per race, 23 races (Australia to Abu Dhabi), columns: Track, Position, No, Driver, Team, Starting Grid, Laps, Time/Retired, Points, Set Fastest Lap, Fastest Lap Time.
- I first looked at lap-by-lap data from the TracingInsights repo, but it was stored column by column across 42 cryptic fields per lap. The race results table is smaller, already a normal table, and better suited to questions with one right answer.

## What I did
1. **Built an answer key with pandas.** I wrote the analysis myself (helped by Claude) (filter → `groupby` → `sum`/`size` → sort) to get the correct answer to each question before any model saw the data.
2. **Wrote `F1_dataset_compare.py`.** It pastes the whole table into the prompt, asks each model each question, and tells it to finish with a line `ANSWER: ...`. It pulls out that line, marks it against the answer key, and logs time, tokens and GPU energy (same `pynvml` method as Day 2).
3. **Made `make_report.py`.** It turns the results into a readable Markdown report: a summary per model, a scoreboard, and every attempt with the full reply in a folded section.
4. **Ran every model 3 times on every question:** 4 models × 5 questions × 3 runs = 60 answers, about 50 minutes in total.

## The questions
| ID | Question | Type |
|---|---|---|
| Q1 | Which race had the largest gap between 1st and 2nd, and how big was it? | Find the maximum across 23 races |
| Q2 | Which driver scored the most points across the first 5 races? | Filter + add up |
| Q3 | Which driver had the most DNFs? | Count across ~500 rows |
| Q4 | Which driver has the most fastest laps (Set Fastest Lap column)? | Count across ~500 rows |
| Q5 | Who won in Monaco? | Simple lookup |

## How it works
- **The prompt is about 20,000 tokens**, almost all of it the table. Ollama's default context window is far smaller and **silently cuts off** anything that doesn't fit, so I set `num_ctx` myself and checked the reported prompt token count.
- **The table goes first and the question last.** Ollama can then reuse its work reading the table when only the question changes.
- **Models are the outer loop.** Each model loads once and answers all 15 questions, which avoids the reloading that slowed the 9b on Day 2.
- **`num_predict` caps how many tokens a model can write**, thinking included, so one model can't think forever and stall the run.

Hardware: RTX 5090 (32 GB VRAM). Idle GPU power: 85 W. Electricity: 25p/kWh.

## Results

### First run: 1 run each, 8,192-token limit
11 of 20 answers hit the token limit before the model finished thinking. That limit decided the results more than the models did, so I doubled it to 16,384 and raised `num_ctx` to 40,960 to make room.

### Final run: 3 runs each, 16,384-token limit

| Model | Accuracy | Avg time | Total energy | Wh per correct | Pence per correct | Hit token limit |
|---|---|---|---|---|---|---|
| qwen3.5:0.8b | 7% (1/15) | 39s | 33.6 Wh | 33.6 | 0.87p | 13 |
| qwen3.5:4b | 80% (12/15) | 38s | 52.6 Wh | **4.4** | **0.11p** | 3 |
| qwen3.5:9b | 73% (11/15) | 48s | 74.2 Wh | 6.7 | 0.18p | 4 |
| qwen3.5:27b | **100% (15/15)** | 67s | 109.7 Wh | 7.3 | 0.19p | 0 |

**Scoreboard (correct out of 3):**

| Question | 0.8b | 4b | 9b | 27b |
|---|---|---|---|---|
| Q1 Biggest gap | 0/3 | 3/3 | 3/3 | 3/3 |
| Q2 Points, first 5 races | 0/3 | 3/3 | 3/3 | 3/3 |
| Q3 Most DNFs | 0/3 | 0/3 | 0/3 | 3/3 |
| Q4 Most fastest laps | 0/3 | 3/3 | 2/3 | 3/3 |
| Q5 Monaco winner | 1/3 | 3/3 | 3/3 | 3/3 |

Full details of every attempt are in `day3_results_report.md`.

## What I learned
- **Only the 27b could do the hardest counting task.** On Q3 (most DNFs) the 4b and 9b ran out of thinking room on all 6 attempts, even with the doubled limit. Counting through ~500 rows is beyond them within a sensible budget.
- **The 4b is still the most efficient,** as on Day 2: 80% accuracy at 4.4 Wh per correct answer. It beat the 9b, whose one extra failure used 9.7 Wh for nothing.
- **The 27b costs ~70% more energy per correct answer than the 4b but never gave a wrong final answer.** At under 0.2p per answer, the real trade-off is speed against reliability, not money.
- **How hard the question is matters more than how big the model is.** Q5 (a simple lookup) took 2–7 seconds and under 0.8 Wh on every model above the 0.8b. The 27b's three Q3 attempts alone used ~51 Wh, nearly half its total for the whole run.
- **Failed attempts still cost energy.** A model that thinks until it hits the limit uses the most energy of all and produces nothing, which is why "Wh per correct answer" is a fairer measure than energy per answer.
- **The 0.8b isn't usable for this.** It hit the limit on 13 of 15 attempts. In one it got stuck in a loop repeating "Wait, let's look at the row…" until it was cut off. In another it copied the prompt's template and answered, literally, `ANSWER: <your answer>`.
- **A right answer doesn't mean right working.** The 27b counted Stroll's DNFs as 14, 14 and 13 across its three runs. In the run that said 13, it claimed it had left out Australia, but the race it had actually dropped was the Netherlands. Its explanation didn't match what it had done. The 4b counted Antonelli's fastest laps as 7 in two runs and 8 in one, and still named the right driver each time.
- **Results vary run to run.** The same model on the same question used anywhere from 6,500 to 13,400 tokens (4b, Q1), so 3 runs is the minimum before trusting a result.

## Limitations of the marking
- **It only checks the final name**, so the miscounts above were still marked correct. The 27b's "100%" really means "100% right driver", not "100% right working".
- A number counts as matched if it appears anywhere on the answer line, so a hedged answer like "13 (or 14)" would slip through.

## Problems I hit (and fixed)
- **The lap-time data was too messy** for a first analysis task (column-oriented JSON, missing values stored as the text `"None"`), so I switched to the race results table.
- **The `Position` column is text, not numbers,** because non-classified drivers are marked `NC`. Converting it with `pd.to_numeric(..., errors="coerce")` turns `NC` into blanks.
- **There's no race-number column,** so "first 5 races" needed one making with `pd.factorize(df["Track"])`, which relies on the rows being in calendar order.
- **The 8,192-token limit cut off over half the answers** in the first run. Raising it to 16,384 (and `num_ctx` to 40,960 so it all fits) fixed most of that.
- **The results CSV was unreadable:** every full reply ran to dozens of lines, so one row spilled over a whole screen. I wrote `make_report.py` to turn it into a readable report.

## Files
- `data/Formula1_2026Season_RaceResults.csv`: the dataset
- `F1_dataset_compare.py`: runs the test
- `make_report.py`: builds the readable report
- `day3_results.csv`: raw results from both Day 3 runs
- `day3_results_report.md`: readable report of the final 3-run test

## Next (Day 4)
- **Make the marking stricter:** ask for the count as well as the name (e.g. "Stroll, 14 DNFs") and add the numbers to the answer key.
- **Add frontier models through their APIs** (Claude and GPT) and run the same test.
- **Compare pence per correct answer** across local and cloud models. API keys go in a `.env` file that is listed in `.gitignore`, never committed.