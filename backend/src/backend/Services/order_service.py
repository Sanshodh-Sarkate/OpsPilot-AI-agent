from copy  import deepcopy
from typing  import Any
from sqlalchemy import select

# _MOCK_ORDERS: dict[str, dict[str, Any]] = {
#     "4821": {
#         "order_number": "4821",
#         "customer_code": "101",
#         "customer_name": "Rahul Sharma",
#         "customer_email": "rahul@example.com",
#         "status": "delivered",
#         "total_amount": 149.99,
#         "days_since_delivery": 5,
#         "delivery_address": "221B MG Road, Bengaluru",
#     },
#     "4822": {
#         "order_number": "4822",
#         "customer_code": "101",
#         "customer_name": "Rahul Sharma",
#         "customer_email": "rahul@example.com",
#         "status": "confirmed",
#         "total_amount": 89.50,
#         "days_since_delivery": None,
#         "delivery_address": "221B MG Road, Bengaluru",
#     },
# }

from backend.db.models import ClientSalesOrder
from backend.db.session import SessionLocal


def _map_client_order(row: ClientSalesOrder) -> dict[str, Any]:
    """Translate third-party table columns into OpsPilot's standard format."""
    return {
        "order_number": row.ord_ref,
        "customer_code": row.cust_ref,
        "customer_name": row.buyer_name,
        "customer_email": row.buyer_email,
        "status": row.ord_state,
        "total_amount": float(row.grand_total),
        "days_since_delivery": row.delivered_days_ago,
        "delivery_address": row.shipping_addr,
    }

# check the order and return the staus of order 
def check_order_status(order_number: str) -> dict[str, Any]:
    with SessionLocal() as db:
        row = db.scalar(
            select(ClientSalesOrder).where(ClientSalesOrder.ord_ref == order_number)
        )
        if not row:
            return {"found": False, "error": f"Order {order_number} not found."}
        return {"found": True, "order_number": row.ord_ref, "status": row.ord_state}

## Get complate Order details
def get_order_details(order_number: str) -> dict[str, Any]:
    with SessionLocal() as db:
        row = db.scalar(
            select(ClientSalesOrder).where(ClientSalesOrder.ord_ref == order_number)
        )
        if not row:
            return {"found": False, "error": f"Order {order_number} not found."}
        return {"found": True, "order": _map_client_order(row)}


# get customer order based on the  customr id  
def get_customer_orders(customer_code: str) -> dict[str, Any]:
    with SessionLocal() as db:
        rows = list(
            db.scalars(
                select(ClientSalesOrder).where(ClientSalesOrder.cust_ref == customer_code)
            )
        )
        if not rows:
            return {"found": False, "error": f"No orders found for customer {customer_code}."}
        return {"found": True, "orders": [_map_client_order(r) for r in rows]}


## CHECK ORDER  ELIGIBALE OR  NOT  FOR MODIFY  
def check_order_eligibility(order_number: str) -> dict[str, Any]:
    with SessionLocal() as db:
        row = db.scalar(
            select(ClientSalesOrder).where(ClientSalesOrder.ord_ref == order_number)
        )
        if not row:
            return {
                "found": False,
                "eligible_for_cancel": False,
                "error": f"Order {order_number} not found.",
            }
        can_modify = row.ord_state not in ("cancelled", "delivered")
        return {
            "found": True,
            "order_number": row.ord_ref,
            "status": row.ord_state,
            "eligible_for_cancel": can_modify,
            "eligible_for_address_update": can_modify,
            "reason": (
                "Order can be modified/cancelled."
                if can_modify
                else f"Order is already {row.ord_state}."
            ),
        }

# write  operation 
def cancel_order(order_number: str, reason: str) -> dict[str, Any]:
    with SessionLocal() as db:
        row = db.scalar(
            select(ClientSalesOrder).where(ClientSalesOrder.ord_ref == order_number)
        )
        if not row:
            return {"success": False, "error": f"Order {order_number} not found."}
        if row.ord_state in ("cancelled", "delivered"):
            return {
                "success": False,
                "error": f"Order {order_number} cannot be cancelled (status: {row.ord_state}).",
            }
        row.ord_state = "cancelled"
        row.cancel_note = reason
        db.commit()
        db.refresh(row)
        return {"success": True, "order": _map_client_order(row)}

# write Operation
def update_order_address(order_number: str, new_address: str) -> dict[str, Any]:
    with SessionLocal() as db:
        row = db.scalar(
            select(ClientSalesOrder).where(ClientSalesOrder.ord_ref == order_number)
        )
        if not row:
            return {"success": False, "error": f"Order {order_number} not found."}
        if row.ord_state in ("cancelled", "delivered"):
            return {
                "success": False,
                "error": f"Cannot update address for order {order_number} (status: {row.ord_state}).",
            }
        row.shipping_addr = new_address
        db.commit()
        db.refresh(row)
        return {"success": True, "order": _map_client_order(row)}


