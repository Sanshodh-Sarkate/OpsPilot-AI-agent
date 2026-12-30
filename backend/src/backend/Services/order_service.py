from typing import Any

from sqlalchemy import MetaData, Table, create_engine, select, update

from backend.Services import db_integration_services
from backend.core.context import current_org_id
from backend.core.encryption import decrypt_secret
from backend.db.models import ClientSalesOrder
from backend.db.session import SessionLocal


# Map a row from any external table into OpsPilot's standard order format
def _map_dynamic_row(row_mapping: Any, field_mapping: dict[str, str | None]) -> dict[str, Any]:
    def get_val(std_field: str, default: Any = None) -> Any:
        col = field_mapping.get(std_field)
        return row_mapping.get(col, default) if col else default

    total = get_val("total_amount", 0)
    return {
        "order_number": str(get_val("order_number", "")),
        "customer_code": str(get_val("customer_code", "")),
        "customer_name": get_val("customer_name", ""),
        "customer_email": get_val("customer_email", ""),
        "status": str(get_val("status", "")),
        "total_amount": float(total) if total is not None else 0.0,
        "days_since_delivery": get_val("days_since_delivery"),
        "delivery_address": get_val("delivery_address", ""),
    }


# Get the external DB engine, reflected table, and field mapping for the active org
def _get_org_connector(organization_id: str | None = None):
    org_id = organization_id or current_org_id.get()
    if not org_id:
        return None, None, None

    with SessionLocal() as db:
        try:
            integration = db_integration_services.get_org_integration(db, org_id)
        except Exception:
            return None, None, None

        db_url = decrypt_secret(integration.encrypted_connection_url)
        ext_engine = create_engine(db_url, connect_args={"connect_timeout": 5}, pool_pre_ping=True)
        table = Table(integration.table_name, MetaData(), autoload_with=ext_engine)
        return ext_engine, table, integration.field_mapping


# Fallback mapper for local ClientSalesOrder when no external integration is configured
def _map_client_order(row: ClientSalesOrder) -> dict[str, Any]:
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


# Check the current status of an order
def check_order_status(order_number: str) -> dict[str, Any]:
    ext_engine, table, mapping = _get_org_connector()
    if ext_engine and table is not None:
        try:
            ord_col = table.c[mapping["order_number"]]
            status_col = table.c[mapping["status"]]
            with ext_engine.connect() as conn:
                row = conn.execute(select(ord_col, status_col).where(ord_col == order_number)).mappings().first()
                if not row:
                    return {"found": False, "error": f"Order {order_number} not found."}
                return {
                    "found": True,
                    "order_number": str(row[mapping["order_number"]]),
                    "status": str(row[mapping["status"]]),
                }
        finally:
            ext_engine.dispose()

    with SessionLocal() as db:
        row = db.scalar(select(ClientSalesOrder).where(ClientSalesOrder.ord_ref == order_number))
        if not row:
            return {"found": False, "error": f"Order {order_number} not found."}
        return {"found": True, "order_number": row.ord_ref, "status": row.ord_state}


# Get full details of an order
def get_order_details(order_number: str) -> dict[str, Any]:
    ext_engine, table, mapping = _get_org_connector()
    if ext_engine and table is not None:
        try:
            ord_col = table.c[mapping["order_number"]]
            with ext_engine.connect() as conn:
                row = conn.execute(select(table).where(ord_col == order_number)).mappings().first()
                if not row:
                    return {"found": False, "error": f"Order {order_number} not found."}
                return {"found": True, "order": _map_dynamic_row(row, mapping)}
        finally:
            ext_engine.dispose()

    with SessionLocal() as db:
        row = db.scalar(select(ClientSalesOrder).where(ClientSalesOrder.ord_ref == order_number))
        if not row:
            return {"found": False, "error": f"Order {order_number} not found."}
        return {"found": True, "order": _map_client_order(row)}


# Get all orders belonging to a specific customer code
def get_customer_orders(customer_code: str) -> dict[str, Any]:
    ext_engine, table, mapping = _get_org_connector()
    if ext_engine and table is not None:
        try:
            cust_key = mapping.get("customer_code")
            if not cust_key:
                return {"found": False, "error": "Customer code column is not mapped for this database."}
            cust_col = table.c[cust_key]
            with ext_engine.connect() as conn:
                rows = conn.execute(select(table).where(cust_col == customer_code)).mappings().all()
                if not rows:
                    return {"found": False, "error": f"No orders found for customer {customer_code}."}
                return {"found": True, "orders": [_map_dynamic_row(r, mapping) for r in rows]}
        finally:
            ext_engine.dispose()

    with SessionLocal() as db:
        rows = list(db.scalars(select(ClientSalesOrder).where(ClientSalesOrder.cust_ref == customer_code)))
        if not rows:
            return {"found": False, "error": f"No orders found for customer {customer_code}."}
        return {"found": True, "orders": [_map_client_order(r) for r in rows]}


# Check whether an order is eligible for cancellation or address update
def check_order_eligibility(order_number: str) -> dict[str, Any]:
    res = get_order_details(order_number)
    if not res["found"]:
        return {"found": False, "eligible_for_cancel": False, "error": res["error"]}
    order = res["order"]
    can_modify = order["status"] not in ("cancelled", "delivered")
    return {
        "found": True,
        "order_number": order["order_number"],
        "status": order["status"],
        "eligible_for_cancel": can_modify,
        "eligible_for_address_update": can_modify,
        "reason": "Order can be modified/cancelled." if can_modify else f"Order is already {order['status']}.",
    }


# Cancel an order (executed only after Manager approval)
def cancel_order(order_number: str, reason: str, organization_id: str | None = None) -> dict[str, Any]:
    ext_engine, table, mapping = _get_org_connector(organization_id)
    if ext_engine and table is not None:
        try:
            ord_col = table.c[mapping["order_number"]]
            status_col_name = mapping["status"]
            cancel_col_name = mapping.get("cancellation_reason")
            with ext_engine.begin() as conn:
                row = conn.execute(select(table).where(ord_col == order_number)).mappings().first()
                if not row:
                    return {"success": False, "error": f"Order {order_number} not found."}
                if row[status_col_name] in ("cancelled", "delivered"):
                    return {
                        "success": False,
                        "error": f"Order {order_number} cannot be cancelled (status: {row[status_col_name]}).",
                    }
                values: dict[str, Any] = {status_col_name: "cancelled"}
                if cancel_col_name:
                    values[cancel_col_name] = reason
                conn.execute(update(table).where(ord_col == order_number).values(**values))
                updated = conn.execute(select(table).where(ord_col == order_number)).mappings().first()
                return {"success": True, "order": _map_dynamic_row(updated, mapping)}
        finally:
            ext_engine.dispose()

    with SessionLocal() as db:
        row = db.scalar(select(ClientSalesOrder).where(ClientSalesOrder.ord_ref == order_number))
        if not row:
            return {"success": False, "error": f"Order {order_number} not found."}
        if row.ord_state in ("cancelled", "delivered"):
            return {"success": False, "error": f"Order {order_number} cannot be cancelled (status: {row.ord_state})."}
        row.ord_state = "cancelled"
        row.cancel_note = reason
        db.commit()
        db.refresh(row)
        return {"success": True, "order": _map_client_order(row)}


# Update delivery address of an order (executed only after Manager approval)
def update_order_address(order_number: str, new_address: str, organization_id: str | None = None) -> dict[str, Any]:
    ext_engine, table, mapping = _get_org_connector(organization_id)
    if ext_engine and table is not None:
        try:
            ord_col = table.c[mapping["order_number"]]
            status_col_name = mapping["status"]
            addr_col_name = mapping.get("delivery_address")
            if not addr_col_name:
                return {"success": False, "error": "Delivery address column is not mapped for this database."}
            with ext_engine.begin() as conn:
                row = conn.execute(select(table).where(ord_col == order_number)).mappings().first()
                if not row:
                    return {"success": False, "error": f"Order {order_number} not found."}
                if row[status_col_name] in ("cancelled", "delivered"):
                    return {
                        "success": False,
                        "error": f"Cannot update address for order {order_number} (status: {row[status_col_name]}).",
                    }
                conn.execute(update(table).where(ord_col == order_number).values(**{addr_col_name: new_address}))
                updated = conn.execute(select(table).where(ord_col == order_number)).mappings().first()
                return {"success": True, "order": _map_dynamic_row(updated, mapping)}
        finally:
            ext_engine.dispose()

    with SessionLocal() as db:
        row = db.scalar(select(ClientSalesOrder).where(ClientSalesOrder.ord_ref == order_number))
        if not row:
            return {"success": False, "error": f"Order {order_number} not found."}
        if row.ord_state in ("cancelled", "delivered"):
            return {"success": False, "error": f"Cannot update address for order {order_number} (status: {row.ord_state})."}
        row.shipping_addr = new_address
        db.commit()
        db.refresh(row)
        return {"success": True, "order": _map_client_order(row)}
