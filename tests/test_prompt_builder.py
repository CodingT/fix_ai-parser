from app.models.schemas import ParsedMessage, ParsedField, Anomaly
from app.ai.prompt_builder import build_user_prompt, build_system_prompt

def test_build_system_prompt():
    sys_prompt = build_system_prompt()
    assert "senior FIX protocol engineer" in sys_prompt

def test_build_user_prompt():
    msgs = [
        ParsedMessage(
            message_index=1,
            msg_type="D",
            msg_type_description="New Order Single",
            sender="CLIENT1",
            target="BROKER",
            timestamp="10:15:30",
            client_order_id="ORD-1",
            fields=[
                ParsedField(tag=54, value="1", value_description="Buy"),
                ParsedField(tag=38, value="100"),
                ParsedField(tag=55, value="AAPL"),
                ParsedField(tag=40, value="2", value_description="Limit"),
                ParsedField(tag=44, value="175.50")
            ]
        )
    ]
    
    anomalies = [
        Anomaly(type="test_issue", message_index=1, description="Something is wrong", severity="error")
    ]
    
    prompt = build_user_prompt(msgs, anomalies, "session_summary")
    
    assert "[1] D | 10:15:30 | CLIENT1→BROKER | New Order Single | ClOrdID=ORD-1 | Buy 100 AAPL Limit @ 175.50" in prompt
    assert "🔴 ERROR (Msg 1): Something is wrong" in prompt
    assert "Give a plain-English summary" in prompt
    
def test_prompt_truncation():
    msgs = []
    for i in range(250):
        msgs.append(
            ParsedMessage(message_index=i+1, msg_type="0", msg_type_description="Heartbeat", fields=[])
        )
        
    prompt = build_user_prompt(msgs, [], "session_summary")
    assert "Output truncated to 200 messages" in prompt
    assert "[200]" in prompt
    assert "[201]" not in prompt
