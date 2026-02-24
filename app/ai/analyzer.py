import json
from typing import AsyncGenerator
from app.models.schemas import ParsedMessage, AnalysisResult, LifecycleGroup
from app.ai.anomaly_detector import detect_anomalies
from app.ai.prompt_builder import build_system_prompt, build_user_prompt
from app.ai.ai_client import get_ai_provider, get_provider_info

def _extract_lifecycle(messages: list[ParsedMessage]) -> list[LifecycleGroup]:
    cycles = {}
    for msg in messages:
        clordid = msg.client_order_id
        if not clordid:
            # Check Tag 11 manually if not populated directly
            for f in msg.fields:
                if f.tag == 11:
                    clordid = f.value
                    break
        
        if clordid:
            if clordid not in cycles:
                cycles[clordid] = []
            cycles[clordid].append(msg.message_index)
            
    return [LifecycleGroup(clordid=k, events=v) for k, v in cycles.items()]

async def analyze(messages: list[ParsedMessage], analysis_type: str) -> AnalysisResult:
    """
    Orchestrates the single-shot batch AI analysis process.
    """
    anomalies = detect_anomalies(messages)
    lifecycle = _extract_lifecycle(messages)
    
    # Format prompts
    system_prompt = build_system_prompt()
    user_prompt = build_user_prompt(messages, anomalies, analysis_type)
    
    # Call the multi-provider abstraction
    provider = get_ai_provider()
    summary = await provider.complete(system_prompt, user_prompt)
    
    # Provide UI context
    info = get_provider_info()
    
    return AnalysisResult(
        summary=summary,
        anomalies=anomalies,
        lifecycle=lifecycle,
        provider=info["provider"],
        model=info["model"]
    )

async def analyze_stream(messages: list[ParsedMessage], analysis_type: str) -> AsyncGenerator[str, None]:
    """
    Orchestrates the streaming AI analysis process via Server Sent Events (SSE).
    """
    anomalies = detect_anomalies(messages)
    lifecycle = _extract_lifecycle(messages)
    
    # We yield the deterministically resolved anomalies and lifecycle data first
    # So the UI can render the widgets instantly without waiting for the LLM
    
    info = get_provider_info()
    initial_metadata = {
        "anomalies": [a.model_dump() for a in anomalies],
        "lifecycle": [l.model_dump() for l in lifecycle],
        "provider": info["provider"],
        "model": info["model"]
    }
    
    # Pre-pend a special token block dictating structured data 
    # to the frontend SSE listener
    yield f"[METADATA]{json.dumps(initial_metadata)}\n\n"
    
    # Now pipe the heavy LLM response through as streaming tokens
    system_prompt = build_system_prompt()
    user_prompt = build_user_prompt(messages, anomalies, analysis_type)
    provider = get_ai_provider()
    
    async for token in provider.stream(system_prompt, user_prompt):
        yield token
