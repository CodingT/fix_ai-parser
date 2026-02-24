import os
from unittest import mock
from app.ai.ai_client import get_ai_provider, get_provider_info
from app.ai.providers.openai_provider import OpenAICompatProvider
from app.ai.providers.anthropic_provider import AnthropicProvider

@mock.patch.dict(os.environ, {"AI_PROVIDER": "deepseek", "AI_API_KEY": "sk-123", "AI_MODEL": "deepseek-chat"})
def test_deepseek_factory():
    provider = get_ai_provider()
    assert isinstance(provider, OpenAICompatProvider)
    assert provider.model == "deepseek-chat"
    # Testing that it injected the base_url
    assert provider.client.base_url == "https://api.deepseek.com/v1/"

@mock.patch.dict(os.environ, {"AI_PROVIDER": "anthropic", "AI_API_KEY": "sk-ant", "AI_MODEL": "claude-3-5"})
def test_anthropic_factory():
    provider = get_ai_provider()
    assert isinstance(provider, AnthropicProvider)
    assert provider.model == "claude-3-5"

@mock.patch.dict(os.environ, {"AI_PROVIDER": "ollama", "AI_API_KEY": ""})
def test_ollama_factory_no_key_required():
    provider = get_ai_provider()
    assert isinstance(provider, OpenAICompatProvider)
    assert provider.client.base_url == "http://localhost:11434/v1/"
    
    info = get_provider_info()
    assert info["provider"] == "ollama"
    assert info["configured"] == True # Ollama requires no key to be valid

@mock.patch.dict(os.environ, {"AI_PROVIDER": "openai", "AI_API_KEY": ""})
def test_openai_factory_unconfigured():
    info = get_provider_info()
    assert info["provider"] == "openai"
    assert info["configured"] == False # OpenAI without a key is unconfigured
