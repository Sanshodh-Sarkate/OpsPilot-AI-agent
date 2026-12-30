from typing import Any

from langchain_core.tools import tool

from backend.Services import payment_service


# Tool: Check payment status for an order
@tool
def check_payment_status(order_number: str) -> dict[str, Any]:
    """Check the payment status (paid, pending, failed) and refund status for an order."""
    return payment_service.check_payment_status(order_number)


# Tool: Get full payment transaction details for an order
@tool
def get_transaction_details(order_number: str) -> dict[str, Any]:
    """Get full payment transaction details (amount, transaction_ref, refund_status) for an order."""
    return payment_service.get_transaction_details(order_number)


# Tool: Search company refund policy rules
@tool
def search_refund_policy(query: str) -> dict[str, Any]:
    """Search the company refund policy rules and conditions."""
    return payment_service.get_refund_policy()


# Tool: Check deterministic refund eligibility for an order
@tool
def check_refund_eligibility(order_number: str) -> dict[str, Any]:
    """Check whether an order is eligible for a refund under company policy."""
    return payment_service.check_refund_eligibility(order_number)


# Tool: Verify whether a refund has already been completed
@tool
def verify_refund_status(order_number: str) -> dict[str, Any]:
    """Verify the refund status and refunded amount for an order."""
    return payment_service.verify_refund_status(order_number)


# Tool: Prepare a refund request for Manager approval (never executes directly)
@tool
def prepare_refund(order_number: str, amount: float, reason: str) -> dict[str, Any]:
    """Prepare a refund request for Manager approval. Does NOT execute the refund immediately."""
    eligibility = payment_service.check_refund_eligibility(order_number)
    if not eligibility.get("eligible"):
        return {
            "requires_approval": False,
            "success": False,
            "error": eligibility.get("reason", "Order is not eligible for refund."),
        }

    max_amount = eligibility.get("max_refundable_amount", 0.0)
    if amount <= 0 or amount > max_amount:
        return {
            "requires_approval": False,
            "success": False,
            "error": f"Invalid refund amount. Must be between 0 and {max_amount}.",
        }

    return {
        "requires_approval": True,
        "action_name": "initiate_refund",
        "action_payload": {
            "order_number": order_number,
            "amount": amount,
            "reason": reason,
        },
        "message": f"Refund of {amount} for order {order_number} prepared and sent for Manager approval.",
    }


PAYMENT_TOOLS = [
    check_payment_status,
    get_transaction_details,
    search_refund_policy,
    check_refund_eligibility,
    verify_refund_status,
    prepare_refund,
]