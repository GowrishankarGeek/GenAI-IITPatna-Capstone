
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.llm_config import get_llm
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from agents.rag_agent import investigate_knowledge
from schemas.agent_state import CarHealthState
from agents.correlation import correlate_findings
from agents.root_cause import analyze_root_causes
from agents.recommendation import generate_recommendations
from agents.supervisor import (
    supervisor_decision,
    detect_vehicle_symptom
)
from agents.incident_management import (
    generate_investigation_report,
    prepare_maintenance_ticket
)
from agents.tool_agent import run_tool_agent
from tools.database_tools import get_vehicle_maintenance_tickets
from tools.sensor_tools import investigate_sensors
from tools.database_tools import get_vehicle_service_history

llm = get_llm()
# NODE 1: Sensor Investigation Agent
def sensor_investigation_node(state: CarHealthState):

    symptom = state.get("reported_symptom", "general")

    sensor_result = investigate_sensors(
        reported_symptom=symptom
    )

    return {
        "vehicle_id": sensor_result["vehicle_id"],
        "sensor_result": sensor_result
    }


# NODE 2: Service History Agent
def service_history_node(state: CarHealthState):

    print("\n--- Service History Agent Running ---")

    vehicle_id = state["vehicle_id"]

    result = get_vehicle_service_history(vehicle_id)

    return {
        "service_result": result
    }

# NODE 3: Correlation Agent
def correlation_node(state: CarHealthState):

    print("\n--- Correlation Agent Running ---")

    result = correlate_findings(
        state["sensor_result"],
        state["service_result"]
    )

    return {
        "correlation_result": result
    }


# NODE 4: Root Cause Analysis Agent
def root_cause_node(state: CarHealthState):

    result = analyze_root_causes(
        state["sensor_result"],
        state["correlation_result"],
        state.get("reported_symptom", "general")
    )

    return {
        "root_cause_result": result
    }

def rag_knowledge_node(state: CarHealthState):

    print("\n--- RAG Knowledge Agent Running ---")

    question = "What can cause engine overheating and low coolant?"

    result = investigate_knowledge(question)

    return {
        "knowledge_result": result
    }

def recommendation_node(state: CarHealthState):

    print("\n--- Recommendation Agent Running ---")

    result = generate_recommendations(
        state["sensor_result"],
        state["root_cause_result"],
        state["knowledge_result"]
    )

    return {
        "recommendation_result": result
    }

def incident_management_node(state: CarHealthState):

    print("\n--- Incident Management Agent Running ---")

    report = generate_investigation_report(
        state["sensor_result"],
        state["service_result"],
        state["root_cause_result"],
        state["recommendation_result"]
    )

    ticket = prepare_maintenance_ticket(
        state["sensor_result"],
        state["root_cause_result"]
    )

    return {
        "investigation_report": report,
        "maintenance_ticket": ticket
    }
def supervisor_node(state: CarHealthState):

    user_question = state["user_question"]

    decision = supervisor_decision(user_question)

    symptom = detect_vehicle_symptom(user_question)

    return {
        "supervisor_decision": decision,
        "reported_symptom": symptom
    }

def route_after_supervisor(state: CarHealthState):

    decision = state["supervisor_decision"]

    if decision == "full_investigation":
        return "sensor_investigation"

    elif decision == "service_history":
        return "service_history_only"

    elif decision == "knowledge_search":
        return "knowledge_search_only"

    elif decision == "ticket_lookup":
        return "ticket_lookup_only"

    elif decision == "tool_agent":
        return "tool_agent"

    else:
        return "general_response"
def general_response_node(state: CarHealthState):

    print("\n--- General Response Node Running ---")

    history = state.get("conversation_history", [])

    conversation = ""

    for message in history:
        conversation += f"\n{message['role']}: {message['content']}"

    prompt = f"""
    You are a Smart Car Maintenance Assistant.

    Previous Conversation:
    {conversation}

    Current User Question:
    {state['user_question']}

    If the user asks a follow-up question, use the previous
    conversation to understand the context.

    Answer clearly and simply.
    Do not invent sensor readings or mechanical diagnoses.
    """

    response = llm.invoke(prompt)

    updated_history = history + [
        {
            "role": "user",
            "content": state["user_question"]
        },
        {
            "role": "assistant",
            "content": response.content
        }
    ]

    return {
        "final_response": response.content,
        "conversation_history": updated_history
    }
def service_history_only_node(state: CarHealthState):

    print("\n--- Service History Agent Running ---")

    return service_history_node(state)


def knowledge_search_only_node(state: CarHealthState):

    print("\n--- RAG Knowledge Agent Running ---")

    question = state["user_question"]

    result = investigate_knowledge(question)

    return {
        "knowledge_result": result
    }
def ticket_lookup_node(state: CarHealthState):

    print("\n--- Ticket Lookup Tool Running ---")

    result = get_vehicle_maintenance_tickets(state["vehicle_id"])

    return {"ticket_lookup_result": result}

def tool_agent_node(state: CarHealthState):

    print("\n--- Tool Agent Node Running ---")

    user_question = state["user_question"]
    vehicle_id = state.get("vehicle_id", "CAR001")

    response = run_tool_agent(user_question, vehicle_id)

    return {
        "final_response": response
    }
# NODE 3: Correlation Agent


# BUILD LANGGRAPH WORKFLOW

def build_graph():

    graph_builder = StateGraph(CarHealthState)

    # Register all agent nodes

    graph_builder.add_node("supervisor", supervisor_node)

    graph_builder.add_node("sensor_investigation", sensor_investigation_node)

    graph_builder.add_node("service_history", service_history_node)

    graph_builder.add_node("correlation", correlation_node)

    graph_builder.add_node("root_cause", root_cause_node)

    graph_builder.add_node("rag_knowledge", rag_knowledge_node)

    graph_builder.add_node("recommendation", recommendation_node)

    graph_builder.add_node("incident_management", incident_management_node)

    graph_builder.add_node("general_response", general_response_node)

    graph_builder.add_node("ticket_lookup_only", ticket_lookup_node)

    graph_builder.add_node("tool_agent", tool_agent_node)
    # Nodes for individual requests

    graph_builder.add_node("service_history_only", service_history_only_node)

    graph_builder.add_node("knowledge_search_only", knowledge_search_only_node)

    # Start with Supervisor

    graph_builder.add_edge(START, "supervisor")

    # Conditional routing

    graph_builder.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "sensor_investigation": "sensor_investigation",
            "service_history_only": "service_history_only",
            "knowledge_search_only": "knowledge_search_only",
            "ticket_lookup_only": "ticket_lookup_only",
            "tool_agent": "tool_agent",
            "general_response": "general_response"
        }
    )

    # Full investigation workflow

    graph_builder.add_edge("sensor_investigation", "service_history")

    graph_builder.add_edge("service_history", "correlation")

    graph_builder.add_edge("correlation", "root_cause")

    graph_builder.add_edge("root_cause", "rag_knowledge")

    graph_builder.add_edge("rag_knowledge", "recommendation")

    graph_builder.add_edge("recommendation", "incident_management")

    graph_builder.add_edge("incident_management", END)

    
    # Individual request paths

    graph_builder.add_edge("service_history_only", END)

    graph_builder.add_edge("knowledge_search_only", END)

    graph_builder.add_edge("ticket_lookup_only", END)

    graph_builder.add_edge("tool_agent", END)

    graph_builder.add_edge("general_response", END)

    memory = MemorySaver()

    return graph_builder.compile(checkpointer=memory)
# TEST WORKFLOW
if __name__ == "__main__":

    app = build_graph()

    config = {
        "configurable": {
            "thread_id": "car001_conversation"
        }
    }

    # FIRST MESSAGE
    print("\n===== FIRST MESSAGE =====")

    first_state = {
        "user_question": "Investigate engine overheating for CAR001",
        "vehicle_id": "CAR001"
    }

    first_result = app.invoke(first_state, config=config)

    print("\nFirst Response:")
    print(first_result.get("investigation_report"))

    # SECOND MESSAGE
    print("\n===== SECOND MESSAGE =====")

    second_state = {
        "user_question": "Hello"
    }

    second_result = app.invoke(second_state, config=config)

    print("\nSecond Response:")
    print(second_result.get("final_response"))

    # CHECK MEMORY
    print("\n===== MEMORY CHECK =====")

    print("Previous vehicle ID:")
    print(second_result.get("vehicle_id"))

    print("\nPrevious sensor findings:")
    print(second_result.get("sensor_result"))