
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.llm_config import get_llm
from langgraph.graph import StateGraph, START, END
from agents.rag_agent import investigate_knowledge
from schemas.agent_state import CarHealthState
from agents.correlation import correlate_findings
from agents.root_cause import analyze_root_causes
from agents.recommendation import generate_recommendations
from agents.supervisor import supervisor_decision
from agents.incident_management import (
    generate_investigation_report,
    prepare_maintenance_ticket
)
from tools.database_tools import get_vehicle_maintenance_tickets
from tools.sensor_tools import investigate_sensors
from tools.database_tools import get_vehicle_service_history

llm = get_llm()
# NODE 1: Sensor Investigation Agent
def sensor_investigation_node(state: CarHealthState):

    print("\n--- Sensor Investigation Agent Running ---")

    result = investigate_sensors()

    return {
        "vehicle_id": result["vehicle_id"],
        "sensor_result": result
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

    print("\n--- Root Cause Analysis Agent Running ---")

    result = analyze_root_causes(
        state["sensor_result"],
        state["correlation_result"]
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

    decision = supervisor_decision(
        state["user_question"]
    )

    return {
        "supervisor_decision": decision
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

    else:
        return "general_response"

def general_response_node(state: CarHealthState):

    print("\n--- General Response Node Running ---")

    response = llm.invoke(state["user_question"])

    return {
        "final_response": response.content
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

    graph_builder.add_edge("general_response", END)

    return graph_builder.compile()
# TEST WORKFLOW
if __name__ == "__main__":

    app = build_graph()

    initial_state = {
    "user_question": "Show me the maintenance ticket status",
    "vehicle_id": "CAR001"
}
    result = app.invoke(initial_state)

    print("\n===== MULTI-AGENT WORKFLOW RESULT =====")

    print("\nSupervisor Decision:")
    print(result.get("supervisor_decision"))

    if "sensor_result" in result:
        print("\nSensor Findings:")
        print(result["sensor_result"])

    if "service_result" in result:
        print("\nPrevious Service History:")
        print(result["service_result"])

    if "correlation_result" in result:
        print("\nCorrelation Findings:")
        print(result["correlation_result"])

    if "root_cause_result" in result:
        print("\nPossible Root Causes:")
        print(result["root_cause_result"])

    if "knowledge_result" in result:
        print("\nRAG Knowledge Findings:")
        print(result["knowledge_result"])

    if "recommendation_result" in result:
        print("\nRecommended Actions:")
        print(result["recommendation_result"])

    if "investigation_report" in result:
        print("\nInvestigation Report:")
        print(result["investigation_report"])

    if "maintenance_ticket" in result:
        print("\nPrepared Maintenance Ticket:")
        print(result["maintenance_ticket"])

    if "final_response" in result:
        print("\nResponse:")
        print(result["final_response"])