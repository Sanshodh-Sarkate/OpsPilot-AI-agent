from backend.Services import approval_services, order_service, payment_service
from backend.agent.tools.order_tools import prepare_cancel_order
from backend.agent.tools.payment_tools import prepare_refund


# Verify prepare_cancel_order returns HITL approval payload for eligible orders
def test_prepare_cancel_order_eligible(monkeypatch):
    monkeypatch.setattr(
        order_service,
        "check_order_eligibility",
        lambda order_number: {"eligible_for_cancel": True},
    )
    res = prepare_cancel_order.invoke({"order_number": "4822", "reason": "Changed mind"})
    assert res["requires_approval"] is True
    assert res["action_name"] == "cancel_order"
    assert res["action_payload"]["order_number"] == "4822"


# Verify prepare_cancel_order blocks delivered/ineligible orders
def test_prepare_cancel_order_ineligible(monkeypatch):
    monkeypatch.setattr(
        order_service,
        "check_order_eligibility",
        lambda order_number: {"eligible_for_cancel": False, "reason": "Order is already delivered."},
    )
    res = prepare_cancel_order.invoke({"order_number": "4821", "reason": "Changed mind"})
    assert res["requires_approval"] is False
    assert "delivered" in res["error"]


# Verify prepare_refund validates amount bounds and prepares approval
def test_prepare_refund_validation_and_success(monkeypatch):
    monkeypatch.setattr(
        payment_service,
        "check_refund_eligibility",
        lambda order_number: {"eligible": True, "max_refundable_amount": 500.0},
    )

    bad = prepare_refund.invoke({"order_number": "9001", "amount": 900.0, "reason": "Damaged"})
    assert bad["requires_approval"] is False

    good = prepare_refund.invoke({"order_number": "9001", "amount": 500.0, "reason": "Damaged"})
    assert good["requires_approval"] is True
    assert good["action_name"] == "initiate_refund"


# Verify unsupported action names are rejected by approval dispatcher
def test_execute_approved_action_rejects_unknown():
    res = approval_services._execute_approved_action("drop_database", {})
    assert res["success"] is False
    assert "Unsupported action" in res["error"]
