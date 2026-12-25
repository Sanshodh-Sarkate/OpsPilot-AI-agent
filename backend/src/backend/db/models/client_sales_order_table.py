from decimal import Decimal

from sqlalchemy import Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ClientSalesOrder(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Simulates a third-party company's order table with different names."""

    __tablename__ = "client_sales_orders"

    ord_ref: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    cust_ref: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    buyer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    buyer_email: Mapped[str] = mapped_column(String(255), nullable=False)
    ord_state: Mapped[str] = mapped_column(String(40), default="confirmed", nullable=False)
    grand_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    delivered_days_ago: Mapped[int | None] = mapped_column(Integer, nullable=True)
    shipping_addr: Mapped[str] = mapped_column(Text, nullable=False)
    cancel_note: Mapped[str | None] = mapped_column(Text, nullable=True)