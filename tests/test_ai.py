import pytest
from app.models.schemas import ParsedMessage, ParsedField
from app.ai.anomaly_detector import detect_anomalies

def test_sequence_gap():
    msgs = [
        ParsedMessage(message_index=1, fields=[ParsedField(tag=34, value="1")]),
        ParsedMessage(message_index=2, fields=[ParsedField(tag=34, value="3")]),
    ]
    anomalies = detect_anomalies(msgs)
    assert len(anomalies) == 1
    assert anomalies[0].type == "sequence_gap"
    assert anomalies[0].message_index == 2

def test_rejected_order():
    msgs = [
        ParsedMessage(message_index=1, msg_type="D", client_order_id="ORD1", fields=[ParsedField(tag=35, value="D"), ParsedField(tag=55, value="AAPL")]),
        ParsedMessage(message_index=2, msg_type="3", client_order_id="ORD1", fields=[ParsedField(tag=35, value="3"), ParsedField(tag=58, value="Invalid Symbol")]),
    ]
    anomalies = detect_anomalies(msgs)
    assert len(anomalies) == 2  # unfilled_order (D has no ExecReport) + rejected_order
    assert any(a.type == "order_rejected" for a in anomalies)

def test_unexpected_logout():
    msgs = [
        ParsedMessage(message_index=1, msg_type="5", fields=[])
    ]
    anomalies = detect_anomalies(msgs)
    assert len(anomalies) == 1
    assert anomalies[0].type == "unexpected_logout"

def test_duplicate_clordid():
    msgs = [
        ParsedMessage(message_index=1, msg_type="D", client_order_id="ORD1", fields=[ParsedField(tag=55, value="AAPL")]),
        ParsedMessage(message_index=2, msg_type="D", client_order_id="ORD1", fields=[ParsedField(tag=55, value="GOOG")]),
    ]
    anomalies = detect_anomalies(msgs)
    assert any(a.type == "duplicate_clordid" for a in anomalies)

def test_missing_required_tag():
    msgs = [
        ParsedMessage(message_index=1, msg_type="D", fields=[]) # Missing Tag 55
    ]
    anomalies = detect_anomalies(msgs)
    assert any(a.type == "missing_required_tag" for a in anomalies)

def test_unfilled_order():
    msgs = [
        ParsedMessage(message_index=1, msg_type="D", client_order_id="ORD1", fields=[ParsedField(tag=55, value="AAPL")]),
    ]
    anomalies = detect_anomalies(msgs)
    assert len(anomalies) == 1
    assert anomalies[0].type == "unfilled_order"

def test_order_cancel_reject():
    msgs = [
        ParsedMessage(message_index=1, msg_type="9", fields=[ParsedField(tag=58, value="Too Late to Cancel")]),
    ]
    anomalies = detect_anomalies(msgs)
    assert len(anomalies) == 1
    assert anomalies[0].type == "order_cancel_reject"
