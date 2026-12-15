from dotenv import load_dotenv
import anthropic

load_dotenv()

client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-fable-5-2",
    max_tokens=200,
    messages=[
        {"role": "user", "content": "Why is the sky blue? Answer in two sentences."}
    ],
)

for block in response.content:
    if block.type == "text":
        print(block.text)

input_tokens = response.usage.input_tokens
output_tokens = response.usage.output_tokens
cost = input_tokens / 1_000_000 * 8 + output_tokens / 1_000_000 * 40

print("Input tokens:", input_tokens)
print("Output tokens:", output_tokens)
print(f"Cost: ${cost:.6f}")