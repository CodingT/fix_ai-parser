import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert "FIX Parser" in response.text

def test_parse_raw_text_success():
    payload = {
        "raw_text": "8=FIX.4.2|9=50|35=D|49=SND|56=TGT|11=ORD1|",
        "delimiter": "|"
    }
    response = client.post("/api/parse", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["message_count"] == 1
    assert data["messages"][0]["client_order_id"] == "ORD1"

def test_parse_raw_text_empty():
    payload = {
        "raw_text": "   "
    }
    response = client.post("/api/parse", json=payload)
    assert response.status_code == 400
    assert "Empty" in response.json()["detail"]

def test_parse_raw_text_no_valid_messages():
    payload = {
        "raw_text": "This is just random text with no FIX format whatsoever."
    }
    response = client.post("/api/parse", json=payload)
    assert response.status_code == 400
    assert "No valid FIX messages" in response.json()["detail"]

def test_parse_file_success(tmp_path):
    # Create a temporary FIX file
    d = tmp_path / "sub"
    d.mkdir()
    p = d / "test.log"
    p.write_text("8=FIX.4.2|9=50|35=D|49=SND|56=TGT|11=ORD1|")

    with open(p, "rb") as f:
        response = client.post(
            "/api/parse-file",
            files={"file": ("test.log", f, "text/plain")}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["message_count"] == 1
    assert data["messages"][0]["msg_type"] == "D"

def test_parse_file_empty(tmp_path):
    d = tmp_path / "sub"
    d.mkdir()
    p = d / "empty.log"
    p.write_text("   ")

    with open(p, "rb") as f:
        response = client.post(
            "/api/parse-file",
            files={"file": ("empty.log", f, "text/plain")}
        )
    
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()

def test_parse_file_large(tmp_path):
    d = tmp_path / "sub"
    d.mkdir()
    p = d / "large.log"
    # Create a file just over 10MB
    # Let's mock the size check by using client directly with raw bytes
    large_content = b"X" * (10 * 1024 * 1024 + 10)
    p.write_bytes(large_content)
    
    with open(p, "rb") as f:
        response = client.post(
            "/api/parse-file",
            files={"file": ("large.log", f, "text/plain")}
        )
        
    assert response.status_code == 413
    assert "too large" in response.json()["detail"].lower()
