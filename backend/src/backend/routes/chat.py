import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.Services import chat_services
from backend.core.rate_limit import enforce_rate_limit
from backend.db.models import User
from backend.db.session import get_db
from backend.routes.deps import get_current_user
from backend.schemas.chat_schema import (
    ChatTurnResponse,
    ConversationCreateRequest,
    ConversationResponse,
    MessageCreateRequest,
    MessageResponse,
)

router = APIRouter(prefix="/api/v1/conversations", tags=["Chat"])

# Start a new conversation session for the logged-in user
@router.post("" , response_model=ConversationResponse ,  status_code=status.HTTP_201_CREATED)
def create_conversation(payload : ConversationCreateRequest , db : Session =  Depends(get_db) , current_user : User =  Depends(get_current_user)) ->  ConversationResponse:
    conv  =  chat_services.create_conversation(db=db , user=current_user,title=payload.title)
    return  ConversationResponse.model_validate(conv)


# get all  conversation based on the  logged in user  
@router.get("" , response_model=list[ConversationResponse])
def list_conversations(
    db: Session = Depends(get_db),
    current_user : User =  Depends(get_current_user)
) -> list[ConversationResponse]:
     rows  = chat_services.list_user_conversations(db  =  db  , user =  current_user)
    #  print(rows )
     return [ConversationResponse.model_validate(r) for r in rows]


# Get message history for a specific conversation
@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
def get_messages(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[MessageResponse]:
    rows = chat_services.get_conversation_messages(
        db=db,
        conversation_id=conversation_id,
        user=current_user,
    )
    return [MessageResponse.model_validate(r) for r in rows]



# Send a message to the OpsPilot AI agent and get its response
@router.post("/{conversation_id}/messages", response_model=ChatTurnResponse)
def send_message(
    conversation_id: uuid.UUID,
    payload: MessageCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatTurnResponse:
    enforce_rate_limit(str(current_user.id), max_requests=20, window_seconds=60)
    return chat_services.send_message(
        db=db,
        conversation_id=conversation_id,
        user=current_user,
        content=payload.content,
    )    