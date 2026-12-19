
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def generate_recommendations(sensor_result, root_cause_result, knowledge_result):

    recommendations = []

    sensors = sensor_result["sensor_readings"]

    # Safety recommendation
    if sensors["engine_temperature"] > 100:
        recommendations.append(
            "Stop driving when safe, switch off the engine, "
            "and allow it to cool."
        )

    # Coolant recommendation
    if sensors["coolant_level"] < 25:
        recommendations.append(
            "Ask a qualified technician to inspect coolant level, "
            "leakage, radiator, hoses and connections."
        )

    # Root cause recommendation
    for cause in root_cause_result["possible_causes"]:
        if "recurring" in cause["cause"].lower():
            recommendations.append(
                "Inspect the previous cooling system repair "
                "to determine whether the issue has returned."
            )

    # RAG knowledge recommendation
    if knowledge_result["knowledge"]:
        recommendations.append(
            "Refer to the retrieved cooling system maintenance guide "
            "during technician inspection."
        )

    recommendations.append(
        "Do not open the radiator cap while the engine is hot."
    )

    return {
        "vehicle_id": sensor_result["vehicle_id"],
        "recommendations": recommendations
    }


if __name__ == "__main__":

    from tools.sensor_tools import investigate_sensors
    from tools.database_tools import get_vehicle_service_history
    from agents.correlation import correlate_findings
    from agents.root_cause import analyze_root_causes
    from agents.rag_agent import investigate_knowledge

    sensor_result = investigate_sensors()

    service_result = get_vehicle_service_history(
        sensor_result["vehicle_id"]
    )

    correlation_result = correlate_findings(
        sensor_result,
        service_result
    )

    root_cause_result = analyze_root_causes(
        sensor_result,
        correlation_result
    )

    knowledge_result = investigate_knowledge(
        "What can cause engine overheating and low coolant?"
    )

    result = generate_recommendations(
        sensor_result,
        root_cause_result,
        knowledge_result
    )

    print("\n===== SOLUTION RECOMMENDATION AGENT =====")
    print("Vehicle ID:", result["vehicle_id"])

    for recommendation in result["recommendations"]:
        print("-", recommendation)
