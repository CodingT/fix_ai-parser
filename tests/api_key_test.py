from openai import OpenAI
import openai

client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key="YOUR_API_KEY_HERE")

def get_ai_response(prompt):
    # Try the specific model first
    models_to_try = ["google/gemini-2.0-flash-exp:free", "openrouter/free"]
    
    for model_id in models_to_try:
        try:
            return client.chat.completions.create(
                model=model_id,
                messages=[{"role": "user", "content": prompt}]
            )
        except openai.NotFoundError:
            continue # Try the next model in the list
    
    return "All free endpoints are currently unavailable."

response = get_ai_response("Testing API key for gemini-2.0-flash-exp:free model. Does this AI model with API key works?")
print(response.choices[0].message.content)
