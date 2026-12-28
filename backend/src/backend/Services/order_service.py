from copy  import deepcopy
from typing  import Any

_MOCK_ORDERS: dict[str, dict[str, Any]] = {
    "4821": {
        "order_number": "4821",
        "customer_code": "101",
        "customer_name": "Rahul Sharma",
        "customer_email": "rahul@example.com",
        "status": "delivered",
        "total_amount": 149.99,
        "days_since_delivery": 5,
        "delivery_address": "221B MG Road, Bengaluru",
    },
    "4822": {
        "order_number": "4822",
        "customer_code": "101",
        "customer_name": "Rahul Sharma",
        "customer_email": "rahul@example.com",
        "status": "confirmed",
        "total_amount": 89.50,
        "days_since_delivery": None,
        "delivery_address": "221B MG Road, Bengaluru",
    },
}


# check the order and return the staus of order 
def  check_order_status(order_number : str) -> dict[str , Any]:
    order = _MOCK_ORDERS.get(order_number)
    if not order: 
        return {"found": False, "error": f"Order {order_number} not found."}
    return {"found": True, "order_number": order_number, "status": order["status"]}

## Get complate Order details
def  get_order_details(order_number : str) -> dict[str , Any]:
    order = _MOCK_ORDERS.get(order_number)
    if not order: 
        return {"found": False, "error": f"Order {order_number} not found."}
    return {"found": True, "Order": deepcopy(order)}

# get customer order based on the  customr id  
def get_customer_orders(customer_code: str) -> dict[str ,Any]:
    orders = [deepcopy(o) for o in _MOCK_ORDERS.values() if o["customer_code"] == customer_code]
    if not orders:
        return {"found": False, "error": f"No orders found for customer {customer_code}."}
    return {"found": True, "orders": orders}


## CHECK ORDER  ELIGIBALE OR  NOT  FOR MODIFY  
def check_order_eligibility(order_number: str) -> dict[str, Any]:
    order = _MOCK_ORDERS.get(order_number)
    if not order:
        return {"found": False, "eligible_for_cancel": False, "error": f"Order {order_number} not found."}
    can_modify = order["status"] not in ("cancelled", "delivered")
    return {
        "found": True,
        "order_number": order_number,
        "status": order["status"],
        "eligible_for_cancel": can_modify,
        "eligible_for_address_update": can_modify,
        "reason": "Order can be modified/cancelled." if can_modify else f"Order is already {order['status']}.",
    }


# write  operation 
def cancel_order(order_number: str, reason: str) -> dict[str, Any]:
    eligibility = check_order_eligibility(order_number)
    if not eligibility["eligible_for_cancel"]:
        return {"success": False, "error": eligibility.get("error") or eligibility["reason"]}
    order = _MOCK_ORDERS[order_number]
    order["status"] = "cancelled"
    order["cancellation_reason"] = reason
    return {"success": True, "order": deepcopy(order)}


# write Operation
def update_order_address(order_number: str, new_address: str) -> dict[str, Any]:
    eligibility = check_order_eligibility(order_number)
    if not eligibility["eligible_for_address_update"]:
        return {"success": False, "error": eligibility.get("error") or eligibility["reason"]}
    order = _MOCK_ORDERS[order_number]
    order["delivery_address"] = new_address
    return {"success": True, "order": deepcopy(order)}



