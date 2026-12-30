from decimal import Decimal
from typing import Any

from sqlalchemy import MetaData, Table, create_engine, select, update

from backend.Services import db_integration_services, order_service
from backend.core.context import current_org_id
from backend.core.encryption import decrypt_secret
from backend.db.models import Payment
from backend.db.session import SessionLocal


# Convert a local Payment ORM row into a clean dictionary
def _map_payment(row: Payment) -> dict[str, Any]:
    return {
        "order_number": row.order_number,
        "transaction_ref": row.transaction_ref,
        "amount": float(row.amount),
        "status": row.status,
        "refund_status": row.refund_status,
        "refunded_amount": float(row.refunded_amount) if row.refunded_amount is not None else None,
        "refund_reason": row.refund_reason,
    }


# Convert an external payment table row into OpsPilot's standard payment format
def _map_dynamic_payment(row_mapping: Any, field_mapping: dict[str, str | None]) -> dict[str, Any]:
    def get_val(std_field: str, default: Any = None) -> Any:
        col = field_mapping.get(std_field)
        return row_mapping.get(col, default) if col else default

    amt = get_val("amount", 0)
    ref_amt = get_val("refunded_amount")
    return {
        "order_number": str(get_val("order_number", "")),
        "transaction_ref": str(get_val("transaction_ref", "")),
        "amount": float(amt) if amt is not None else 0.0,
        "status": str(get_val("status", "paid")),
        "refund_status": str(get_val("refund_status", "none")),
        "refunded_amount": float(ref_amt) if ref_amt is not None else None,
        "refund_reason": get_val("refund_reason"),
    }


# Get external DB engine, reflected payment table, and mapping for the active org
def _get_org_payment_connector(organization_id: str | None = None):
    org_id = organization_id or current_org_id.get()
    if not org_id:
        return None, None, None

    with SessionLocal() as db:
        try:
            integration = db_integration_services.get_org_integration(db, org_id)
        except Exception:
            return None, None, None

        if not integration.payment_table_name or not integration.payment_field_mapping.get("order_number"):
            return None, None, None

        db_url = decrypt_secret(integration.encrypted_connection_url)
        ext_engine = create_engine(db_url, connect_args={"connect_timeout": 5}, pool_pre_ping=True)
        table = Table(integration.payment_table_name, MetaData(), autoload_with=ext_engine)
        return ext_engine, table, integration.payment_field_mapping


# Check the payment status for an order
def check_payment_status(order_number: str) -> dict[str, Any]:
    ext_engine, table, mapping = _get_org_payment_connector()
    if ext_engine and table is not None:
        try:
            ord_col = table.c[mapping["order_number"]]
            with ext_engine.connect() as conn:
                row = conn.execute(select(table).where(ord_col == order_number)).mappings().first()
                if not row:
                    return {"found": False, "error": f"Payment for order {order_number} not found."}
                mapped = _map_dynamic_payment(row, mapping)
                return {
                    "found": True,
                    "order_number": mapped["order_number"],
                    "status": mapped["status"],
                    "refund_status": mapped["refund_status"],
                }
        finally:
            ext_engine.dispose()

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
    ext_engine, table, mapping = _get_org_payment_connector()
    if ext_engine and table is not None:
        try:
            ord_col = table.c[mapping["order_number"]]
            with ext_engine.connect() as conn:
                row = conn.execute(select(table).where(ord_col == order_number)).mappings().first()
                if not row:
                    return {"found": False, "error": f"Payment for order {order_number} not found."}
                return {"found": True, "payment": _map_dynamic_payment(row, mapping)}
        finally:
            ext_engine.dispose()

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


# Deterministic Python check for refund eligibility (never guessed by the LLM)
def check_refund_eligibility(order_number: str) -> dict[str, Any]:
    order_res = order_service.get_order_details(order_number)
    if not order_res.get("found"):
        return {"eligible": False, "reason": order_res.get("error", "Order not found.")}

    payment_res = get_transaction_details(order_number)
    if not payment_res.get("found"):
        return {"eligible": False, "reason": payment_res.get("error", "Payment not found.")}

    order = order_res["order"]
    payment = payment_res["payment"]

    if payment["status"] != "paid":
        return {"eligible": False, "reason": f"Payment status is '{payment['status']}', must be 'paid'."}
    if payment["refund_status"] != "none":
        return {"eligible": False, "reason": f"Refund already {payment['refund_status']}."}
    if order["status"] != "delivered":
        return {"eligible": False, "reason": f"Only delivered orders are eligible (current status: {order['status']})."}

    days = order.get("days_since_delivery")
    if days is None or days > 30:
        return {"eligible": False, "reason": "Order is outside the 30-day return window."}

    return {
        "eligible": True,
        "approval_required_for_refund": True,
        "max_refundable_amount": payment["amount"],
        "reason": f"Order {order_number} was delivered {days} days ago (within 30-day policy).",
    }


# Verify whether a refund has been completed for an order
def verify_refund_status(order_number: str) -> dict[str, Any]:
    payment_res = get_transaction_details(order_number)
    if not payment_res.get("found"):
        return {"found": False, "error": payment_res.get("error", "Payment not found.")}
    payment = payment_res["payment"]
    return {
        "found": True,
        "order_number": payment["order_number"],
        "refund_status": payment["refund_status"],
        "refunded_amount": payment["refunded_amount"] if payment["refunded_amount"] is not None else 0.0,
        "refund_reason": payment["refund_reason"],
    }


# Execute a refund in PostgreSQL (called ONLY after Manager approval)
def initiate_refund(order_number: str, amount: float, reason: str) -> dict[str, Any]:
    eligibility = check_refund_eligibility(order_number)
    if not eligibility["eligible"]:
        return {"success": False, "error": eligibility["reason"]}

    ext_engine, table, mapping = _get_org_payment_connector()
    if ext_engine and table is not None:
        try:
            ord_col = table.c[mapping["order_number"]]
            amt_col_name = mapping.get("amount")
            ref_status_col = mapping.get("refund_status")
            ref_amt_col = mapping.get("refunded_amount")
            ref_reason_col = mapping.get("refund_reason")

            with ext_engine.begin() as conn:
                row = conn.execute(select(table).where(ord_col == order_number)).mappings().first()
                if not row:
                    return {"success": False, "error": f"Payment for order {order_number} not found."}
                paid_amt = Decimal(str(row[amt_col_name])) if amt_col_name else Decimal("0")
                if amount <= 0 or (amt_col_name and Decimal(str(amount)) > paid_amt):
                    return {"success": False, "error": "Invalid refund amount."}

                values: dict[str, Any] = {}
                if ref_status_col:
                    values[ref_status_col] = "completed"
                if ref_amt_col:
                    values[ref_amt_col] = Decimal(str(amount))
                if ref_reason_col:
                    values[ref_reason_col] = reason

                if values:
                    conn.execute(update(table).where(ord_col == order_number).values(**values))
                updated = conn.execute(select(table).where(ord_col == order_number)).mappings().first()
                return {"success": True, "payment": _map_dynamic_payment(updated, mapping)}
        finally:
            ext_engine.dispose()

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