from typing import List, Optional
from app.models.schemas import ParsedMessage, Anomaly

def build_system_prompt() -> str:
    return (
        "You are a senior FIX protocol engineer and trading systems expert. "
        "Your job is to analyze FIX (Financial Information Exchange) message logs, identify issues, "
        "and explain them clearly. "
        "Respond in plain English using concise bullet points for any issues detected. "
        "Do not output markdown code blocks formatting the entire response, just use markdown styling (bolding, lists) "
        "where appropriate. "
        "Focus on actionable insights and business-level explanations. "
    )

def _format_message(msg: ParsedMessage) -> str:
    """
    Converts a ParsedMessage into a compact, token-efficient single-line string.
    Example: [1] D  | 10:15:30 | CLIENT1→BROKER | New Order Single | ClOrdID=ORD-1 | Buy 100 AAPL Limit 175.50
    """
    parts = []
    
    # [Index] MsgType | Time | Sender->Target | Description
    msg_type = msg.msg_type or "?"
    time = msg.timestamp or "NoTime"
    sender = msg.sender or "?"
    target = msg.target or "?"
    msg_desc = msg.msg_type_description or "Unknown Message"
    
    route = f"{sender}→{target}"
    parts.append(f"[{msg.message_index}] {msg_type} | {time} | {route} | {msg_desc}")
    
    # Add ClOrdID if present
    if msg.client_order_id:
        parts.append(f"ClOrdID={msg.client_order_id}")
        
    # Extract some key summary fields to make the prompt rich
    # To keep it generic but helpful, we can look for specific important tags
    # like Side(54), OrdType(40), Symbol(55), Price(44), OrderQty(38), 
    # ExecType(150), OrdStatus(39), Text(58)
    
    summary_parts = []
    
    def get_val_desc(tag: int) -> Optional[str]:
        for f in msg.fields:
            if f.tag == tag:
                if f.value_description:
                    return f.value_description
                return f.value
        return None

    def get_val(tag: int) -> Optional[str]:
        for f in msg.fields:
            if f.tag == tag:
                return f.value
        return None

    # Try building a summary for New Orders (35=D) or Executions (35=8)
    if msg.msg_type == "D":
        side = get_val_desc(54) or ""
        qty = get_val(38) or ""
        sym = get_val(55) or ""
        o_type = get_val_desc(40) or ""
        px = get_val(44)
        
        summary = f"{side} {qty} {sym} {o_type}"
        if px:
            summary += f" @ {px}"
        summary_parts.append(summary.strip())
        
    elif msg.msg_type == "8":
        status = get_val_desc(39)
        if status:
            summary_parts.append(f"OrdStatus={status}")
        last_px = get_val(31)
        last_qty = get_val(32)
        if last_px and last_qty:
            summary_parts.append(f"LastPx={last_px} LastQty={last_qty}")

    elif msg.msg_type in ("3", "9"): # Reject, Order Cancel Reject
        reason = get_val(58) or get_val(102)
        if reason:
            summary_parts.append(f"Reason=\"{reason}\"")
            
    if summary_parts:
        parts.append(" | ".join(summary_parts))
        
    return " | ".join(parts)


def build_user_prompt(messages: List[ParsedMessage], anomalies: List[Anomaly], analysis_type: str) -> str:
    # 1. Truncate if too long (max 200 messages) to save tokens
    max_messages = 200
    truncated = False
    if len(messages) > max_messages:
        messages = messages[:max_messages]
        truncated = True

    # 2. Format Messages
    # Identify the overall FIX version from the first message if available
    fix_version = messages[0].fix_version if messages and messages[0].fix_version else "Unknown FIX Version"
    session_count = len(messages)
    
    prompt_lines = [
        f"Session ({session_count} messages, {fix_version}):",
    ]
    
    for msg in messages:
        prompt_lines.append(_format_message(msg))
        
    if truncated:
        prompt_lines.append(f"\n... [Note: Output truncated to {max_messages} messages to conserve context window] ...")

    # 3. Format Pre-detected Anomalies
    if anomalies:
        prompt_lines.append("\nPre-detected anomalies:")
        for anomaly in anomalies:
            severity = "🔴 ERROR" if anomaly.severity == "error" else ("🟡 WARNING" if anomaly.severity == "warning" else "🔵 INFO")
            prompt_lines.append(f"- {severity} (Msg {anomaly.message_index}): {anomaly.description}")

    # 4. Add Analysis Instructions
    prompt_lines.append("\nUser request:")
    
    if analysis_type == "session_summary":
        prompt_lines.append("Give a plain-English summary of this FIX session.")
    elif analysis_type == "anomaly_scan":
        prompt_lines.append("Identify and explain all issues in this session, and suggest fixes.")
    elif analysis_type == "reject_explainer":
        prompt_lines.append("Analyze any rejected messages. Explain why they were rejected and how the sender can resolve them.")
    elif analysis_type == "lifecycle_trace":
        prompt_lines.append("Trace the full lifecycle of each order by ClOrdID, summarizing the outcome of each.")
    else:
        prompt_lines.append("Analyze this session and report your findings.")

    return "\n".join(prompt_lines)
