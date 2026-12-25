from dotenv import load_dotenv
from groq import Groq
import os

load_dotenv(override=True)

api_key = os.getenv("GROQ_API_KEY")
model = os.getenv("GROQ_MODEL")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing from .env")

client = Groq(api_key=api_key)

response = client.chat.completions.create(
    model=model,
    messages=[
        {
            "role": "user",
            "content": "Explain engineering change impact analysis in two sentences."
        }
    ],
    max_completion_tokens=300
)

print("Model:", model)
print("Response:")
print(response.choices[0].message.content)