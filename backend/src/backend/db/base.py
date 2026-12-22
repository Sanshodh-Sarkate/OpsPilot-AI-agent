import uuid
from  datetime  import  datetime , timezone

# This is the datetime column type
from sqlalchemy import  DateTime  

# this is  define the column type 
from sqlalchemy.dialects.postgresql  import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

## define datetime
def utc_now() -> datetime:
    return datetime.now(timezone.utc)

##define base class
class Base(DeclarativeBase):
    pass


# define  UUId 
class UUIDPrimaryKeyMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


# define for the created_at and updatedat 
class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )