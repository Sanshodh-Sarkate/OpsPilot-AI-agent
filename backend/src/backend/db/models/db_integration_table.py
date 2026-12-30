from typing import Any

from sqlalchemy import Boolean, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


# Stores encrypted external database credentials and auto-discovered schema per company
class Integration(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "integrations"

    organization_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    connector_type: Mapped[str] = mapped_column(String(50), default="postgresql", nullable=False)
    encrypted_connection_url: Mapped[str] = mapped_column(Text, nullable=False)
    table_name: Mapped[str] = mapped_column(String(100), nullable=False)
    field_mapping: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    payment_table_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    payment_field_mapping: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    discovered_schema: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)