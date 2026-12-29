import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


# Request body to start a new chat session
class ConversationCreateRequest(BaseModel):
    title: str = Field(default="New Conversation", min_length=1, max_length=255)


# Response returned for a conversation record
class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    status: str
    created_at: datetime
    updated_at: datetime


# Request body when a user sends a chat message
class MessageCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


# Response returned for a single saved message
class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    sender_type: str
    content: str
    created_at: datetime


# Full response for one chat turn (agent run + messages + approval info)
class ChatTurnResponse(BaseModel):
    conversation_id: uuid.UUID
    agent_run_id: uuid.UUID
    agent_status: str
    user_message: MessageResponse
    assistant_message: MessageResponse
    approval_id: uuid.UUID | None = None
    tool_calls: list[dict[str, Any]] = []