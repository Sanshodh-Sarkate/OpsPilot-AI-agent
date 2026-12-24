from langgraph.graph import add_messages
from typing  import Annotated , Any , TypedDict
from langchain_core.messages import BaseMessage

# Agent state 
class AgentState(TypedDict):
    messages : Annotated[list[BaseMessage] , add_messages]
    iterations: int
    pending_approval :  list[str , Any] | None 
    tool_logs  :  dict[list[str , Any]]

