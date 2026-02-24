import os
from typing import Dict, Any
from app.ai.providers.base import AIProvider
from app.ai.providers.openai_provider import OpenAICompatProvider
from app.ai.providers.anthropic_provider import AnthropicProvider
from dotenv import load_dotenv

def _reload_env():
    """Ensures .env is re-read so changes are picked up without a server restart."""
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    env_path = os.path.join(base_dir, ".env")
    load_dotenv(dotenv_path=env_path, override=True)

def get_ai_provider() -> AIProvider:
    """Raises ValueError if the provider is not recognized or completely misconfigured."""
    _reload_env()
    provider_name = os.getenv("AI_PROVIDER", "openai").lower()
    api_key = os.getenv("AI_API_KEY", "")
    
    # We fallback to sensible model defaults if omitted
    default_models = {
        "openai": "gpt-4o",
        "deepseek": "deepseek-chat",
        "grok": "grok-2-latest",
        "gemini": "gemini-2.0-flash",
        "anthropic": "claude-3-5-sonnet-20241022",
        "ollama": "llama3.2"
    }
    
    model = os.getenv("AI_MODEL", default_models.get(provider_name, "gpt-4o"))
    
    try:
        max_tokens = int(os.getenv("AI_MAX_TOKENS", "1500"))
    except ValueError:
        max_tokens = 1500

    if provider_name == "anthropic":
        return AnthropicProvider(api_key=api_key, model=model, max_tokens=max_tokens)
    else:
        # All other supported providers use the OpenAI Compatibility layer
        base_urls = {
            "openai": None, # OpenAI SDK handles default internally
            "deepseek": "https://api.deepseek.com/v1",
            "grok": "https://api.x.ai/v1",
            "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
            "ollama": "http://localhost:11434/v1"
        }
        
        # User defined override takes precedence
        env_base_url = os.getenv("AI_BASE_URL", "").strip()
        final_base_url = env_base_url if env_base_url else base_urls.get(provider_name, None)
        
        return OpenAICompatProvider(
            api_key=api_key, 
            base_url=final_base_url, 
            model=model, 
            max_tokens=max_tokens
        )

def get_provider_info() -> Dict[str, Any]:
    """ Returns the current provider configuration for the frontend to display. """
    _reload_env()
    provider = os.getenv("AI_PROVIDER", "openai").lower()
    
    # Check if a key was provided (if needed) to indicate "configured" status
    needs_key = provider != "ollama"
    has_key = bool(os.getenv("AI_API_KEY", "").strip())
    
    is_configured = True
    if needs_key and not has_key:
        is_configured = False
        
    # Attempt to load the exact model name, otherwise fallback to defaults
    default_models = {
        "openai": "gpt-4o",
        "deepseek": "deepseek-chat",
        "grok": "grok-2-latest",
        "gemini": "gemini-2.0-flash",
        "anthropic": "claude-3-5-sonnet-20241022",
        "ollama": "llama3.2"
    }
    model = os.getenv("AI_MODEL", default_models.get(provider, "Unknown"))

    return {
        "provider": provider,
        "model": model,
        "configured": is_configured
    }
