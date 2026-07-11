from typing import Dict, Any

# In-memory storage for the active session's normalized data
# Structure:
# {
#     "net_worth": Dict,
#     "transactions": List,
#     "mutual_funds": List,
#     "stocks": List,
#     "loans": List,
#     "credit_cards": List,
#     "extra_payment": float
# }
ACTIVE_SESSION: Dict[str, Any] = {}

def set_active_session(data: Dict[str, Any]):
    global ACTIVE_SESSION
    ACTIVE_SESSION.clear()
    ACTIVE_SESSION.update(data)

def get_active_session() -> Dict[str, Any]:
    return ACTIVE_SESSION

def is_session_active() -> bool:
    return len(ACTIVE_SESSION) > 0
