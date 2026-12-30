import uuid  
from datetime import datetime
from typing  import  Any  

from pydantic import  BaseModel , ConfigDict ,  Field

# Request body sent by Admin to connect their company database
class DatabaseIntegrationCreateRequest(BaseModel):
    database_url: str = Field(min_length=10, max_length=1000)
    preferred_table: str | None = Field(default=None, max_length=100)



# Masked response returned to Admin (never exposes encrypted_connection_url)
class IntegrationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: str
    connector_type: str
    table_name: str
    field_mapping: dict[str, Any]
    discovered_schema: dict[str, Any]
    payment_table_name: str | None = None
    payment_field_mapping: dict[str, Any] = {}
    is_active: bool
    created_at: datetime    