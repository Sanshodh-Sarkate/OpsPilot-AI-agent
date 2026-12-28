import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


## this  check when manager or admin aprove and reject request  
class ApprovalDecisionRequest(BaseModel):
    decision_note: str | None = Field(default=None, max_length=500)


##  
class ApprovalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_run_id: uuid.UUID
    requested_by: uuid.UUID
    approver_id: uuid.UUID | None
    organization_id: str
    action_name: str
    action_payload: dict[str, Any]
    status: str
    decision_note: str | None
    decided_at: datetime | None
    created_at: datetime

## Return both the updated approval information and the actual 
# execution result after the manager approves or rejects a request.
class ApprovalActionResult(BaseModel):
    approval: ApprovalResponse
    execution_result: dict[str, Any] | None = None