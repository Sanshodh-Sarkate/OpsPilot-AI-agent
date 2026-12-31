from decimal import Decimal

from sqlalchemy import select

from backend.db.models import Payment
from backend.db.session import SessionLocal


# Seed sample payment records for local and ERP test orders
def seed_payments() -> None:
    db = SessionLocal()
    try:
        sample_payments = [
            {
                "order_number": "4821",
                "transaction_ref": "TXN-4821-001",
                "amount": Decimal("149.99"),
                "status": "paid",
                "refund_status": "none",
            },
            {
                "order_number": "4822",
                "transaction_ref": "TXN-4822-001",
                "amount": Decimal("89.50"),
                "status": "paid",
                "refund_status": "none",
            },
            {
                "order_number": "ERP-771",
                "transaction_ref": "TXN-ERP-771",
                "amount": Decimal("1299.00"),
                "status": "paid",
                "refund_status": "none",
            },
            {
                "order_number": "ERP-772",
                "transaction_ref": "TXN-ERP-772",
                "amount": Decimal("649.50"),
                "status": "paid",
                "refund_status": "none",
            },
        ]

        for item in sample_payments:
            exists = db.scalar(select(Payment).where(Payment.order_number == item["order_number"]))
            if not exists:
                db.add(Payment(**item))

        db.commit()
        print("Sample payments seeded successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_payments()