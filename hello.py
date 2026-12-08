import ollama

response = ollama.chat(
    model="qwen3.5:27b",
    messages=[
        {"role": "user", "content": "In two sentences, what is a token in an LLM?"}
    ],
)

print(response["message"]["content"])

