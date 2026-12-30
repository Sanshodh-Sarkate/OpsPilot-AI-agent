from typing import Any

from langchain_core.tools import tool

from backend.Services import order_service


@tool
def check_order_status(order_number: str) -> dict[str, Any]:
    """Check the current status of an order by its order number (e.g., '4821')."""
    return order_service.check_order_status(order_number)


@tool
def get_order_details(order_number: str) -> dict[str, Any]:
    """Get full details of an order including status, total amount, customer, and address."""
    return order_service.get_order_details(order_number)


@tool
def get_customer_orders(customer_code: str) -> dict[str, Any]:
    """Retrieve all orders belonging to a specific customer code (e.g., '101')."""
    return order_service.get_customer_orders(customer_code)


@tool
def check_order_eligibility(order_number: str) -> dict[str, Any]:
    """Check whether an order is eligible for cancellation or delivery address update."""
    return order_service.check_order_eligibility(order_number)


@tool
def prepare_cancel_order(order_number: str, reason: str) -> dict[str, Any]:
    """Prepare an order cancellation request for Manager approval. Does NOT cancel immediately."""
    eligibility = order_service.check_order_eligibility(order_number)
    if not eligibility.get("eligible_for_cancel"):
        return {
            "requires_approval": False,
            "success": False,
            "error": eligibility.get("error") or eligibility.get("reason"),
        }

    return {
        "requires_approval": True,
        "action_name": "cancel_order",
        "action_payload": {
            "order_number": order_number,
            "reason": reason,
        },
        "message": f"Cancellation for order {order_number} prepared and sent for Manager approval.",
    }


@tool
def prepare_update_order_address(order_number: str, new_address: str) -> dict[str, Any]:
    """Prepare an order delivery address update for Manager approval. Does NOT update immediately."""
    eligibility = order_service.check_order_eligibility(order_number)
    if not eligibility.get("eligible_for_address_update"):
        return {
            "requires_approval": False,
            "success": False,
            "error": eligibility.get("error") or eligibility.get("reason"),
        }

    return {
        "requires_approval": True,
        "action_name": "update_order_address",
        "action_payload": {
            "order_number": order_number,
            "new_address": new_address,
        },
        "message": f"Address update for order {order_number} prepared and sent for Manager approval.",
    }


ORDER_TOOLS = [
    check_order_status,
    get_order_details,
    get_customer_orders,
    check_order_eligibility,
    prepare_cancel_order,
    prepare_update_order_address,
]