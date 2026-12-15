# Day 4 – Local models on harder questions

## Goal
Day 3's 5-question quiz was too easy at the top: the 27b scored 15/15, so frontier models would score the same and the comparison would show nothing. Before adding Claude and GPT, I made the quiz harder:

- **Stricter marking on the original 5 questions.** Answers now need the number as well as the name (e.g. "Stroll, 14"). On Day 3 the 27b got credit for "Stroll" with the wrong DNF count.
- **4 new hard questions** that need several steps of working, not just looking something up: running championship standings, teammate points gaps, runs of consecutive races, and a race-by-race head-to-head.

## Setup
- **Data:** 2026 F1 race results CSV (same copy as Day 3), pasted into every prompt (~20,000 tokens).
- **Models:** qwen3.5 0.8b, 4b, 9b and 27b via Ollama on an RTX 5090.
- **Runs:** 3 per question per model, 108 attempts in total.
- **Limits:** `num_predict` 16,384 output tokens (thinking + answer), `num_ctx` 40,960.
- **Energy:** GPU energy measured with pynvml, costed at 26p/kWh.

## Questions and answer key
Answer key worked out with my own pandas script (`F1_Answers.py`).

| # | Level | Question (short) | Expected |
|---|---|---|---|
| Q1 | Easy | Largest gap between 1st and 2nd | Qatar, 31.476 s |
| Q2 | Easy | Most points in first 5 races | Antonelli, 118 |
| Q3 | Easy | Most DNFs | Stroll, 14 |
| Q4 | Easy | Most fastest laps | Antonelli, 8 |
| Q5 | Easy | Monaco winner | Antonelli |
| Q6 | Hard | Different drivers holding 2nd in the standings | 4: Russell, Antonelli, Verstappen, Hamilton |
| Q7 | Hard | Biggest points gap over a teammate | Verstappen, 191 *(corrected from 177, see below)* |
| Q8 | Hard | Longest run of consecutive points finishes | Antonelli, 14 |
| Q9 | Hard | Races Hamilton finished ahead of Leclerc | 13 |

### Correction: Q7 answer key
My original key said Verstappen by 177, and the quiz marked the 27b's answer of 191 as wrong. The 27b was right. Red Bull has **three** drivers in the data: Verstappen (321 points), Hadjar (130) and Liam Lawson (14 points in 3 races as a stand-in). My `transform("sum") - Points` step subtracted both Hadjar's and Lawson's points (321 − 144 = 177). Compared with his main teammate Hadjar, the gap is 321 − 130 = **191**. I've changed the key to 191 and re-marked that attempt as right. The tables below include the correction. For future runs the question will say "main teammate (the other driver who started the most races for that team)".

## Results

Every attempt ended in one of three ways:
- ✅ **Right:** finished and matched the answer key
- ❌ **Wrong:** finished with an incorrect answer
- ⏱ **Cut off:** hit the 16,384-token limit while still thinking, so it never gave an answer (marked wrong by the quiz)

### Summary

| Model | ✅ Right | ❌ Wrong | ⏱ Cut off | Accuracy | Right when it finished | Avg time | Total energy | Energy on cut-off runs | Wh per correct | Pence per correct |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.8b | 1 | 6 | 20 | 4% | 1 / 7 | 40 s | 68.0 Wh | 52.0 Wh (76%) | 68.0 | 1.77p |
| 4b | 11 | 3 | 13 | 41% | 11 / 14 | 54 s | 142.8 Wh | 89.6 Wh (63%) | 13.0 | **0.34p** |
| 9b | 10 | **0** | 17 | 37% | **10 / 10** | 73 s | 210.9 Wh | 170.0 Wh (81%) | 21.1 | 0.55p |
| 27b | **19** | **0** | 8 | **70%** | **19 / 19** | 132 s | 406.9 Wh | 211.0 Wh (52%) | 21.4 | 0.56p |

The whole run took about 2¼ hours of GPU time and used 829 Wh, which cost about 21.5p.

### Easy vs hard

| Model | Easy (15 attempts) ✅ / ❌ / ⏱ | Hard (12 attempts) ✅ / ❌ / ⏱ |
|---|---|---|
| 0.8b | 1 / 3 / 11 | 0 / 3 / 9 |
| 4b | 11 / 2 / 2 | 0 / 1 / 11 |
| 9b | 10 / 0 / 5 | 0 / 0 / 12 |
| 27b | 13 / 0 / 2 | 6 / 0 / 6 |

### Every attempt, by question (run 1, 2, 3)

| Model | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 |
|---|---|---|---|---|---|---|---|---|---|
| 0.8b | ⏱⏱⏱ | ⏱❌⏱ | ⏱⏱⏱ | ❌⏱⏱ | ✅⏱❌ | ⏱⏱⏱ | ⏱⏱❌ | ⏱⏱⏱ | ⏱❌❌ |
| 4b | ✅✅✅ | ✅✅✅ | ⏱❌⏱ | ✅❌✅ | ✅✅✅ | ⏱⏱⏱ | ⏱⏱⏱ | ⏱⏱⏱ | ⏱❌⏱ |
| 9b | ✅✅✅ | ✅⏱✅ | ⏱⏱⏱ | ✅✅⏱ | ✅✅✅ | ⏱⏱⏱ | ⏱⏱⏱ | ⏱⏱⏱ | ⏱⏱⏱ |
| 27b | ✅✅✅ | ✅✅✅ | ✅⏱⏱ | ✅✅✅ | ✅✅✅ | ⏱⏱⏱ | ⏱⏱✅ | ✅⏱✅ | ✅✅✅ |

### The wrong answers

| Model | Q | Run | Answer given | Expected |
|---|---|---|---|---|
| 0.8b | Q2 | 2 | George Russell | Antonelli, 118 |
| 0.8b | Q4 | 1 | Said the Set Fastest Lap column had no values | Antonelli, 8 |
| 0.8b | Q5 | 3 | `<your answer>` (copied the placeholder from the prompt) | Antonelli |
| 0.8b | Q7 | 3 | George Russell | Verstappen, 191 |
| 0.8b | Q9 | 2 | 2 | 13 |
| 0.8b | Q9 | 3 | 0 | 13 |
| 4b | Q3 | 2 | Fernando Alonso, 8 | Stroll, 14 |
| 4b | Q4 | 2 | Kimi Antonelli, 7 (missed Brazil) | Antonelli, 8 |
| 4b | Q9 | 2 | 11 | 13 |

## What I learned

1. **The harder questions worked.** No model got full marks, and the models are now clearly separated, so there is room for Claude and GPT to show a difference.
2. **The token limit decided most of the results.** 58 of the 108 attempts were cut off before they answered, and only 9 gave a wrong answer. The 9b and the 27b never gave a wrong answer: the 9b was right in all 10 runs it finished but ran out of tokens in the other 17. So its 37% mostly reflects the thinking limit, not its ability.
3. **Q6 was never finished.** No model, including the 27b, worked out the standings after every race within the limit. It's the best test for the frontier models.
4. **The 27b is the only local model to get any hard question right:** Q9 three times out of three, Q8 twice and Q7 once.
5. **Cut-off runs wasted most of the energy.** Between 52% (27b) and 81% (9b) of each model's energy went on runs that never produced an answer. A 27b cut-off cost about 26 Wh and nearly 4 minutes, about two and a half times a typical correct answer (~10.3 Wh).
6. **The 4b is still the cheapest per correct answer** (0.34p). It gets most easy questions right quickly and cheaply, but it got none of the hard ones right.
7. **The 0.8b gets stuck.** Its replies go round in circles ("Wait, re-reading…") and it once answered with the template placeholder. A bigger limit is unlikely to help.
8. **Asking for the count caught a real mistake again:** the 4b said "Antonelli, 7" for fastest laps. Under Day 3's name-only marking that would have counted as right.
9. **Answer keys need checking too.** The one "wrong" answer from the 27b was a mistake in my key, not the model's (see the Q7 correction). When a strong model disagrees with the key, check the key.

## To check / next steps
- ~~**Q7 answer key:** check for a third Red Bull driver.~~ Done: Lawson stood in for 3 races. Key corrected to 191 and the question reworded to say "main teammate".
- **Add Claude and GPT via their APIs** with the same questions and the **same 16,384 output-token limit**, so every model has the same thinking budget.
- **Later experiment:** rerun the hard questions with a bigger limit (`num_predict` 32,768, `num_ctx` ~65,536) to see how many cut-offs become right answers, and what that costs in energy.

## Files
- `quiz.py` – runs the quiz, marks answers, logs time, tokens and energy
- `F1_Answers.py` – my pandas answer key
- `day4_results.csv` – every attempt, including the full replies
- `day-04-local-results.md` – this write-up