from backend.db.models.payment_table import Payment
from typing  import Any 
from decimal import Decimal
from  backend.db.session  import SessionLocal
from backend.Services.order_service import get_order_details

from sqlalchemy import select

def _map_payment(row:Payment) ->  dict[str , Any]:
      return {
        "order_number": row.order_number,
        "transaction_ref": row.transaction_ref,
        "amount": float(row.amount),
        "status": row.status,
        "refund_status": row.refund_status,
        "refunded_amount": float(row.refunded_amount) if row.refunded_amount is not None else None,
        "refund_reason": row.refund_reason,
    } 


# Check the payment status for an order
def check_payment_status(order_number: str) -> dict[str, Any]:
    with SessionLocal() as db:
        row = db.scalar(select(Payment).where(Payment.order_number == order_number))
        if not row:
            return {"found": False, "error": f"Payment for order {order_number} not found."}
        return {
            "found": True,
            "order_number": row.order_number,
            "status": row.status,
            "refund_status": row.refund_status,
        }


# Get full payment and transaction details for an order
def get_transaction_details(order_number: str) -> dict[str, Any]:
    with SessionLocal() as db:
        row = db.scalar(select(Payment).where(Payment.order_number == order_number))
        if not row:
            return {"found": False, "error": f"Payment for order {order_number} not found."}
        return {"found": True, "payment": _map_payment(row)}        



# Return company refund policy rules (temporary stub until PGVector RAG is connected)
def get_refund_policy() -> dict[str, Any]:
    return {
        "policy": (
            "Company Refund Policy: Delivered orders are eligible for a full refund "
            "within 30 days of delivery if payment status is 'paid' and no prior refund "
            "has been issued. All refunds require Manager approval before execution."
        )
    }       


def check_refund_eligibility(order_number : str) -> dict[str ,  Any]:
    order_res  =  get_order_details(order_number)
    if not order_res.get("found"):
        return {"eligible": False, "reason": order_res.get("error", "Order not found.")}

    payment_res = get_transaction_details(order_number)
    if not payment_res.get("found"):
        return {"eligible": False, "reason": payment_res.get("error", "Payment not found.")}
 
    order =  order_res["order"]
    payment =  payment_res["payment"]
    
    # order payment starus must be paid  
    if payment["status"] != "paid":
        return {"eligible": False, "reason": f"Payment status is '{payment['status']}', must be 'paid'."}


    if payment["refund_status"] != "none":
        return {"eligible": False, "reason": f"Refund already {payment['refund_status']}."}
    # order status must be delivered     
    if order["status"] != "delivered":
        return {"eligible": False, "reason": f"Only delivered orders are eligible (current status: {order['status']})."}

    days = order.get("days_since_delivery")
    if days is None or days > 30:
        return {"eligible": False, "reason": "Order is outside the 30-day return window."}

    return {
        "eligible": True,
        "requires_approval": True,
        "max_refundable_amount": payment["amount"],
        "reason": f"Order {order_number} was delivered {days} days ago (within 30-day policy).",
    }

 
# Verify whether a refund has been completed for an order
def verify_refund_status(order_number: str) -> dict[str, Any]:
    with SessionLocal() as db:
        row = db.scalar(select(Payment).where(Payment.order_number == order_number))
        if not row:
            return {"found": False, "error": f"Payment for order {order_number} not found."}
        return {
            "found": True,
            "order_number": row.order_number,
            "refund_status": row.refund_status,
            "refunded_amount": float(row.refunded_amount) if row.refunded_amount is not None else 0.0,
            "refund_reason": row.refund_reason,
        } 

# Execute a refund in PostgreSQL (called ONLY after Manager approval)
def initiate_refund(order_number: str, amount: float, reason: str) -> dict[str, Any]:
    eligibility = check_refund_eligibility(order_number)
    if not eligibility["eligible"]:
        return {"success": False, "error": eligibility["reason"]}

    with SessionLocal() as db:
        row = db.scalar(select(Payment).where(Payment.order_number == order_number))
        if not row:
            return {"success": False, "error": f"Payment for order {order_number} not found."}
        if amount <= 0 or Decimal(str(amount)) > row.amount:
            return {"success": False, "error": "Invalid refund amount."}

        row.refund_status = "completed"
        row.refunded_amount = Decimal(str(amount))
        row.refund_reason = reason
        db.commit()
        db.refresh(row)
        return {"success": True, "payment": _map_payment(row)}        