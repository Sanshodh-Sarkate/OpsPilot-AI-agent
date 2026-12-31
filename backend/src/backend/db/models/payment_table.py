from decimal import Decimal

from sqlalchemy import CheckConstraint, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


# Stores payment and refund transaction details linked by order_number
class Payment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("status IN ('paid', 'pending', 'failed')", name="ck_payments_status"),
        CheckConstraint("refund_status IN ('none', 'completed')", name="ck_payments_refund_status"),
    )

    order_number: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    transaction_ref: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="paid", nullable=False)
    refund_status: Mapped[str] = mapped_column(String(40), default="none", nullable=False)
    refunded_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    refund_reason: Mapped[str | None] = mapped_column(Text, nullable=True)