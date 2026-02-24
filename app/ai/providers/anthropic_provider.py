import anthropic
from typing import AsyncGenerator
from app.ai.providers.base import AIProvider

class AnthropicProvider(AIProvider):
    def __init__(self, api_key: str, model: str, max_tokens: int):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            # Anthropic messages API returns a list of content blocks
            return "".join([block.text for block in response.content if hasattr(block, 'text')])
        except anthropic.AuthenticationError:
            return "Error: Invalid Anthropic API Key provided."
        except anthropic.RateLimitError:
            return "Error: Anthropic API Rate limit exceeded."
        except anthropic.APIConnectionError:
            return "Error: Could not connect to Anthropic API."
        except Exception as e:
            return f"Error from Anthropic: {str(e)}"

    async def stream(self, system_prompt: str, user_prompt: str) -> AsyncGenerator[str, None]:
        try:
            stream = await self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ],
                stream=True
            )
            async for event in stream:
                # We only want text delta events
                if event.type == "content_block_delta" and hasattr(event.delta, "text"):
                    yield event.delta.text
        except anthropic.AuthenticationError:
            yield "Error: Invalid Anthropic API Key provided."
        except anthropic.RateLimitError:
            yield "Error: Anthropic API Rate limit exceeded."
        except anthropic.APIConnectionError:
            yield "Error: Could not connect to Anthropic API."
        except Exception as e:
            yield f"Error from Anthropic: {str(e)}"
