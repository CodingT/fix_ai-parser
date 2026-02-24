from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url=os.getenv("AI_BASE_URL", "https://openrouter.ai/api/v1"),
    api_key=os.getenv("AI_API_KEY")
)

models = [
    "google/gemini-2.0-flash-exp:free",
    "google/gemini-2.0-flash-exp",
    "google/gemini-2.0-flash-lite-preview-02-05:free",
    "openrouter/free"
]

print(f"Testing with Base URL: {client.base_url}")

for m in models:
    print(f"Testing model: {m}...", end=" ", flush=True)
    try:
        response = client.chat.completions.create(
            model=m,
            messages=[{"role": "user", "content": "Hi"}],
            max_tokens=10
        )
        print("✅ SUCCESS")
        break
    except Exception as e:
        print(f"❌ FAILED: {str(e)}")
