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
from agents.root_cause import analyze_root_causes, synthesize_root_causes
from agents.recommendation import generate_recommendations, synthesize_recommendations
from agents.supervisor import (
    supervisor_decision_details,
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


def append_assistant_history(state: CarHealthState, content: str):
    """Append an assistant turn and preserve at most 20 recent messages."""

    history = list(state.get("conversation_history", []))[-20:]
    history.append({
        "role": "assistant",
        "content": content
    })
    return history[-20:]


# NODE 1: Sensor Investigation Agent
def sensor_investigation_node(state: CarHealthState):

    symptom = state.get("reported_symptom", "general")
    affected_system = state.get("affected_system", "unknown")
    vehicle_id = state.get("vehicle_id", "CAR001")

    sensor_result = investigate_sensors(
        reported_symptom=symptom,
        vehicle_id=vehicle_id,
        affected_system=affected_system,
        sensor_keys=state.get("sensor_keys", [])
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
        state["service_result"],
        state.get("affected_system", "unknown")
    )

    return {
        "correlation_result": result
    }


# NODE 4: Root Cause Analysis Agent
def root_cause_node(state: CarHealthState):

    supervisor_guidance = {
        "likely_causes": state.get("likely_causes", []),
        "sensor_keys": state.get("sensor_keys", []),
        "suggested_checks": state.get("suggested_checks", []),
        "urgency": state.get("urgency", "medium"),
        "affected_system": state.get("affected_system", "unknown"),
        "reason": state.get("supervisor_reason", ""),
    }

    result = synthesize_root_causes(
        state["sensor_result"],
        state["service_result"],
        state["correlation_result"],
        state["knowledge_result"],
        supervisor_guidance,
        state["user_question"]
    )

    return {
        "root_cause_result": result
    }

def rag_knowledge_node(state: CarHealthState):

    print("\n--- RAG Knowledge Agent Running ---")

    symptom = state.get("reported_symptom", "general")
    affected_system = state.get("affected_system", "unknown")
    symptom_queries = {
        "oil_warning": "oil pressure warning oil leakage lubrication causes maintenance",
        "battery_warning": "battery warning low voltage charging system causes maintenance",
        "overheating": "engine overheating low coolant cooling system causes maintenance",
        "brake_warning": "brake warning brake fluid braking system causes maintenance",
        "tire_warning": "tire pressure warning tire damage causes maintenance",
        "check_engine_warning": "check engine warning diagnostic causes maintenance",
    }

    supervisor_query = state.get("rag_query")

    if supervisor_query:
        question = supervisor_query
    elif symptom in symptom_queries:
        question = symptom_queries[symptom]
    elif affected_system not in {"unknown", "general"}:
        question = f"{state['user_question']} vehicle {affected_system.replace('_', ' ')} diagnosis maintenance"
    else:
        question = state["user_question"]

    result = investigate_knowledge(question)

    return {
        "knowledge_result": result
    }

def recommendation_node(state: CarHealthState):

    print("\n--- Recommendation Agent Running ---")

    supervisor_guidance = {
        "likely_causes": state.get("likely_causes", []),
        "sensor_keys": state.get("sensor_keys", []),
        "suggested_checks": state.get("suggested_checks", []),
        "urgency": state.get("urgency", "medium"),
        "affected_system": state.get("affected_system", "unknown"),
    }

    result = synthesize_recommendations(
        state["user_question"],
        state["sensor_result"],
        state["service_result"],
        state["correlation_result"],
        state["root_cause_result"],
        state["knowledge_result"],
        supervisor_guidance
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
        "maintenance_ticket": ticket,
        "final_response": report,
        "conversation_history": append_assistant_history(state, report)
    }
def supervisor_node(state: CarHealthState):

    user_question = state["user_question"]

    history = list(state.get("conversation_history", []))[-20:]
    history.append({
        "role": "user",
        "content": user_question
    })

    classification = supervisor_decision_details(user_question, history)

    return {
        "supervisor_decision": classification["action"],
        "reported_symptom": classification["symptom"],
        "affected_system": classification["affected_system"],
        "likely_causes": classification["likely_causes"],
        "sensor_keys": classification["sensor_keys"],
        "suggested_checks": classification["suggested_checks"],
        "urgency": classification["urgency"],
        "rag_query": classification["rag_query"],
        "supervisor_reason": classification["reason"],
        "conversation_history": history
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

    history = list(state.get("conversation_history", []))[-20:]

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
    If the question asks what to do next, explain the existing report's
    safest next steps and do not repeat a full investigation report.
    Do not invent sensor readings or add causes not present in the context.
    """

    response = llm.invoke(prompt)

    updated_history = append_assistant_history(state, response.content)

    return {
        "final_response": response.content,
        "conversation_history": updated_history
    }
def service_history_only_node(state: CarHealthState):

    print("\n--- Service History Agent Running ---")

    result = service_history_node(state)
    records = result["service_result"].get("service_history", [])

    if records:
        lines = ["Previous service history:"]
        for record in records:
            lines.append(
                f"- {record['service_date']}: {record['issue']} - {record['action_taken']}"
            )
        response = "\n".join(lines)
    else:
        response = "No previous service history was found for this vehicle."

    return {
        "service_result": result["service_result"],
        "final_response": response,
        "conversation_history": append_assistant_history(state, response)
    }


def knowledge_search_only_node(state: CarHealthState):

    print("\n--- RAG Knowledge Agent Running ---")

    question = state["user_question"]
    result = investigate_knowledge(question)

    knowledge_items = result.get("knowledge", [])
    if knowledge_items:
        lines = ["Relevant maintenance knowledge:"]
        for item in knowledge_items:
            lines.append(f"- {item['content']} (Source: {item['source']})")
        response = "\n".join(lines)
    else:
        response = "No matching maintenance knowledge was found."

    return {
        "knowledge_result": result,
        "final_response": response,
        "conversation_history": append_assistant_history(state, response)
    }


def ticket_lookup_node(state: CarHealthState):

    print("\n--- Ticket Lookup Tool Running ---")

    result = get_vehicle_maintenance_tickets(state["vehicle_id"])

    if result["tickets"]:
        lines = ["Maintenance tickets:"]
        for ticket in result["tickets"]:
            lines.append(
                f"- Ticket {ticket['ticket_id']}: {ticket['issue']} ({ticket['status']})"
            )
        response = "\n".join(lines)
    else:
        response = "No maintenance tickets were found for this vehicle."

    return {
        "ticket_lookup_result": result,
        "final_response": response,
        "conversation_history": append_assistant_history(state, response)
    }


def tool_agent_node(state: CarHealthState):

    print("\n--- Tool Agent Node Running ---")

    user_question = state["user_question"]
    vehicle_id = state.get("vehicle_id", "CAR001")

    response = run_tool_agent(user_question, vehicle_id)

    return {
        "final_response": response,
        "conversation_history": append_assistant_history(state, response)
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

    graph_builder.add_edge("correlation", "rag_knowledge")

    graph_builder.add_edge("rag_knowledge", "root_cause")

    graph_builder.add_edge("root_cause", "recommendation")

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