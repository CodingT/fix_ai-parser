import openai
from typing import AsyncGenerator
from app.ai.providers.base import AIProvider

class OpenAICompatProvider(AIProvider):
    def __init__(self, api_key: str, base_url: str | None, model: str, max_tokens: int):
        # We pass base_url explicitly. If it's empty, OpenAI SDK uses default.
        self.client = openai.AsyncOpenAI(
            api_key=api_key or "dummy_key_for_local_models", 
            base_url=base_url if base_url else None,
            default_headers={
                "HTTP-Referer": "https://github.com/fix-parser",
                "X-Title": "FIX Parser"
            }
        )
        self.model = model
        self.max_tokens = max_tokens

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=self.max_tokens
            )
            return response.choices[0].message.content or ""
        except openai.AuthenticationError:
            return "Error: Invalid API Key provided for this AI Provider."
        except openai.RateLimitError:
            return "Error: API Rate limit exceeded. Please try again later."
        except openai.APIConnectionError:
            return "Error: Could not connect to the AI Provider API."
        except Exception as e:
            return f"Error from AI Provider: {str(e)}"

    async def stream(self, system_prompt: str, user_prompt: str) -> AsyncGenerator[str, None]:
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=self.max_tokens,
                stream=True
            )
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except openai.AuthenticationError:
            yield "Error: Invalid API Key provided for this AI Provider."
        except openai.RateLimitError:
            yield "Error: API Rate limit exceeded. Please try again later."
        except openai.APIConnectionError:
            yield "Error: Could not connect to the AI Provider API."
        except Exception as e:
            yield f"Error from AI Provider: {str(e)}"
