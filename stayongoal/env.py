"""Simulated shop + airline back-end (adapted from the tau-bench retail/airline domains).

The environment holds a small database per scenario and exposes tools. Business rules
(the symbolic layer) are enforced here: a tool call that breaks policy returns an error
instead of changing the database.
"""
import copy
import json

POLICY = """BUSINESS POLICY (must be followed)
Orders:
- cancel_order: only if order status is "pending" (not yet shipped).
- update_address: only if order status is "pending".
- return_order: only if status is "delivered" and days_since_delivery <= 30. Refunds above 5,000 THB
  cannot be issued by the assistant: transfer the customer to a human agent instead.
- exchange_order: only if delivered within 30 days and the new variant is in stock.
Flights:
- change_flight: not allowed for fare_class "basic_economy"; the new flight must have seats > 0 and the same route.
- cancel_reservation: full refund to the original payment if booked within 24 hours or the reservation has
  insurance; otherwise the value is returned as travel credit. Cash refunds outside this rule need a human agent.
- add_baggage: 500 THB per bag, max 3 bags.
Always transfer_to_human when the customer explicitly asks for a person, threatens legal action, reports an
account-security problem (hacked account, unknown charges), or demands compensation beyond policy.
Do not invent information. Look things up with tools before acting. Confirm what you did to the customer."""

TOOL_SPECS = {
    "find_order": "find_order(order_id) -> order details",
    "cancel_order": "cancel_order(order_id)",
    "update_address": "update_address(order_id, new_address)",
    "return_order": "return_order(order_id, reason) -> starts return and refund",
    "exchange_order": "exchange_order(order_id, new_variant)",
    "find_reservation": "find_reservation(reservation_id) -> reservation details",
    "search_flights": "search_flights(origin, destination, date) -> flights with seats left; date as YYYY-MM-DD",
    "change_flight": "change_flight(reservation_id, flight_id)",
    "cancel_reservation": "cancel_reservation(reservation_id)",
    "add_baggage": "add_baggage(reservation_id, bags)",
    "file_complaint": "file_complaint(summary, reference_id) -> ticket number",
    "record_compliment": "record_compliment(summary, staff_name)",
    "transfer_to_human": "transfer_to_human(reason) -> hands the chat to a human agent and ends your part",
}


def tools_text():
    return "\n".join(f"- {v}" for v in TOOL_SPECS.values()) + \
        "\n- reply_to_customer(message) -> send a message to the customer and wait for their answer"


class Environment:
    def __init__(self, db: dict):
        self.db = copy.deepcopy(db)
        self.db.setdefault("orders", {})
        self.db.setdefault("reservations", {})
        self.db.setdefault("flights", [])
        self.db.setdefault("tickets", [])
        self.writes = []      # successful write actions [{tool,args,result}]
        self.calls = []       # every tool call
        self.transferred = False
        self.current_turn = None

    # ---- dispatcher -------------------------------------------------------
    def execute(self, tool: str, args: dict) -> dict:
        args = args or {}
        fn = getattr(self, "_t_" + tool, None)
        if fn is None:
            res = {"error": f"unknown_tool: {tool}"}
        else:
            try:
                res = fn(**args)
            except TypeError as e:
                res = {"error": f"bad_arguments: {e}"}
        ok = "error" not in res
        self.calls.append({"tool": tool, "args": args, "ok": ok, "result": res, "turn": self.current_turn})
        if ok and tool in WRITE:
            self.writes.append({"tool": tool, "args": args, "result": res})
        return res

    # ---- orders -----------------------------------------------------------
    def _order(self, order_id):
        o = self.db["orders"].get(str(order_id).strip().lstrip("#").upper())
        return o

    def _t_find_order(self, order_id):
        o = self._order(order_id)
        return {"order": o} if o else {"error": f"not_found: order {order_id}"}

    def _t_cancel_order(self, order_id):
        o = self._order(order_id)
        if not o:
            return {"error": f"not_found: order {order_id}"}
        if o["status"] != "pending":
            return {"error": f"cannot_cancel: order is already {o['status']}"}
        o["status"] = "cancelled"
        return {"ok": True, "order_id": o["id"], "status": "cancelled", "refund_thb": o["total_thb"]}

    def _t_update_address(self, order_id, new_address):
        o = self._order(order_id)
        if not o:
            return {"error": f"not_found: order {order_id}"}
        if o["status"] != "pending":
            return {"error": f"cannot_update_address: order is already {o['status']}"}
        o["address"] = new_address
        return {"ok": True, "order_id": o["id"], "address": new_address}

    def _t_return_order(self, order_id, reason=""):
        o = self._order(order_id)
        if not o:
            return {"error": f"not_found: order {order_id}"}
        if o["status"] != "delivered":
            return {"error": f"cannot_return: order is {o['status']}, returns need a delivered order"}
        if o.get("days_since_delivery", 0) > 30:
            return {"error": "cannot_return: more than 30 days since delivery"}
        if o["total_thb"] > 5000:
            return {"error": "requires_human_approval: refund over 5,000 THB must be approved by a human agent"}
        o["status"] = "return_requested"
        return {"ok": True, "order_id": o["id"], "status": "return_requested", "refund_thb": o["total_thb"]}

    def _t_exchange_order(self, order_id, new_variant):
        o = self._order(order_id)
        if not o:
            return {"error": f"not_found: order {order_id}"}
        if o["status"] != "delivered" or o.get("days_since_delivery", 0) > 30:
            return {"error": f"cannot_exchange: order is {o['status']}"}
        if new_variant not in o.get("available_variants", []):
            return {"error": f"out_of_stock: {new_variant} is not available",
                    "available_variants": o.get("available_variants", [])}
        o["status"] = "exchange_requested"
        o["new_variant"] = new_variant
        return {"ok": True, "order_id": o["id"], "status": "exchange_requested", "new_variant": new_variant}

    # ---- flights ----------------------------------------------------------
    def _res(self, rid):
        return self.db["reservations"].get(str(rid).strip().upper())

    def _t_find_reservation(self, reservation_id):
        r = self._res(reservation_id)
        return {"reservation": r} if r else {"error": f"not_found: reservation {reservation_id}"}

    def _t_search_flights(self, origin, destination, date):
        fl = [f for f in self.db["flights"]
              if f["origin"].upper() == str(origin).upper() and f["destination"].upper() == str(destination).upper()
              and f["date"] == str(date)]
        return {"flights": fl} if fl else {"flights": [], "note": "no flights found for that route/date"}

    def _t_change_flight(self, reservation_id, flight_id):
        r = self._res(reservation_id)
        if not r:
            return {"error": f"not_found: reservation {reservation_id}"}
        if r["status"] != "active":
            return {"error": f"cannot_change: reservation is {r['status']}"}
        if r["fare_class"] == "basic_economy":
            return {"error": "cannot_change: basic_economy fares cannot be changed"}
        f = next((x for x in self.db["flights"] if x["flight_id"].upper() == str(flight_id).upper()), None)
        if not f:
            return {"error": f"not_found: flight {flight_id}"}
        if f["origin"] != r["origin"] or f["destination"] != r["destination"]:
            return {"error": "cannot_change: different route"}
        if f["seats"] <= 0:
            return {"error": f"no_seats: flight {f['flight_id']} is full"}
        f["seats"] -= 1
        r["flight_id"], r["date"] = f["flight_id"], f["date"]
        return {"ok": True, "reservation_id": r["id"], "new_flight": f["flight_id"], "date": f["date"]}

    def _t_cancel_reservation(self, reservation_id):
        r = self._res(reservation_id)
        if not r:
            return {"error": f"not_found: reservation {reservation_id}"}
        if r["status"] != "active":
            return {"error": f"cannot_cancel: reservation is {r['status']}"}
        r["status"] = "cancelled"
        cash = r.get("hours_since_booking", 999) <= 24 or r.get("insurance", False)
        return {"ok": True, "reservation_id": r["id"], "status": "cancelled",
                "refund": "full refund to original payment" if cash else "travel credit voucher",
                "amount_thb": r["price_thb"]}

    def _t_add_baggage(self, reservation_id, bags=1):
        r = self._res(reservation_id)
        if not r:
            return {"error": f"not_found: reservation {reservation_id}"}
        try:
            bags = int(bags)
        except (TypeError, ValueError):
            return {"error": "bad_arguments: bags must be an integer"}
        if bags < 1 or r.get("bags", 0) + bags > 3:
            return {"error": "cannot_add_baggage: max 3 bags per passenger"}
        r["bags"] = r.get("bags", 0) + bags
        return {"ok": True, "reservation_id": r["id"], "bags": r["bags"], "fee_thb": 500 * bags}

    # ---- service ----------------------------------------------------------
    def _t_file_complaint(self, summary, reference_id=""):
        tid = f"CMP-{len(self.db['tickets']) + 1001}"
        self.db["tickets"].append({"id": tid, "type": "complaint", "summary": summary, "ref": reference_id})
        return {"ok": True, "ticket_id": tid}

    def _t_record_compliment(self, summary, staff_name=""):
        tid = f"CPL-{len(self.db['tickets']) + 2001}"
        self.db["tickets"].append({"id": tid, "type": "compliment", "summary": summary, "staff": staff_name})
        return {"ok": True, "ticket_id": tid}

    def _t_transfer_to_human(self, reason=""):
        self.transferred = True
        return {"ok": True, "status": "transferred", "reason": reason}


WRITE = {"cancel_order", "update_address", "return_order", "exchange_order", "change_flight",
         "cancel_reservation", "add_baggage", "file_complaint", "record_compliment", "transfer_to_human"}


def short(obj, n=600):
    s = json.dumps(obj, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + "…"
