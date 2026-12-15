# Day 5 – Frontier models via the Claude API

## Goal
Day 4 showed the local models struggling on the hard questions: the 27b was the only one to get any right (70% overall), and most failed attempts were cut off by the token limit. Today I added two frontier models through the Claude API, using the same test, to see:
- how much better a frontier model is on the same questions
- what it costs per correct answer compared with running locally

I picked the two ends of Anthropic's range: **Claude Haiku 5.5** (cheapest) and **Claude Fable 5.2** (most capable, ~80× the price per token).

## Setup
- **New script:** `F1_claude_compare.py`, same questions, prompt wording and marking as `F1_dataset_compare.py`, with Q7 using the corrected key (Verstappen, 191 over his main teammate).
- **Models:** `claude-haiku-5-5` and `claude-fable-5-2`.
- **Runs:** 3 per question per model, 54 attempts in total (plus a 1-run test beforehand).
- **Limits:** `max_tokens` 16,384 (thinking + answer), the same budget as `num_predict` for the local models.
- **Thinking:** adaptive thinking with `effort: "high"`. These models don't accept a fixed thinking budget, so the model decides how much to think, up to the `max_tokens` limit.
- **Prompt caching:** the ~24,000-token data table is cached for 1 hour, so only the first call pays full price for it and later calls read it from the cache.
- **Cost:** worked out per call from the token counts the API returns, converted at 0.78 £/$.

### API setup (first time)
1. Created a Claude Console account and bought **$20 of prepaid credits with auto-reload off**, so spending can never go beyond the balance.
2. Created an API key and stored it in a `.env` file. `.env` is listed in `.gitignore`, so the key is never committed to GitHub.
3. Installed `anthropic` and `python-dotenv` into the `.venv`.
4. Tested with `hello_claude.py` (the Day 2 sky question): Haiku cost $0.000055 and Fable $0.0064.
5. Added a **spend guard** to the test script: before each call it checks whether the worst-case cost of that call could push total spend past $18, and stops if so.

## Results

### Summary (full 3-run test)

| Model | ✅ Right | ❌ Wrong | ⏱ Cut off | Accuracy | Avg time | Avg output tokens | Total cost | Pence per correct |
|---|---|---|---|---|---|---|---|---|
| Haiku 5.5 | **27** | 0 | 0 | **100%** | 13.6 s | 3,840 | $0.059 (4.6p) | **0.17p** |
| Fable 5.2 | **27** | 0 | 0 | **100%** | 12.5 s | 1,413 | $1.68 (131p) | 4.84p |

### Compared with the local models (Day 4)

| Model | Accuracy | Hard questions right | Avg time | Pence per correct |
|---|---|---|---|---|
| qwen3.5 4b | 41% | 0 / 12 | 54 s | 0.34p (electricity) |
| qwen3.5 27b | 70% | 6 / 12 | 132 s | 0.56p (electricity) |
| Claude Haiku 5.5 | 100% | 12 / 12 | 14 s | **0.17p** |
| Claude Fable 5.2 | 100% | 12 / 12 | 12 s | 4.84p |

Local costs count electricity only, not the cost of the RTX 5090.

### Easy vs hard

| Model | Easy (Q1–Q5): avg time / avg output | Hard (Q6–Q9): avg time / avg output | Cost easy / hard |
|---|---|---|---|
| Haiku 5.5 | 5.2 s / 1,401 tokens | 24.2 s / 6,888 tokens | $0.014 / $0.044 |
| Fable 5.2 | 6.0 s / 559 tokens | 20.5 s / 2,481 tokens | $0.42 / $1.26 |

### Average output tokens per question

| Model | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 |
|---|---|---|---|---|---|---|---|---|---|
| Haiku 5.5 | 723 | 1,016 | 3,596 | 1,520 | 152 | 8,330 | 8,123 | 9,134 | 1,966 |
| Fable 5.2 | 534 | 289 | 1,080 | 793 | 98 | 3,749 | 2,767 | 1,983 | 1,423 |

No attempt came close to the 16,384-token limit. Haiku's largest was 11,443 tokens and Fable's 3,931.

### Spend
| Run | Haiku | Fable | Total |
|---|---|---|---|
| 1-run test | $0.027 | $0.93 | $0.95 |
| Full 3-run test | $0.059 | $1.68 | $1.74 |
| **Day total** | | | **$2.69 of $20** |

## What I learned

1. **Both frontier models got everything right.** 27/27 each, including Q6, which no local model finished within the token limit on Day 4. The test has hit the ceiling again: it can no longer tell Haiku and Fable apart.
2. **Haiku is the value winner.** It was more accurate, ~10× faster and cheaper per correct answer (0.17p) than any of my local models, even counting only electricity for the local runs.
3. **Haiku thinks much longer, Fable thinks less.** Haiku used ~2.7× as many output tokens as Fable (3,840 against 1,413 on average, and 4.6× more on Q8). Being cheap per token makes up for it: Fable's tokens cost 80× more.
4. **Haiku is faster per token.** About 280 tokens/s against about 110 for Fable, so the two end up with similar total times even though Haiku writes far more.
5. **Prompt caching made a big difference.** The data table is ~24,000 tokens and goes into every call. Without caching, Fable would pay about $0.19 per call just to read it; with caching it pays about $0.005. The 1-hour cache from the test run was still alive for the full run, so the full run didn't need a single cache write.
6. **A right answer doesn't mean right working.** The marker only checks the `ANSWER:` line. Haiku's working had several mistakes that didn't affect its final answers (see the table below). Fable's working was clean and very consistent: its three Q9 answers were word for word the same.
7. **Background knowledge can leak in.** Haiku twice said there were "24 races" when the table has 23. The 2026 calendar was originally announced as 24 rounds, so this almost certainly came from training data, not the table. The dataset is the full 2026 season (Abu Dhabi was the 23rd and final round). Because most of these races happened after the models' training data ends, they have to work from the table rather than memory, which makes it a good test dataset.
8. **Output tokens decide the cost, not input.** My worst-case estimate assumed every call might use the full 16,384 tokens (~$18 for Fable). In practice Fable never used more than ~3,900, so the real cost was under a tenth of that.

### Mistakes in the working (answers still marked right)

| Model | Q | Run | Mistake in the working | Actual |
|---|---|---|---|---|
| Haiku | Q1 | 1 | Refers to "all 24 races" | 23 races |
| Haiku | Q7 | 1 | Lawson 78 points; Racing Bulls gap 42 | 70 for Racing Bulls; gap 34 |
| Haiku | Q7 | 2 | Hadjar started 19 races | 20 |
| Haiku | Q8 | 2 | Says finishing "9th or lower" scores 0 | 9th and 10th score points |
| Haiku | Q9 | 2 | Says "24 races", lists 11 Leclerc wins then recounts to 10 mid-answer | 23 races; 10 |

## Next steps
- Day 6: harder questions to separate Haiku and Fable
- Possibly try `effort: "medium"` or `"low"` to see how much cost can be saved before accuracy drops.

## Files
- `F1_claude_compare.py` – runs the test on Claude via the API, marks answers, logs tokens, cache use and cost, with a spend guard
- `hello_claude.py` – first API test (sky question)
- `day5_results.csv` – every attempt, including full replies and thinking summaries
- `day-05.md` – this write-up
- `.env` – API key (**not committed**, listed in `.gitignore`)