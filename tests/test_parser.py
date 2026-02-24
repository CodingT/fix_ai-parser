import pytest
from app.parser.fix_parser import detect_delimiter, split_messages, parse_message, enrich_fields, parse_text

def test_detect_delimiter():
    assert detect_delimiter("8=FIX.4.2|9=50|35=D|") == "|"
    assert detect_delimiter("8=FIX.4.2\x019=50\x0135=D\x01") == "\x01"
    assert detect_delimiter("8=FIX.4.2^A9=50^A35=D^A") == "^A"
    assert detect_delimiter("8=FIX.4.2;9=50;35=D;") == ";"
    # Fallback to SOH if empty or unknown
    assert detect_delimiter("") == "|"

def test_split_messages():
    multi_msg = "8=FIX.4.2|9=5|35=D|8=FIX.4.2|9=6|35=8|"
    msgs = split_messages(multi_msg)
    assert len(msgs) == 2
    assert "35=D" in msgs[0]
    assert "35=8" in msgs[1]

def test_parse_message():
    raw_msg = "8=FIX.4.2|9=10|35=D|11=ORDER1|"
    fields = parse_message(raw_msg, "|")
    assert fields == [(8, "FIX.4.2"), (9, "10"), (35, "D"), (11, "ORDER1")]

def test_enrich_fields():
    fields = [(8, "FIX.4.2"), (35, "D"), (49, "SenderA"), (56, "TargetB")]
    parsed_msg = enrich_fields(fields, 1)
    
    assert parsed_msg.message_index == 1
    assert parsed_msg.fix_version == "FIX.4.2"
    assert parsed_msg.msg_type == "D"
    assert parsed_msg.msg_type_description == "New Order - Single"
    assert parsed_msg.sender == "SenderA"
    assert parsed_msg.target == "TargetB"
    
    # Check fields
    assert parsed_msg.fields[1].tag == 35
    assert parsed_msg.fields[1].tag_description == "MsgType"
    assert parsed_msg.fields[1].value == "D"
    assert parsed_msg.fields[1].value_description == "New Order - Single"

def test_parse_text_full():
    text = "8=FIX.4.2|9=50|35=D|49=SND|56=TGT|11=ORD1|"
    result = parse_text(text)
    
    assert result.message_count == 1
    assert result.messages[0].sender == "SND"
    assert result.messages[0].client_order_id == "ORD1"

def test_malformed_message():
    text = "8=FIX.4.2|9=NOTINT|35|11=ORD1|MALFORMED|="
    fields = parse_message(text, "|")
    # tag 35 is missing '=', 'MALFORMED' missing '=', '=' is just equal sign -> handled gracefully?
    # Actually we skip invalid portions. 
    # 8=FIX.4.2 -> (8, FIX.4.2)
    # 9=NOTINT -> (9, NOTINT) - value parsed as string always
    # 11=ORD1 -> (11, ORD1)
    # Let's verify what happens:
    assert (8, "FIX.4.2") in fields
    assert (9, "NOTINT") in fields
    assert (11, "ORD1") in fields
    assert len(fields) == 3
