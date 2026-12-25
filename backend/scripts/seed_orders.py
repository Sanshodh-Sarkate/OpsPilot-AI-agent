from decimal import Decimal

from sqlalchemy import select

from backend.db.models import ClientSalesOrder
from backend.db.session import SessionLocal


def seed_orders() -> None:
    db = SessionLocal()
    try:
        sample_orders = [
            {
                "ord_ref": "4821",
                "cust_ref": "101",
                "buyer_name": "Rahul Sharma",
                "buyer_email": "rahul@example.com",
                "ord_state": "delivered",
                "grand_total": Decimal("149.99"),
                "delivered_days_ago": 5,
                "shipping_addr": "221B MG Road, Bengaluru",
            },
            {
                "ord_ref": "4822",
                "cust_ref": "101",
                "buyer_name": "Rahul Sharma",
                "buyer_email": "rahul@example.com",
                "ord_state": "confirmed",
                "grand_total": Decimal("89.50"),
                "delivered_days_ago": None,
                "shipping_addr": "221B MG Road, Bengaluru",
            },
            {
                "ord_ref": "4823",
                "cust_ref": "102",
                "buyer_name": "Ananya Verma",
                "buyer_email": "ananya@example.com",
                "ord_state": "confirmed",
                "grand_total": Decimal("299.00"),
                "delivered_days_ago": None,
                "shipping_addr": "45 Linking Road, Mumbai",
            },
        ]

        for item in sample_orders:
            exists = db.scalar(
                select(ClientSalesOrder).where(ClientSalesOrder.ord_ref == item["ord_ref"])
            )
            if not exists:
                db.add(ClientSalesOrder(**item))

        db.commit()
        print("Sample orders seeded into client_sales_orders!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_orders()