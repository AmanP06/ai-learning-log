# Day 1 - Running local models

## What I did
- Installed Ollama, Git, VS Code, Python
- Ran qwen3.5:4b, qwen3:9b and qwen3:27b locally on an RTX 5090


Same question for each model: "what does a kingfisher eat?" (Qwen 3.5 family, Ollama, RTX 5090 32 GB)

| Model | Size on GPU | Processor | Speed (tok/s) | Tokens written | Total time | Quality (1 to 5) | Notes |
|---|---|---|---|---|---|---|---|
| qwen3.5:4b | 4.2 GB | 100% GPU | 207 | 1,666 | 22.0 s* | 2 | Invented species and facts |
| qwen3.5:9b | 6.7 GB | 100% GPU | 179 | 986 | 5.6 s | 3 | Mostly right, a few slips |
| qwen3.5:27b | 18 GB | 100% GPU | 75 | 754 | 10.5 s | 4 | Nearly all correct |

*Includes one-off GPU warm-up.

## What I learned
- Bigger models need more VRAM and run slower, but make fewer (and subtler) mistakes.
- Speed is limited by how fast the GPU can read the model from memory.
- Even the 27B model got a fact wrong, so you can't trust model output blindly.
