

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from langgraph.graph import StateGraph, START, END
from schemas.agent_state import CarHealthState
from config.llm_config import get_llm

# Step 1: Initialize the LLM
llm = get_llm()


# Step 2: Create the LLM node
def llm_response_node(state: CarHealthState):

    question = state["user_question"]

    response = llm.invoke(question)

    return {
        "final_response": response.content
    }


# Step 3: Build the LangGraph
def build_graph():

    graph_builder = StateGraph(CarHealthState)

    # Add node
    graph_builder.add_node(
        "llm_response",
        llm_response_node
    )

    # Connect START to LLM node
    graph_builder.add_edge(
        START,
        "llm_response"
    )

    # Connect LLM node to END
    graph_builder.add_edge(
        "llm_response",
        END
    )

    # Compile graph
    graph = graph_builder.compile()

    return graph


# Step 4: Test the workflow
if __name__ == "__main__":

    car_health_graph = build_graph()

    initial_state = {
        "user_question": "Why can low coolant cause engine overheating?"
    }

    result = car_health_graph.invoke(initial_state)

    print("\n===== LANGGRAPH WORKFLOW RESULT =====")
    print(result["final_response"])
