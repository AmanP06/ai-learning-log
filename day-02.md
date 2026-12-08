# Day 2 – Calling local models from Python

## Goal
Move from chatting with models in a terminal window to controlling them from Python scripts, and set up proper Git/GitHub habits along the way.

## What I did
- Created my first GitHub repo (`ai-learning-log`), cloned it into VS Code, and practised the edit → commit → push routine
- Set up a Python virtual environment (`.venv`) and installed the `ollama` Python library
- Added a `.gitignore` so the virtual environment isn't uploaded to GitHub
- Wrote `hello.py` – sends a single prompt to a local model and prints the reply
- Wrote `compare.py` – sends the same prompt to several models and saves speed, token count and the answer to `results.csv`
- Extended `compare.py` to measure **GPU energy use** per answer (Wh, average watts, joules per token) using NVIDIA's `nvidia-ml-py` library
- Ran the comparison **three times** and averaged the results

## How it works
While Ollama is running, it acts as a local server on my PC. My Python scripts send prompts to that server through its API, the same way apps talk to cloud models like Claude or ChatGPT.

For energy, the GPU keeps a running total of the energy it has used. The script reads that total before and after each answer, and the difference is the energy that answer used.


## Results
Prompt: *"Explain why the sky is blue in two sentences."*
Hardware: RTX 5090 (32 GB VRAM)

### First run (single run, no energy measurement)

| Model | Tokens/sec | Tokens generated | Total time |
|---|---|---|---|
| qwen3.5:0.8b | 427.8 | 3,072 | 9.7s |
| qwen3.5:4b | 262.7 | 1,338 | **7.7s** |
| qwen3.5:9b | 193.8 | 939 | 8.5s |
| qwen3.5:27b | 76.5 | 887 | 25.9s |

### Averaged over 3 runs (with energy)

| Model | Avg time | Avg energy | Tokens (lowest–highest) | Tokens/sec | Joules/token | Avg power |
|---|---|---|---|---|---|---|
| qwen3.5:0.8b | 11.9s | 0.50 Wh | 2,654 – 6,411 | 438 | 0.42 | ~150 W |
| qwen3.5:4b | **9.1s** | **0.48 Wh** | 881 – 1,910 | 265 | 1.29 | ~195 W |
| qwen3.5:9b | 18.2s | 0.88 Wh | 874 – 2,371 | 193 | 2.34 | ~170 W |
| qwen3.5:27b | 15.1s | 1.57 Wh | 1,027 – 1,260 | 76 | 4.94 | ~373 W |

GPU idle power: ~61 W


## What I learned
- **Tokens/sec isn't the same as speed to an answer.** The 0.8b model generates tokens over 5× faster than the 27b, but the 4b model gave its answer quickest.
- **Most of the tokens were hidden "thinking".** Each final answer is only about 50 words (around 70 tokens), but the models generated between 887 and 3,072 tokens. The smaller the model, the longer it reasoned before answering. The 0.8b model thought for over 3,000 tokens to write two sentences.
- **All four models followed the instruction** and gave exactly two sentences.
- **Quality:** the 0.8b answer had a grammar slip ("appear blue color"). The 4b, 9b and 27b answers were all accurate and well written, with little to separate them on an easy question like this.
- **Model size → speed trade-off:** tokens/sec dropped steadily as models got bigger (428 → 263 → 194 → 77).
- **The 4b is the best value for this task.** Over 3 runs it was the fastest and used the least energy per answer, and it was correct every time.
- **Most efficient per token ≠ most efficient per answer.** The 0.8b uses the least energy per token (0.42 J) but writes about 3× as many tokens, so per answer it costs the same as the 4b.
- **Speed is fixed, output length isn't.** Tokens/sec varied by less than 3% between runs, but the number of tokens generated varied hugely (the 0.8b ranged from 2,654 to 6,411). Models choose each word with some randomness (temperature), so how long they think changes every run. **One run proves very little.**
- **Bigger models are more consistent.** The 27b's token count stayed between 1,027 and 1,260 and its power draw sat at ~373 W every run. The small models wandered much more.
- **Small models can be confidently wrong.** All three 0.8b answers in the repeat runs contained an error or a line that made no sense, e.g. "most visible light bounce[s] back toward us". The 4b, 9b and 27b were correct every time.
- **Loading costs time and energy.** On the first run, the 27b spent about 14 seconds loading into VRAM before answering. The 9b showed 7–14 seconds of extra time on every repeat run, which looks like it was being reloaded each time, since I can't keep all four models in 32 GB of VRAM at once. That's why it came out slower on average than the 27b.
- **The GPU rarely runs flat out.** Even the 27b drew ~373 W, well short of the 5090's ~575 W maximum. Generating text is mostly limited by how fast the GPU can read the model from memory, not by raw computing power.
- **Energy per answer is tiny.** The most expensive answer (27b, ~1.6 Wh) works out at about 0.04p at around 25p/kWh.
