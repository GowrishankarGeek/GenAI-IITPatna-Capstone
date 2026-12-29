from typing import TypedDict, List, Dict, Any, Optional


class CarHealthState(TypedDict, total=False):

    # User information
    user_question: str
    vehicle_id: str
    supervisor_decision: str

    ticket_lookup_result: Dict[str, Any]

    conversation_history: list

    reported_symptom: str
    affected_system: str
    # Sensor investigation
    sensor_result: Dict[str, Any]

    # Previous service records
    service_result: Dict[str, Any]

    # Correlation findings
    correlation_result: Dict[str, Any]

    # Root cause analysis
    root_cause_result: Dict[str, Any]

    # RAG knowledge
    knowledge_result: Dict[str, Any]

    # Recommendations
    recommendation_result: Dict[str, Any]

    # Final investigation report
    investigation_report: str

    # Maintenance ticket
    maintenance_ticket: Dict[str, Any]

    # Human approval
    human_approval: Optional[bool]

    # Final response
    final_response: str

    # Supervisor guidance
    likely_causes: List[str]
    sensor_keys: List[str]
    suggested_checks: List[str]
    urgency: str
    rag_query: str
    supervisor_reason: str
if __name__ == "__main__":

    state: CarHealthState = {
        "user_question": "Why is my car engine overheating?",
        "vehicle_id": "CAR001",
        "sensor_result": {
            "engine_temperature": 105,
            "coolant_level": 15
        }
    }

    print("\n===== CAR HEALTH SHARED STATE =====")

    for key, value in state.items():
        print(f"{key}: {value}")