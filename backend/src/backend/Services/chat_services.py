from sqlalchemy.engine.events import ConnectionEvents
import uuid

from fastapi import HTTPException, status
from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.Services import approval_services
from backend.agent.graph import opspilot_agent
from backend.core.context import current_org_id
from backend.core.logging import get_logger
from backend.db.base import utc_now

logger = get_logger(__name__)
from backend.db.models import AgentRun, Conversation, Message, ToolExecution, User
from backend.schemas.chat_schema import ChatTurnResponse, MessageResponse


# Create a new conversation session for the logged-in user
def create_conversation(db: Session , user : User , title : str) -> Conversation:
    conv = Conversation(user_id  = user.id , title  = title ,  status = "active")
    db.add(conv)
    db.commit()
    db.refresh(conv)
    # print(conv.title)
    return conv 

# List all conversations belonging to the logged-in user
def list_user_conversations(db:Session , user:User)->list[Conversation]:
    return  list(
        db.scalars(select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        )
    )

# Verify the conversation exists and belongs to the current user
def _get_owned_conversation(
    db: Session,
    conversation_id: uuid.UUID,
    user: User,
) -> Conversation:
    conv =  db.scalar(select(Conversation)
            .where(Conversation.id ==  conversation_id,
              Conversation.user_id == user.id),
              )
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )
    return conv


# Fetch all messages in a conversation in chronological order
def get_conversation_messages(
    db: Session,
    conversation_id: uuid.UUID,
    user: User,
) -> list[Message]:
    _get_owned_conversation(db, conversation_id, user)
    return list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
    )


# Save user message, run LangGraph agent, log tools, and create approval if needed
def  send_message(
    db : Session,
    conversation_id : uuid.UUID,
    user : User,
    content : str
) -> ChatTurnResponse:
   # Find the valid conv  
   conv = _get_owned_conversation(db  =  db  , conversation_id=conversation_id , user = user)
  
   # Load the previous messages so  agnet know the privious Context  
   prior_rows =  list(db.scalars(select(Message)
                 .where(Message.conversation_id == conv.id)
                 .order_by(Message.created_at.asc())
                 ))


   history = [
    HumanMessage(content=m.content) if m.sender_type == 'User' else HumanMessage(content=m.content)
    for m in  prior_rows
  ]

   # update the latast content beacuse it's only fetch the old content 
   history.append(HumanMessage(content=content))

   # Save incoming user message and start an AgentRun record
   user_msg =  Message(conversation_id = conv.id , sender_type= "User" , content = content)
   db.add(user_msg)

   ## TODO: expore
   agent_run = AgentRun(conversation_id=conv.id, status="Running", input=content)
   db.add(agent_run)
   db.flush()

    # Execute the LangGraph agent workflow scoped to the user's organization
   org_token = current_org_id.set(user.organization_id)
   try:
        res = opspilot_agent.invoke(
            {
                "messages": history,
                "iterations": 0,
                "pending_approval": None,
                "tool_logs": [],
            }
        )
   except Exception as exc:
        logger.exception("Agent run %s failed: %s", agent_run.id, exc)
        agent_run.status = "Failed"
        agent_run.output = str(exc)
        agent_run.completed_at = utc_now()
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent execution failed: {exc}",
        )
   finally:
        current_org_id.reset(org_token)

    # Save every tool call made by the agent into tool_executions
   tool_logs = res.get("tool_logs", [])
   for log in tool_logs:
        db.add(
            ToolExecution(
                agent_run_id=agent_run.id,
                tool_name=log["tool_name"],
                input=log["input"],
                output=log["output"],
                status=log["status"],
                completed_at=utc_now(),
            )
        )

    # If a write-prep tool triggered HITL, save a Pending approval and pause the run
   assistant_text = res["messages"][-1].content
   pending = res.get("pending_approval")
   approval_id = None

   if pending and pending.get("requires_approval"):
        approval = approval_services.create_approval_request(
            db=db,
            agent_run_id=agent_run.id,
            requested_by=user.id,
            organization_id=user.organization_id,
            action_name=pending["action_name"],
            action_payload=pending["action_payload"],
        )
        approval_id = approval.id
        agent_run.status = "Waiting_Approval"
   else:
        agent_run.status = "Completed"
        agent_run.completed_at = utc_now()

   agent_run.output = assistant_text

    # Save the assistant's reply message
   assistant_msg = Message(
        conversation_id=conv.id,
        sender_type="Assistant",
        content=assistant_text,
    )
   db.add(assistant_msg)
   db.commit()
   db.refresh(user_msg)
   db.refresh(assistant_msg)
   logger.info("Agent run %s finished with status=%s (tools=%d)", agent_run.id, agent_run.status, len(tool_logs))

   return ChatTurnResponse(
        conversation_id=conv.id,
        agent_run_id=agent_run.id,
        agent_status=agent_run.status,
        user_message=MessageResponse.model_validate(user_msg),
        assistant_message=MessageResponse.model_validate(assistant_msg),
        approval_id=approval_id,
        tool_calls=tool_logs,
    )

  

