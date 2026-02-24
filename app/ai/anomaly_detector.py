from typing import List, Dict, Set
from app.models.schemas import ParsedMessage, Anomaly

def detect_anomalies(messages: List[ParsedMessage]) -> List[Anomaly]:
    anomalies: List[Anomaly] = []
    
    expected_seq_num = None
    has_logon = False
    
    # State tracking
    new_orders: Dict[str, ParsedMessage] = {}  # clordid -> message
    exec_reports: Set[str] = set() # clordids with execution reports
    
    for i, msg in enumerate(messages):
        # Helper to get a specific tag value
        def get_tag_value(tag_num: int) -> str | None:
            for field in msg.fields:
                if field.tag == tag_num:
                    return field.value
            return None

        # 1. Sequence Gap Check
        seq_num_str = get_tag_value(34)
        if seq_num_str and seq_num_str.isdigit():
            seq_num = int(seq_num_str)
            if expected_seq_num is not None and seq_num != expected_seq_num:
                anomalies.append(Anomaly(
                    type="sequence_gap",
                    message_index=i + 1,
                    description=f"Sequence gap detected: Expected {expected_seq_num} but got {seq_num}",
                    severity="warning"
                ))
            expected_seq_num = seq_num + 1

        # 2. Unexpected Logout (35=5 without 35=A)
        if msg.msg_type == "A":
            has_logon = True
        elif msg.msg_type == "5":
            if not has_logon:
                anomalies.append(Anomaly(
                    type="unexpected_logout",
                    message_index=i + 1,
                    description="Logout (MsgType=5) received without a preceding Logon (MsgType=A).",
                    severity="error"
                ))

        # 3. Rejected Order (MsgType=3 or OrdStatus=8)
        ord_status = get_tag_value(39) # Tag 39 is OrdStatus
        if msg.msg_type == "3" or ord_status == "8":
            reason = get_tag_value(58) or "No reason provided (Tag 58 missing)."
            anomalies.append(Anomaly(
                type="order_rejected",
                message_index=i + 1,
                description=f"Order rejected. Reason: {reason}",
                severity="error"
            ))

        # Track orders for ClOrdID duplicates and Unfilled Order checks
        clordid = msg.client_order_id or get_tag_value(11)

        # 4 & 5. New Order Single Specific Checks (MsgType=D)
        if msg.msg_type == "D":
            # Duplicate ClOrdID check
            if clordid:
                if clordid in new_orders:
                    anomalies.append(Anomaly(
                        type="duplicate_clordid",
                        message_index=i + 1,
                        description=f"Duplicate ClOrdID '{clordid}' detected on multiple New Orders.",
                        severity="error"
                    ))
                else:
                    new_orders[clordid] = msg
            
            # Missing Required Tag (Example: 35=D without 55 Symbol)
            if get_tag_value(55) is None:
                anomalies.append(Anomaly(
                    type="missing_required_tag",
                    message_index=i + 1,
                    description="New Order Single (MsgType=D) is missing required Symbol (Tag 55).",
                    severity="error"
                ))

        # Track Execution Reports
        if msg.msg_type == "8" and clordid:
            exec_reports.add(clordid)

        # 6. Order Cancel Reject (MsgType=9)
        if msg.msg_type == "9":
            reason = get_tag_value(58) or get_tag_value(102) or "Unknown reason"
            anomalies.append(Anomaly(
                type="order_cancel_reject",
                message_index=i + 1,
                description=f"Order Cancel Reject received. Reason: {reason}",
                severity="warning"
            ))

    # 7. Unfilled Order
    for clordid, msg in new_orders.items():
        if clordid not in exec_reports:
            anomalies.append(Anomaly(
                type="unfilled_order",
                message_index=msg.message_index, # Assuming 1-indexed here, fallback might be needed
                description=f"New Order Single for ClOrdID '{clordid}' has no matching Execution Report.",
                severity="warning"
            ))

    return anomalies
