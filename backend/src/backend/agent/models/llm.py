from langchain_groq  import  ChatGroq

from backend.agent.tools.order_tools import ORDER_TOOLS
from backend.agent.tools.payment_tools import PAYMENT_TOOLS
from backend.core.config import settings

ALL_TOOLS  =  ORDER_TOOLS  +  PAYMENT_TOOLS

def get_llm():
    return  ChatGroq(
        api_key =  settings.GROQ_API_KEY,
        temperature=0,
        model_name= settings.LLM_MODEL,
        timeout=settings.TOOL_TIMEOUT_SECONDS

    ).bind_tools(ALL_TOOLS)