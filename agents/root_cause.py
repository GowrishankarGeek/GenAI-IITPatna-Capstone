
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def analyze_root_causes(
    sensor_result,
    correlation_result,
    reported_symptom="general"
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
