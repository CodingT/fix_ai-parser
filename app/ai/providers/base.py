from abc import ABC, abstractmethod
from typing import AsyncGenerator

class AIProvider(ABC):
    @abstractmethod
    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        """
        Sends a batch chat completion request and returns the full response string.
        """
        pass

    @abstractmethod
    async def stream(self, system_prompt: str, user_prompt: str) -> AsyncGenerator[str, None]:
        """
        Sends a streaming chat completion request and yields token chunks.
        """
        pass
