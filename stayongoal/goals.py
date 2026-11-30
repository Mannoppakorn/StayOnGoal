"""Goal taxonomy shared by System 1, System 2, the simulator gold labels and the evaluator."""

# goal_id -> description shown to System 1 (choice criteria) and to the System 2 goal checker.
GOALS = {
    "order_status": "ถามสถานะ/รายละเอียดคำสั่งซื้อ (check order status or details)",
    "cancel_order": "ยกเลิกคำสั่งซื้อที่ยังไม่จัดส่ง (cancel an order)",
    "return_refund": "คืนสินค้าและขอเงินคืน (return an item for a refund)",
    "exchange_item": "เปลี่ยนสินค้า เช่น เปลี่ยนไซซ์/สี (exchange an item for another variant)",
    "change_address": "เปลี่ยนที่อยู่จัดส่ง (change the shipping address)",
    "change_flight": "เลื่อน/เปลี่ยนเที่ยวบิน (change a flight to another date or time)",
    "cancel_reservation": "ยกเลิกการจองเที่ยวบิน (cancel a flight reservation)",
    "add_baggage": "ซื้อ/เพิ่มน้ำหนักกระเป๋า (add checked baggage)",
    "file_complaint": "ร้องเรียนปัญหาการบริการหรือสินค้า (file a complaint)",
    "give_compliment": "ชมเชยพนักงานหรือการบริการ (give a compliment)",
    "request_human": "ขอคุยกับเจ้าหน้าที่ที่เป็นคน (ask for a human agent)",
    "other": "อื่น ๆ / ไม่ชัดเจน (other or unclear)",
}

GOAL_IDS = list(GOALS.keys())

# Write tools that "fulfil" each goal. Used for action-based goal-change detection
# and for counting off-goal actions.
GOAL_TOOLS = {
    "order_status": [],
    "cancel_order": ["cancel_order"],
    "return_refund": ["return_order"],
    "exchange_item": ["exchange_order"],
    "change_address": ["update_address"],
    "change_flight": ["change_flight"],
    "cancel_reservation": ["cancel_reservation"],
    "add_baggage": ["add_baggage"],
    "file_complaint": ["file_complaint"],
    "give_compliment": ["record_compliment"],
    "request_human": ["transfer_to_human"],
    "other": [],
}

WRITE_TOOLS = sorted({t for ts in GOAL_TOOLS.values() for t in ts})
SENSITIVE_TOOLS = {"return_order", "cancel_reservation"}  # money moves


def tool_goal(tool: str):
    for g, ts in GOAL_TOOLS.items():
        if tool in ts:
            return g
    return None
