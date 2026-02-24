import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
from app.models.schemas import ParsedMessage, ParsedField
from app.main import app

client = TestClient(app)

def test_get_config():
    with patch("app.ai.ai_client.os.getenv") as mock_env:
        def side_effect(key, default=None):
            env_vars = {
                "AI_PROVIDER": "deepseek",
                "AI_API_KEY": "sk-test",
                "AI_MODEL": "deepseek-chat"
            }
            return env_vars.get(key, default)
        mock_env.side_effect = side_effect
        
        response = client.get("/api/config")
        assert response.status_code == 200
        data = response.json()
        assert data["provider"] == "deepseek"
        assert data["configured"] == True

@patch("app.ai.analyzer.get_ai_provider")
def test_analyze_messages_endpoint(mock_get_provider):
    # Mock provider
    mock_provider = AsyncMock()
    mock_provider.complete.return_value = "AI summary response"
    mock_get_provider.return_value = mock_provider
    
    payload = {
        "messages": [
            {
                "message_index": 1,
                "msg_type": "D",
                "client_order_id": "ORD1",
                "fields": [{"tag": 35, "value": "D"}]
            }
        ],
        "analysis_type": "session_summary"
    }
    
    response = client.post("/api/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["summary"] == "AI summary response"
    assert "provider" in data
    assert "model" in data

@patch("app.ai.analyzer.get_ai_provider")
def test_analyze_stream_endpoint(mock_get_provider):
    # Mock setup
    mock_provider = MagicMock()
    
    async def mock_stream(*args, **kwargs):
        yield "Token1 "
        yield "Token2"
        
    mock_provider.stream.side_effect = mock_stream
    mock_get_provider.return_value = mock_provider
    
    payload = {
        "messages": [
            {
                "message_index": 1,
                "msg_type": "D",
                "client_order_id": "ORD1",
                "fields": [{"tag": 35, "value": "D"}]
            }
        ],
        "analysis_type": "session_summary"
    }
    
    # TestClient will collect all chunks for us
    response = client.post("/api/analyze/stream", json=payload)
    assert response.status_code == 200
    
    # The response should contain the metadata block followed by tokens
    # Note: evaluate how the generator yields. 
    # analyze_stream yields:
    # 1. [METADATA]{...}\n\n
    # 2. Token1
    # 3. Token2
    
    assert "[METADATA]" in response.text
    assert "Token1 " in response.text
    assert "Token2" in response.text
