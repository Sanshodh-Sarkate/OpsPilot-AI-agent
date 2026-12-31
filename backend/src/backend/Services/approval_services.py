from pydoc import apropos
import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.Services import order_service, payment_service
from backend.core.context import current_org_id
from backend.core.logging import get_logger
from backend.db.base import utc_now

logger = get_logger(__name__)
from backend.db.models import AgentRun, ApprovalRequest, User
from backend.schemas.approval_schema import ApprovalActionResult, ApprovalResponse

# create the approval request   
def  create_approval_request(
    db  : Session ,
    agent_run_id: uuid.UUID,
    requested_by :  uuid.UUID,
    organization_id: str ,
    action_name : str ,
    action_payload : dict[str , Any],
) ->  ApprovalRequest: 
      approval   =  ApprovalRequest(
        agent_run_id =  agent_run_id,
        requested_by =  requested_by,
        organization_id = organization_id,
        action_name = action_name,
        action_payload =  action_payload,
        idempotency_key=f"{agent_run_id}:{action_name}:{uuid.uuid4()}",
      )

      db.add(approval)
      db.commit()
      db.refresh(approval)
      return approval 

# return the  all the approval list based  on  the filter also 
def list_approvals(
    db: Session,
    organization_id: str,
    status_filter: str | None = None,
) -> list[ApprovalRequest]:
    stmt = select(ApprovalRequest).where(
        ApprovalRequest.organization_id == organization_id
    )
    if status_filter:
        stmt = stmt.where(ApprovalRequest.status == status_filter)
    stmt = stmt.order_by(ApprovalRequest.created_at.desc())
    return list(db.scalars(stmt))      


def _execute_approved_action(
    action_name: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    if action_name == "cancel_order":
        return order_service.cancel_order(
            order_number=payload["order_number"],
            reason=payload["reason"],
        )
    if action_name == "update_order_address":
        return order_service.update_order_address(
            order_number=payload["order_number"],
            new_address=payload["new_address"],
        )   

    if action_name == "initiate_refund":
        return payment_service.initiate_refund(
            order_number=payload["order_number"],
            amount=float(payload["amount"]),
            reason=payload["reason"]
        )   
    return {"success": False, "error": f"Unsupported action: {action_name}"}
# used to find an approval request and check whether the current manager 
# is allowed to approve or reject it.

def _get_pending_approval_for_decision(
    db : Session , 
    approval_id : uuid.UUID , # 111
    approver: User) -> ApprovalRequest: # 222

   ## check  approval_id and org_id is valid or not                                ## 111
    approval =  db.scalar( select(ApprovalRequest).where(ApprovalRequest.id == approval_id,
    ApprovalRequest.organization_id == approver.organization_id)) # 222 org  333

    ## if not approval found  
    if not approval:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval request not found in your organization.",
        )

    #  check  if alredy  status is pending or alredy  send the approval requiest    
    if approval.status != "Pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Approval request already processed (status: {approval.status}).",
        )
   
#  make sure  admin  not approve its  own request   
    if approval.requested_by == approver.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot approve or reject your own request.",
        )
    return approval    


# approve request by the manager or admin   
def approve_request(
    db: Session,
    approval_id: uuid.UUID, ## 111
    approver: User, ## 222
    decision_note: str | None = None,
) -> ApprovalActionResult:
    # check data is valid or not  
    approval = _get_pending_approval_for_decision(db, approval_id, approver) # 111 , 222

    approval.approver_id = approver.id
    approval.decision_note = decision_note
    approval.decided_at = utc_now()

    org_token = current_org_id.set(approval.organization_id)
    try:
        exec_result = _execute_approved_action(
            approval.action_name,
            approval.action_payload,
        )
    finally:
        current_org_id.reset(org_token)
    logger.info("Approval %s action '%s' result: success=%s", approval.id, approval.action_name, exec_result.get("success"))
    approval.status = "Executed" if exec_result.get("success") else "Failed"

    agent_run = db.scalar(select(AgentRun).where(AgentRun.id == approval.agent_run_id))
    if agent_run:
        agent_run.status = "Completed" if exec_result.get("success") else "Failed"
        agent_run.completed_at = utc_now()

    db.commit()
    db.refresh(approval)
    logger.info("Approval %s updated to status=%s by user=%s", approval.id, approval.status, approver.id)
    return ApprovalActionResult(
        approval=ApprovalResponse.model_validate(approval),
        execution_result=exec_result,
    )


def reject_request(
    db: Session,
    approval_id: uuid.UUID,
    approver: User,
    decision_note: str | None = None,
) -> ApprovalActionResult:
    approval = _get_pending_approval_for_decision(db, approval_id, approver)

    approval.approver_id = approver.id
    approval.decision_note = decision_note
    approval.decided_at = utc_now()
    approval.status = "Rejected"

    agent_run = db.scalar(select(AgentRun).where(AgentRun.id == approval.agent_run_id))
    if agent_run:
        agent_run.status = "Completed"
        agent_run.completed_at = utc_now()

    db.commit()
    db.refresh(approval)
    logger.info("Approval %s rejected by user=%s", approval.id, approver.id)
    return ApprovalActionResult(
        approval=ApprovalResponse.model_validate(approval),
        execution_result={"rejected": True},
    )    