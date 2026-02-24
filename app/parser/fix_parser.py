import re
from typing import List, Optional, Tuple, Dict, Any
from app.models.schemas import ParsedField, ParsedMessage, ParseResult
from app.parser.fix_dictionary import fix_dict

def detect_delimiter(text: str) -> str:
    """Auto-detect the delimiter used in the raw text."""
    if not text:
        return "|"
        
    sample = text[:200]
    
    # Common delimiters in order of likelihood/precedence
    delimiters = ["\x01", "|", "^A", ";", "\t"]
    
    # We look for something like '8=FIX.' followed by a delimiter, or '9='
    for d in delimiters:
        if d in sample and ("8=" in sample or "9=" in sample or "35=" in sample):
            # Verify if this delimiter is actually separating tags
            # A valid delimiter should appear between 'tag=value' pairs
            parts = sample.split(d)
            if len(parts) > 1 and "=" in parts[0] and (len(parts[1]) == 0 or "=" in parts[1]):
                return d
                
    # If no obvious delimiter found, default to SOH
    return "\x01"

def split_messages(text: str) -> List[str]:
    """Split multi-message input into individual messages."""
    if not text:
        return []
        
    # Find all occurrences of '8=FIX.' which start a new message
    # We'll use a regex to find the starting points
    starts = [m.start() for m in re.finditer(r'8=FIX\.\d\.\d', text)]
    if not starts:
        # Check if there's '8=FIXT'
        starts = [m.start() for m in re.finditer(r'8=FIXT\.\d\.\d', text)]
        
    if not starts:
        # no standard FIX header found, try to return as a single message if it has fields
        if "=" in text:
            return [text.strip()]
        return []

    messages = []
    for i in range(len(starts)):
        start_idx = starts[i]
        end_idx = starts[i+1] if i + 1 < len(starts) else len(text)
        msg = text[start_idx:end_idx].strip()
        if msg:
            messages.append(msg)
            
    return messages

def parse_message(msg_string: str, delimiter: str) -> List[Tuple[int, str]]:
    """Parse a single FIX message into a list of (tag, value) tuples."""
    if not msg_string:
        return []
        
    # We might have trailing or leading garbage.
    # The split will produce some empty segments or newline segments which we will ignore.
    parts = msg_string.split(delimiter)
    
    fields = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
            
        if "=" in part:
            # We split on first '=' only
            try:
                tag_str, value = part.split("=", 1)
                tag = int(tag_str.strip())
                fields.append((tag, value.strip()))
            except ValueError:
                # Malformed tag (not an int or missing value)
                continue
                
    return fields

def enrich_fields(fields: List[Tuple[int, str]], message_index: int) -> ParsedMessage:
    """Enrich fields with tag descriptions and value descriptions."""
    parsed_fields = []
    
    fix_version = None
    msg_type = None
    msg_type_desc = None
    sender = None
    target = None
    timestamp = None
    client_order_id = None
    
    # First pass: find FIX version (Tag 8) so we use the correct dictionary
    for tag, value in fields:
        if tag == 8:
            fix_version = value
            break
            
    # If no version tag, fallback to FIX.4.2
    if not fix_version:
        fix_version = "FIX.4.2"
        
    # Second pass: enrich all fields
    for tag, value in fields:
        tag_desc = fix_dict.get_tag_name(fix_version, str(tag))
        val_desc = fix_dict.get_value_description(fix_version, str(tag), value)
        
        parsed_fields.append(ParsedField(
            tag=tag,
            tag_description=tag_desc,
            value=value,
            value_description=val_desc
        ))
        
        # Extract summary info
        if tag == 35:
            msg_type = value
            msg_type_desc = val_desc
        elif tag == 49:
            sender = value
        elif tag == 56:
            target = value
        elif tag == 52:
            timestamp = value
        elif tag == 11:
            client_order_id = value
            
    return ParsedMessage(
        message_index=message_index,
        fix_version=fix_version,
        msg_type=msg_type,
        msg_type_description=msg_type_desc,
        sender=sender,
        target=target,
        timestamp=timestamp,
        client_order_id=client_order_id,
        fields=parsed_fields
    )

def parse_text(text: str, current_delimiter: Optional[str] = None) -> ParseResult:
    """Main entrypoint to parse an entire text block."""
    if not text or not text.strip():
        return ParseResult(message_count=0, messages=[])
        
    delimiter = current_delimiter or detect_delimiter(text)
    
    raw_messages = split_messages(text)
    parsed_messages = []
    
    for i, raw_msg in enumerate(raw_messages):
        fields = parse_message(raw_msg, delimiter)
        if fields:
            enriched = enrich_fields(fields, i + 1)
            parsed_messages.append(enriched)
            
    return ParseResult(
        message_count=len(parsed_messages),
        messages=parsed_messages
    )