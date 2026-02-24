import json
import os

def build_advanced_dictionary(version, raw_filepath, out_filepath):
    # Predefined enums and descriptions for common tags
    # These will override or enhance the raw definitions
    custom_fields = {
        "18": {"name": "ExecInst", "type": "MultipleValueString", 
               "values": {"1": "Not Held", "2": "Work", "3": "Go Along", "4": "Over the Day", "5": "Held", "6": "Participate Don't Initiate", "7": "Strict Scale", "8": "Try to Scale", "9": "Stay on Bid Side", "0": "Stay on Offer Side", "A": "No Cross", "B": "OK to Cross", "C": "Call First", "D": "Percent of Volume"}},
        "21": {"name": "HandlInst", "type": "char", 
               "values": {"1": "Automated execution order, private", "2": "Automated execution order, public", "3": "Manual order, best execution"}},
        "22": {"name": "SecurityIDSource", "type": "String", 
               "values": {"1": "CUSIP", "2": "SEDOL", "3": "QUIK", "4": "ISIN", "5": "RIC", "8": "Exchange Symbol"}},
        "35": {"name": "MsgType", "type": "String",
               "values": {
                   "0": "Heartbeat", "1": "Test Request", "2": "Resend Request", "3": "Reject",
                   "4": "Sequence Reset", "5": "Logout", "8": "Execution Report", "9": "Order Cancel Reject",
                   "A": "Logon", "B": "News", "C": "Email", "D": "New Order - Single", "E": "New Order - List",
                   "F": "Order Cancel Request", "G": "Order Cancel/Replace Request", "H": "Order Status Request",
                   "J": "Allocation Instruction", "K": "List Cancel Request", "V": "Market Data Request",
                   "W": "Market Data - Snapshot/Full Refresh", "X": "Market Data - Incremental Refresh",
                   "Y": "Market Data Request Reject", "j": "Business Message Reject"
               }},
        "39": {"name": "OrdStatus", "type": "char",
               "values": {"0": "New", "1": "Partially Filled", "2": "Filled", "3": "Done for Day", "4": "Canceled", "5": "Replaced", "6": "Pending Cancel", "7": "Stopped", "8": "Rejected", "9": "Suspended", "A": "Pending New", "B": "Calculated", "C": "Expired", "D": "Accepted for Bidding", "E": "Pending Replace"}},
        "40": {"name": "OrdType", "type": "char",
               "values": {"1": "Market", "2": "Limit", "3": "Stop", "4": "Stop Limit", "5": "Market On Close", "6": "With Or Without", "7": "Limit Or Better", "8": "Limit With Or Without", "9": "On Basis", "A": "On Close", "B": "Limit On Close", "C": "Forex Market", "D": "Previously Quoted", "E": "Previously Indicated", "F": "Forex Limit", "G": "Forex Swap", "H": "Forex Previously Quoted", "P": "Pegged"}},
        "43": {"name": "PossDupFlag", "type": "Boolean", "values": {"Y": "Yes", "N": "No"}},
        "54": {"name": "Side", "type": "char",
               "values": {"1": "Buy", "2": "Sell", "3": "Buy Minus", "4": "Sell Plus", "5": "Sell Short", "6": "Sell Short Exempt", "7": "Undisclosed", "8": "Cross", "9": "Cross Short", "A": "Cross Short Exempt", "B": "As Defined", "C": "Opposite"}},
        "59": {"name": "TimeInForce", "type": "char",
               "values": {"0": "Day", "1": "Good Till Cancel (GTC)", "2": "At the Opening (OPG)", "3": "Immediate Or Cancel (IOC)", "4": "Fill Or Kill (FOK)", "5": "Good Till Crossing (GTX)", "6": "Good Till Date (GTD)", "7": "At the Close"}},
        "97": {"name": "PossResend", "type": "Boolean", "values": {"Y": "Yes", "N": "No"}},
        "113": {"name": "ReportToExch", "type": "Boolean", "values": {"Y": "Yes", "N": "No"}},
        "141": {"name": "ResetSeqNumFlag", "type": "Boolean", "values": {"Y": "Yes", "N": "No"}},
        "150": {"name": "ExecType", "type": "char",
                "values": {"0": "New", "1": "Partial Fill", "2": "Fill", "3": "Done for Day", "4": "Canceled", "5": "Replaced", "6": "Pending Cancel", "7": "Stopped", "8": "Rejected", "9": "Suspended", "A": "Pending New", "B": "Calculated", "C": "Expired", "D": "Restated", "E": "Pending Replace", "F": "Trade", "G": "Trade Correct", "H": "Trade Cancel", "I": "Order Status"}},
        "263": {"name": "SubscriptionRequestType", "type": "char", "values": {"0": "Snapshot", "1": "Snapshot + Updates", "2": "Disable previous Snapshot"}},
        "269": {"name": "MDEntryType", "type": "char", "values": {"0": "Bid", "1": "Offer", "2": "Trade", "3": "Index Value", "4": "Opening Price", "5": "Closing Price", "6": "Settlement Price", "7": "Trading Session High Price", "8": "Trading Session Low Price", "9": "Trading Session VWAP Price"}},
        "274": {"name": "TickDirection", "type": "char", "values": {"0": "Plus Tick", "1": "Zero-Plus Tick", "2": "Minus Tick", "3": "Zero-Minus Tick"}},
        "279": {"name": "MDUpdateAction", "type": "char", "values": {"0": "New", "1": "Change", "2": "Delete"}},
    }

    dictionary = {
        "version": version,
        "fields": {}
    }

    # Load raw spec if available
    try:
        with open(raw_filepath, 'r') as f:
            raw_data = json.load(f)
            for field in raw_data.get("Fields", []):
                tag = str(field.get("Tag"))
                dictionary["fields"][tag] = {
                    "name": field.get("Name"),
                    "type": field.get("Type")
                }
    except Exception as e:
        print(f"Warning: Could not process {raw_filepath}. Error: {e}")

    # Merge custom overrides (enums, values)
    for tag, custom_def in custom_fields.items():
        if tag not in dictionary["fields"]:
            dictionary["fields"][tag] = {}
        
        dictionary["fields"][tag].update(custom_def)

    # Save final dictionary
    with open(out_filepath, 'w') as f:
        json.dump(dictionary, f, indent=2)

if __name__ == '__main__':
    os.makedirs('data/fix_dictionaries', exist_ok=True)
    build_advanced_dictionary("FIX.4.2", "data/fix_dictionaries/raw_fix42.json", "data/fix_dictionaries/fix42.json")
    build_advanced_dictionary("FIX.4.4", "data/fix_dictionaries/raw_fix44.json", "data/fix_dictionaries/fix44.json")
    print("Combined dictionaries generated successfully.")
