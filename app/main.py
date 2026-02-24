from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, StreamingResponse
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file (Absolute Path)
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_path = os.path.join(base_dir, ".env")
load_dotenv(dotenv_path=env_path, override=True)

from app.models.schemas import ParseRequest, ParseResult, AnalyzeRequest, AnalysisResult
from app.parser.fix_parser import parse_text
from app.ai.analyzer import analyze, analyze_stream
from app.ai.ai_client import get_provider_info

app = FastAPI(title="FIX Parser")

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_index():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            content = f.read()
            if content.strip():
                return content
    return "<h1>FIX Parser</h1><p>Frontend is not built yet.</p>"

@app.post("/api/parse", response_model=ParseResult)
async def parse_raw_text(request: ParseRequest):
    if not request.raw_text.strip():
        raise HTTPException(status_code=400, detail="Empty input provided")
        
    try:
        result = parse_text(request.raw_text, request.delimiter)
        if result.message_count == 0:
            raise HTTPException(status_code=400, detail="No valid FIX messages found in the input")
        return result
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Parsing error: {str(e)}")

@app.post("/api/parse-file", response_model=ParseResult)
async def parse_file(file: UploadFile = File(...), delimiter: Optional[str] = Form(None)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
        
    try:
        # Read file contents (limit to 10MB)
        contents = await file.read()
        if len(contents) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="File too large. Maximum size is 10MB.")
            
        try:
            text = contents.decode("utf-8")
        except UnicodeDecodeError:
            try:
                # Try latin-1 if utf-8 fails
                text = contents.decode("latin-1")
            except Exception:
                raise HTTPException(status_code=400, detail="File encoding not supported. Must be text.")
                
        if not text.strip():
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
            
        result = parse_text(text, delimiter)
        if result.message_count == 0:
            raise HTTPException(status_code=400, detail="No valid FIX messages found in the file")
            
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")

@app.post("/api/analyze", response_model=AnalysisResult)
async def analyze_messages_endpoint(request: AnalyzeRequest):
    try:
        return await analyze(request.messages, request.analysis_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")

@app.post("/api/analyze/stream")
async def analyze_stream_endpoint(request: AnalyzeRequest):
    try:
        return StreamingResponse(
            analyze_stream(request.messages, request.analysis_type),
            media_type="text/event-stream"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Streaming error: {str(e)}")

@app.get("/api/config")
async def get_config():
    return get_provider_info()
