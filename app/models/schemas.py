from pydantic import BaseModel
from typing import List, Optional

class ParseRequest(BaseModel):
    raw_text: str
    delimiter: Optional[str] = None

class ParsedField(BaseModel):
    tag: int
    tag_description: Optional[str] = None
    value: str
    value_description: Optional[str] = None

class ParsedMessage(BaseModel):
    message_index: int
    fix_version: Optional[str] = None
    msg_type: Optional[str] = None
    msg_type_description: Optional[str] = None
    sender: Optional[str] = None
    target: Optional[str] = None
    timestamp: Optional[str] = None
    client_order_id: Optional[str] = None
    fields: List[ParsedField]

class ParseResult(BaseModel):
    message_count: int
    messages: List[ParsedMessage]

class Anomaly(BaseModel):
    type: str           # e.g. "order_rejected", "sequence_gap"
    message_index: int  # which message triggered it
    description: str    # human-readable explanation
    severity: str       # "error" | "warning" | "info"

class AnalyzeRequest(BaseModel):
    messages: List[ParsedMessage]
    analysis_type: str  # session_summary, anomaly_scan, reject_explainer, lifecycle_trace

class LifecycleGroup(BaseModel):
    clordid: str
    events: List[int] # List of message indexes participating in this lifecycle

class AnalysisResult(BaseModel):
    summary: str
    anomalies: List[Anomaly]
    lifecycle: List[LifecycleGroup]
    provider: str
    model: str