import sys
import json
from pathlib import Path

from config.llm_config import get_llm

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def generate_recommendations(sensor_result, root_cause_result, knowledge_result):

    recommendations = []
    sensors = sensor_result["sensor_readings"]
    symptom = sensor_result.get("reported_symptom", "general")
    affected_system = sensor_result.get("affected_system", "unknown")

    if symptom == "oil_warning":
        recommendations.append(
            "Stop the engine safely and check for visible oil leaks or oil-level loss."
        )
        if sensors.get("oil_pressure", 100) < 20:
            recommendations.append(
                "Do not continue driving with low oil pressure; have the lubrication system inspected immediately."
            )
        else:
            recommendations.append(
                "The available oil-pressure reading does not confirm low pressure, "
                "so the warning should be checked for a sensor, leak, or electrical fault."
            )

    elif symptom == "battery_warning":
        recommendations.append(
            "Avoid repeated starting attempts and inspect the battery, terminals, alternator, and charging system."
        )

    elif symptom == "brake_warning":
        recommendations.append(
            "Stop in a safe place and have the brake system inspected before driving; "
            "do not ignore brake-fluid or pressure warnings."
        )

    elif symptom == "tire_warning":
        recommendations.append(
            "Inspect tire pressure and visible tire damage when the vehicle is parked safely."
        )

    elif symptom == "check_engine_warning":
        recommendations.append(
            "Use a technician's diagnostic scan tool to read stored fault codes and inspect the affected system."
        )

    else:
        if affected_system == "air_conditioning":
            recommendations.append(
                "Stop using the AC and have the compressor, belt, blower motor, fan, and refrigerant-pressure system inspected."
            )
        elif affected_system == "cooling" or symptom == "overheating":
            if sensors.get("engine_temperature", 0) > 100:
                recommendations.append(
                    "Stop driving when safe, switch off the engine, and allow it to cool."
                )
            if sensors.get("coolant_level", 100) < 25:
                recommendations.append(
                    "Ask a qualified technician to inspect coolant level, leakage, radiator, hoses, and connections."
                )
        elif affected_system not in {"unknown", "general"}:
            recommendations.append(
                f"Have a technician inspect the {affected_system.replace('_', ' ')} system and use system-specific diagnostic readings."
            )
        else:
            recommendations.append(
                "Additional details or system-specific sensor readings are needed before identifying the cause."
            )

    for cause in root_cause_result["possible_causes"]:
        if "recurring" in cause["cause"].lower():
            recommendations.append(
                "Inspect the previous repair to determine whether the same issue has returned."
            )

    if knowledge_result.get("knowledge"):
        recommendations.append(
            "Refer to the retrieved maintenance guide during technician inspection."
        )

    recommendations.append(
        "Do not continue driving if the dashboard warning indicates an unsafe condition."
    )

    return {
        "vehicle_id": sensor_result["vehicle_id"],
        "recommendations": recommendations
    }


def synthesize_recommendations(
    user_question,
    sensor_result,
    service_result,
    correlation_result,
    root_cause_result,
    knowledge_result,
    supervisor_guidance
):

    prompt = f"""
You are the final car maintenance recommendation agent.
Combine the evidence and give safe, practical, concise recommendations.
Do not claim that a cause is confirmed unless the evidence explicitly supports it.
Never invent sensor readings or ticket IDs.

User question:
{user_question}

Supervisor guidance:
{json.dumps(supervisor_guidance, ensure_ascii=False)}

Sensor evidence:
{json.dumps(sensor_result, ensure_ascii=False)}

Service history:
{json.dumps(service_result, ensure_ascii=False)}

Correlation:
{json.dumps(correlation_result, ensure_ascii=False)}

Root-cause analysis:
{json.dumps(root_cause_result, ensure_ascii=False)}

Retrieved knowledge:
{json.dumps(knowledge_result, ensure_ascii=False)}

Return only valid JSON:
{{"recommendations":["..."],"urgency":"low|medium|high|safety_critical","summary":"...","stop_driving":true|false,"technician_checks":["..."]}}
"""

    try:
        response = get_llm().invoke(prompt)
        content = response.content.strip()
        if content.startswith("```"):
            content = content.strip("`").strip()
            if content.startswith("json"):
                content = content[4:].strip()

        result = json.loads(content)
        recommendations = result.get("recommendations", [])
        if not isinstance(recommendations, list):
            recommendations = []

        return {
            "vehicle_id": sensor_result["vehicle_id"],
            "recommendations": recommendations,
            "urgency": result.get("urgency", root_cause_result.get("urgency", "medium")),
            "summary": result.get("summary", ""),
            "stop_driving": bool(result.get("stop_driving", False)),
            "technician_checks": result.get("technician_checks", []),
        }

    except Exception:
        return {
            "vehicle_id": sensor_result["vehicle_id"],
            "recommendations": [
                "Have a qualified technician inspect the affected system using diagnostic readings.",
                "Do not continue driving if the condition creates a safety risk.",
            ],
            "urgency": root_cause_result.get("urgency", "medium"),
            "summary": "The automated recommendation synthesis could not be completed.",
            "stop_driving": False,
            "technician_checks": supervisor_guidance.get("suggested_checks", []),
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
