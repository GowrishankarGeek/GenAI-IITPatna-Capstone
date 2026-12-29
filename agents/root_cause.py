import sys
import json
from pathlib import Path

from config.llm_config import get_llm

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def analyze_root_causes(
    sensor_result,
    correlation_result,
    reported_symptom="general",
    affected_system="unknown",
    user_question=""
):

    anomalies = sensor_result.get("anomalies", [])

    correlated_findings = correlation_result.get(
        "correlated_findings", []
    )

    sensors = sensor_result.get("sensor_readings", {})

    possible_causes = []

    symptom = (reported_symptom or "general").lower()

    high_temperature = any(
        "temperature" in item.lower()
        for item in anomalies
    )

    low_coolant = any(
        "coolant" in item.lower()
        for item in anomalies
    )

    low_oil_pressure = any(
        "oil pressure" in item.lower()
        for item in anomalies
    )

    recurring_overheating = any(
        "recurring engine overheating" in item.lower()
        for item in correlated_findings
    )

    # Oil warning investigation
    if symptom == "oil_warning":

        oil_pressure = sensors.get("oil_pressure")

        if low_oil_pressure:

            possible_causes.append({
                "cause": "Possible low engine oil pressure",
                "reason": (
                    "The simulated sensor data indicates "
                    "oil pressure below the configured "
                    "demo threshold. A technician must "
                    "confirm the actual condition."
                )
            })

        elif oil_pressure is not None:

            possible_causes.append({
                "cause": "Oil warning cause not confirmed",
                "reason": (
                    f"The available simulated oil pressure "
                    f"reading is {oil_pressure}. The current "
                    "demo rule does not flag it as low. "
                    "However, this does not rule out a real "
                    "oil pressure or lubrication problem."
                )
            })

        else:

            possible_causes.append({
                "cause": "Oil pressure data unavailable",
                "reason": (
                    "The system cannot assess oil pressure "
                    "because sensor data is missing."
                )
            })

    # Battery warning investigation
    elif symptom == "battery_warning":

        battery_voltage = sensors.get("battery_voltage")

        battery_anomaly = any(
            "battery" in item.lower()
            for item in anomalies
        )

        if battery_anomaly:

            possible_causes.append({
                "cause": "Possible battery or charging issue",
                "reason": (
                    "The simulated battery reading triggered "
                    "the configured demo anomaly rule."
                )
            })

        else:

            possible_causes.append({
                "cause": "Battery warning cause not confirmed",
                "reason": (
                    f"Available simulated battery voltage is "
                    f"{battery_voltage}. The demo rule does not "
                    "flag it as low. Further inspection is needed."
                )
            })

    # Overheating investigation
    elif symptom == "overheating":

        if high_temperature and low_coolant:

            possible_causes.append({
                "cause": "Cooling system problem",
                "reason": (
                    "High engine temperature and low coolant "
                    "were detected together."
                )
            })

        if recurring_overheating:

            possible_causes.append({
                "cause": "Possible recurring cooling system issue",
                "reason": (
                    "Previous service history contains an "
                    "engine overheating complaint."
                )
            })

    # Brake warning investigation
    elif symptom == "brake_warning":

        possible_causes.append({
            "cause": "Brake system warning requires inspection",
            "reason": (
                "The dashboard warning is not confirmed by a specific brake sensor "
                "reading in the available demo data. A brake-fluid, pad, sensor, "
                "or pressure issue must be checked by a technician."
            )
        })

    # Tire warning investigation
    elif symptom == "tire_warning":

        possible_causes.append({
            "cause": "Tire pressure or tire-condition issue",
            "reason": (
                "The request describes a tire warning, but the available demo "
                "sensor data does not include individual tire pressures. "
                "Physical tire pressure and damage require inspection."
            )
        })

    # Check-engine investigation
    elif symptom == "check_engine_warning":

        possible_causes.append({
            "cause": "Stored engine fault code or sensor fault",
            "reason": (
                "The available demo sensor readings are insufficient to identify "
                "a check-engine fault without diagnostic trouble codes."
            )
        })

    # Dynamic investigation for systems not covered by a fixed rule
    elif affected_system == "air_conditioning":

        possible_causes.append({
            "cause": "Air-conditioning system issue",
            "reason": (
                "The question concerns noise while the AC is operating, but "
                "the demo sensor data does not include AC compressor, belt, "
                "blower-motor, or pressure readings. Inspection is required."
            )
        })

    elif affected_system not in {"unknown", "general"}:

        possible_causes.append({
            "cause": f"Possible {affected_system.replace('_', ' ')} issue",
            "reason": (
                f"The user's question indicates a {affected_system.replace('_', ' ')} concern. "
                "Available demo sensors may not directly measure this system, "
                "so a technician should confirm the condition."
            )
        })

    # General investigation: retain all existing findings
    else:

        if high_temperature and low_coolant:

            possible_causes.append({
                "cause": "Cooling system problem",
                "reason": (
                    "High engine temperature and low coolant "
                    "were detected together."
                )
            })

        if recurring_overheating:

            possible_causes.append({
                "cause": "Possible recurring cooling system issue",
                "reason": (
                    "Previous service history contains an "
                    "engine overheating complaint."
                )
            })

        if low_oil_pressure:

            possible_causes.append({
                "cause": "Possible low engine oil pressure",
                "reason": (
                    "Oil pressure is below the configured "
                    "demo threshold."
                )
            })

    if not possible_causes:

        possible_causes.append({
            "cause": "Cause not identified",
            "reason": (
                "Available sensor and service history "
                "evidence is insufficient."
            )
        })

    return {
        "vehicle_id": sensor_result.get("vehicle_id"),
        "reported_symptom": symptom,
        "possible_causes": possible_causes
    }


def synthesize_root_causes(
    sensor_result,
    service_result,
    correlation_result,
    knowledge_result,
    supervisor_guidance,
    user_question
):

    prompt = f"""
You are a cautious car root-cause analyst.
Combine every evidence source below. Do not claim a cause is confirmed.
Use only available evidence; distinguish sensor facts from missing evidence.

User question:
{user_question}

Supervisor hypothesis:
{json.dumps(supervisor_guidance, ensure_ascii=False)}

Sensor evidence:
{json.dumps(sensor_result, ensure_ascii=False)}

Previous service history:
{json.dumps(service_result, ensure_ascii=False)}

Correlation findings:
{json.dumps(correlation_result, ensure_ascii=False)}

Retrieved maintenance knowledge:
{json.dumps(knowledge_result, ensure_ascii=False)}

Return only valid JSON:
{{"possible_causes":[{{"cause":"...","reason":"...","confidence":"low|medium|high","evidence":"sensor|history|knowledge|hypothesis|combination"}}],"urgency":"low|medium|high|safety_critical","evidence_summary":"...","insufficient_evidence":"..."}}
"""

    try:
        response = get_llm().invoke(prompt)
        content = response.content.strip()
        if content.startswith("```"):
            content = content.strip("`").strip()
            if content.startswith("json"):
                content = content[4:].strip()

        result = json.loads(content)
        if not isinstance(result.get("possible_causes"), list):
            raise ValueError("possible_causes must be a list")
        return {
            "vehicle_id": sensor_result.get("vehicle_id"),
            "reported_symptom": sensor_result.get("reported_symptom", "general"),
            "affected_system": sensor_result.get("affected_system", "unknown"),
            "possible_causes": result["possible_causes"],
            "urgency": result.get("urgency", supervisor_guidance.get("urgency", "medium")),
            "evidence_summary": result.get("evidence_summary", "Evidence was synthesized from available sources."),
            "insufficient_evidence": result.get("insufficient_evidence", ""),
        }

    except Exception as error:
        fallback_causes = supervisor_guidance.get("likely_causes", [])
        possible_causes = []

        for cause in fallback_causes:
            possible_causes.append({
                "cause": str(cause),
                "reason": "This is a supervisor hypothesis and has not been confirmed by the available evidence.",
                "confidence": "low",
                "evidence": "hypothesis",
            })

        if not possible_causes:
            possible_causes.append({
                "cause": "Cause not identified",
                "reason": "Available sensor, history, correlation, and knowledge evidence was insufficient.",
                "confidence": "low",
                "evidence": "combination",
            })

        return {
            "vehicle_id": sensor_result.get("vehicle_id"),
            "reported_symptom": sensor_result.get("reported_symptom", "general"),
            "affected_system": sensor_result.get("affected_system", "unknown"),
            "possible_causes": possible_causes,
            "urgency": supervisor_guidance.get("urgency", "medium"),
            "evidence_summary": "Automated evidence synthesis was unavailable; conservative hypotheses are shown.",
            "insufficient_evidence": str(error),
        }


if __name__ == "__main__":

    from tools.sensor_tools import investigate_sensors
    from tools.database_tools import get_vehicle_service_history
    from agents.correlation import correlate_findings

    sensor_result = investigate_sensors()

    service_result = get_vehicle_service_history(
        sensor_result["vehicle_id"]
    )

    correlation_result = correlate_findings(
        sensor_result,
        service_result
    )

    result = analyze_root_causes(
        sensor_result,
        correlation_result,
        reported_symptom="overheating"
    )

    print("\n===== ROOT CAUSE ANALYSIS =====")
    print("Vehicle ID:", result["vehicle_id"])

    for cause in result["possible_causes"]:
        print("\nPossible Cause:", cause["cause"])
        print("Reason:", cause["reason"])
