from psycopg.rows import args_row
import json
from typing import Any

from langchain_core.messages import SystemMessage, ToolMessage, content
from langchain_groq import ChatGroq  ##LLM model

from backend.agent.prompts.prompts import SYSTEM_PROMPT  ## system prompts
from backend.agent.state import AgentState     ## Agent state
from backend.agent.tools.order_tools import ORDER_TOOLS  ## all tools
from backend.agent.tools.payment_tools import PAYMENT_TOOLS  ## all tools
from backend.core.config import settings  ## all envs \
from backend.core.logging import get_logger
from backend.agent.models.llm import  get_llm

logger = get_logger(__name__)


TOOLS_BY_NAME =  {t.name : t for t in (ORDER_TOOLS + PAYMENT_TOOLS)}

# agent Node 
def agent_node(state : AgentState) ->  dict[str , Any]:
    llm = get_llm()

    ## here we pass the  system prompt and  state to the llm groq  
    messages  = [SystemMessage(content =  SYSTEM_PROMPT) ,  *state["messages"]]
    response = llm.invoke(messages)
    logger.debug("LLM response received (tool_calls=%d)", len(getattr(response, "tool_calls", [])))

    return {
        "messages": [response],
        "iterations": state.get("iterations", 0) + 1,
    }


# Tool calling Node : It receives tool requests from the LLM, executes the corresponding tools,
#  and sends their results back to the agent.
def tools_node(state :  AgentState) ->  dict[str,Any]:
    last_messages =  state["messages"][-1]  ## get  last msg
    tool_messages :  list[ToolMessage] = []    ## store the and maintain  tools log 
    tool_logs: list[dict[str, Any]] = list(state.get("tool_logs", []))
    pending_approval = state.get("pending_approval")
    

    ## this call  each tool  
    for call in getattr(last_messages , "tool_calls" , []):
       tool_name =  call["name"]
       tool_args = call["args"]
       tool_fn = TOOLS_BY_NAME.get(tool_name)     
     
     ## if not tool  
       if not tool_fn:
            result = {"error": f"Unknown tool: {tool_name}"}
            status = "Failed"

       else:
          try:
            result  =  tool_fn.invoke(tool_args)
            logger.info("Tool %s executed successfully", tool_name)
            status =  "Completed"
          except Exception as exc:
                logger.error("Tool %s failed: %s", tool_name, exc)
                result = {"error": str(exc)}
                status = "Failed"  
        
       tool_logs.append(
            {
                "tool_name": tool_name,  # tool name
                "input": tool_args,  ## input argument we pass 
                "output": result if isinstance(result, dict) else {"result": result},  ## tool genrated ans
                "status": status,
            }
        )
        
        # check the dataType is  dict   if  not convert into dict and  check required_approval true 
       if isinstance(result, dict) and result.get("requires_approval") and result.get("action_name"):
            pending_approval = result
        
       tool_messages.append(
            ToolMessage(
                content=json.dumps(result),
                tool_call_id=call["id"],
                name=tool_name,
            )
        )
    return {
        "messages": tool_messages,
        "pending_approval": pending_approval,
        "tool_logs": tool_logs,
    }
 

def should_continue(state: AgentState) -> str:
    if state.get("iterations", 0) >= settings.MAX_AGENT_ITERATIONS:
        return "end"
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", None):
        return "tools"
    return "end" 