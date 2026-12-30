import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.Services import approval_services
from backend.core.security import UserRole
from backend.db.models import User
from backend.db.session import get_db
from backend.routes.deps import require_roles
from backend.schemas.approval_schema import (
    ApprovalActionResult,
    ApprovalDecisionRequest,
    ApprovalResponse,
)

router = APIRouter(prefix="/api/v1/approvals", tags=["Approvals"])

## return all the approvals
@router.get("", response_model=list[ApprovalResponse])
def list_approvals(
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.MANAGER, UserRole.ADMIN)),
) -> list[ApprovalResponse]:
    rows = approval_services.list_approvals(
        db=db,
        organization_id=current_user.organization_id,
        status_filter=status_filter,
    )
    print("data" , rows)
    return [ApprovalResponse.model_validate(r) for r in rows]


# Approve the  request by required roles 
@router.post("/{approval_id}/approve", response_model=ApprovalActionResult)
def approve_action(
    approval_id: uuid.UUID,
    payload: ApprovalDecisionRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.MANAGER, UserRole.ADMIN)),
) -> ApprovalActionResult:
    result =  approval_services.approve_request(
        db=db,
        approval_id=approval_id,   #111
        approver=current_user, #222
        decision_note=payload.decision_note if payload else None,
    )
    print("final result" , result)
    
    return result 


# reject request   
@router.post("/{approval_id}/reject", response_model=ApprovalActionResult)
def reject_action(
    approval_id: uuid.UUID,
    payload: ApprovalDecisionRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.MANAGER, UserRole.ADMIN)),
) -> ApprovalActionResult:
    result  = approval_services.reject_request(
        db=db,
        approval_id=approval_id,
        approver=current_user,
        decision_note=payload.decision_note if payload else None,
    )
    print("rejected result" , result)

    return  result