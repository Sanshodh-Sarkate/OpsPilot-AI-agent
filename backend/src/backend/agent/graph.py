from langgraph.graph import END, StateGraph

from backend.agent.nodes import agent_node, should_continue, tools_node
from backend.agent.state import AgentState


def build_agent_graph():
    workflow = StateGraph(AgentState)  ## create the state  
    print("workflow graph" , workflow)

# create the agent and tool  node 
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tools_node)
 
#  set the entry poinyt  agent 
    workflow.set_entry_point("agent")

    # agent call  tool  but no more tool to call then shoulf_continue run if no then call direct end 
    # other wised call tool node and in the final tool send the result to the agent node back  
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "end": END,
        },
    )
    workflow.add_edge("tools", "agent")

    return workflow.compile()


opspilot_agent = build_agent_graph()