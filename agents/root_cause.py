import sys
from pathlib import Path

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
    """Combine evidence without presenting supervisor hypotheses as measured findings."""

    possible_causes = _grounded_possible_causes(
        sensor_result,
        service_result,
        correlation_result,
        knowledge_result,
        supervisor_guidance,
    )

    sensors = sensor_result.get("sensor_readings", {})
    relevant = sensor_result.get("relevant_sensor_readings", {})
    relevant_anomalies = sensor_result.get("relevant_anomalies", []) or []

    sensor_evidence = list(relevant_anomalies)
    for sensor_name, sensor_value in relevant.items():
        sensor_evidence.append(f"{sensor_name}: {sensor_value}")

    history_evidence = correlation_result.get("correlated_findings", [])

    knowledge_evidence = []
    for item in knowledge_result.get("knowledge", []):
        knowledge_evidence.append({
            "source": item.get("source", "Unknown"),
            "content": item.get("content", ""),
        })

    hypotheses = []
    for hypothesis in supervisor_guidance.get("likely_causes", []):
        text = str(hypothesis).strip()
        if text:
            hypotheses.append({
                "hypothesis": text,
                "status": "unconfirmed",
                "evidence": "supervisor_llm_hypothesis",
            })

    # Urgency is based on measurable thresholds or the supervisor's safety assessment.
    urgency = supervisor_guidance.get("urgency", "medium")
    if sensors.get("engine_temperature") is not None and sensors["engine_temperature"] > 100:
        urgency = "high"
    if sensors.get("oil_pressure") is not None and sensors["oil_pressure"] < 20:
        urgency = "safety_critical"

    affected_system = sensor_result.get("affected_system", "unknown")
    insufficient = ""
    if not sensor_evidence and not history_evidence:
        insufficient = (
            f"No directly matching sensor anomaly or prior-service correlation was found "
            f"for {affected_system.replace('_', ' ')}."
        )

    return {
        "vehicle_id": sensor_result.get("vehicle_id"),
        "reported_symptom": sensor_result.get("reported_symptom", "general"),
        "affected_system": affected_system,
        "possible_causes": possible_causes,
        "supervisor_hypotheses": hypotheses,
        "evidence_ledger": {
            "sensor_evidence": sensor_evidence,
            "history_evidence": history_evidence,
            "rag_evidence": knowledge_evidence,
            "supervisor_hypothesis_evidence": hypotheses,
        },
        "urgency": urgency,
        "evidence_summary": (
            "Possible causes below are generated only from configured sensor thresholds "
            "and correlated service history."
        ),
        "insufficient_evidence": insufficient,
        "user_question": user_question,
    }


def _grounded_possible_causes(sensor_result, service_result, correlation_result, knowledge_result, supervisor_guidance):
    """Build root-cause candidates only when available evidence supports them."""

    sensors = sensor_result.get("sensor_readings", {})
    relevant = sensor_result.get("relevant_sensor_readings", {})
    relevant_anomalies = sensor_result.get("relevant_anomalies", [])
    if relevant_anomalies is None:
        relevant_anomalies = []

    affected_system = sensor_result.get("affected_system", "unknown")
    symptom = sensor_result.get("reported_symptom", "general")
    possible_causes = []

    # Sensor-backed evidence only
    if sensors.get("engine_temperature") is not None and sensors["engine_temperature"] > 100:
        if affected_system in {"cooling", "overheating", "engine", "unknown", "general"}:
            possible_causes.append({
                "cause": "High engine temperature reading",
                "reason": f"The available sensor reading is {sensors['engine_temperature']}, above the configured 100 threshold.",
                "confidence": "high",
                "evidence": "sensor",
            })

    if sensors.get("coolant_level") is not None and sensors["coolant_level"] < 25:
        if affected_system in {"cooling", "overheating", "engine", "unknown", "general"}:
            possible_causes.append({
                "cause": "Low coolant level reading",
                "reason": f"The available sensor reading is {sensors['coolant_level']}, below the configured 25 threshold.",
                "confidence": "high",
                "evidence": "sensor",
            })

    if sensors.get("oil_pressure") is not None and sensors["oil_pressure"] < 20:
        if affected_system in {"lubrication", "oil", "engine", "unknown", "general"}:
            possible_causes.append({
                "cause": "Low engine oil pressure reading",
                "reason": f"The available sensor reading is {sensors['oil_pressure']}, below the configured 20 threshold.",
                "confidence": "high",
                "evidence": "sensor",
            })

    if sensors.get("battery_voltage") is not None and sensors["battery_voltage"] < 12.0:
        if affected_system in {"battery_charging", "battery", "engine", "unknown", "general"}:
            possible_causes.append({
                "cause": "Low battery voltage reading",
                "reason": f"The available sensor reading is {sensors['battery_voltage']}, below the configured 12.0 threshold.",
                "confidence": "high",
                "evidence": "sensor",
            })

    # Combine two sensor findings only when both are present
    if (
        sensors.get("engine_temperature") is not None
        and sensors["engine_temperature"] > 100
        and sensors.get("coolant_level") is not None
        and sensors["coolant_level"] < 25
        and affected_system in {"cooling", "overheating", "engine", "unknown", "general"}
    ):
        possible_causes.append({
            "cause": "Possible cooling-system problem",
            "reason": "High engine temperature and low coolant were detected together; this is a combination hypothesis, not a confirmed fault.",
            "confidence": "medium",
            "evidence": "sensor_combination",
        })

    # History-backed evidence only
    correlation_findings = correlation_result.get("correlated_findings", [])
    for finding in correlation_findings:
        finding_text = str(finding)
        negative_markers = (
            "no direct relationship",
            "no relationship",
            "not identified",
        )
        if any(marker in finding_text.lower() for marker in negative_markers):
            continue

        if any(marker in finding_text.lower() for marker in (
            "possible recurring",
            "recurring",
            "previously addressed",
            "related repair",
        )):
            possible_causes.append({
                "cause": "Possible recurring issue",
                "reason": finding_text,
                "confidence": "medium",
                "evidence": "history_correlation",
            })

    if not possible_causes:
        if relevant:
            possible_causes.append({
                "cause": "Cause not confirmed by available readings",
                "reason": f"Relevant sensor values were available, but no configured anomaly rule confirmed a fault for {affected_system.replace('_', ' ')}.",
                "confidence": "low",
                "evidence": "sensor",
            })
        else:
            possible_causes.append({
                "cause": "Affected-system diagnosis requires additional evidence",
                "reason": f"No directly matching sensor reading was available for {affected_system.replace('_', ' ')}. A visual or technician inspection is required.",
                "confidence": "low",
                "evidence": "insufficient_sensor_data",
            })

    return possible_causes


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
