import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def correlate_findings(sensor_result, service_result):
    """
    Correlate current sensor abnormalities
    with previous vehicle service history.
    """

    anomalies = sensor_result.get("anomalies", [])

    service_records = service_result.get("service_history", [])

    findings = []

    # Check current overheating and previous overheating history
    current_overheating = any(
        "temperature" in anomaly.lower()
        for anomaly in anomalies
    )

    previous_overheating = any(
        "overheating" in record["issue"].lower()
        for record in service_records
    )

    if current_overheating and previous_overheating:
        findings.append(
            "Possible recurring engine overheating issue. "
            "Previous service history contains an overheating complaint."
        )

    # Check current low coolant and previous coolant service
    current_low_coolant = any(
        "coolant" in anomaly.lower()
        for anomaly in anomalies
    )

    previous_coolant_service = any(
        "coolant" in (
            record["issue"] + " " + record["action_taken"]
        ).lower()
        for record in service_records
    )

    if current_low_coolant and previous_coolant_service:
        findings.append(
            "Current low coolant reading is related to an area "
            "previously addressed during vehicle servicing."
        )

    if not findings:
        findings.append(
            "No direct relationship identified between current "
            "sensor abnormalities and previous service records."
        )

    return {
        "vehicle_id": sensor_result.get("vehicle_id"),
        "correlated_findings": findings
    }



if __name__ == "__main__":

    from tools.sensor_tools import investigate_sensors
    from tools.database_tools import get_vehicle_service_history

    # Step 1: Get current sensor findings
    sensor_result = investigate_sensors()

    # Step 2: Get previous service history
    service_result = get_vehicle_service_history(
        sensor_result["vehicle_id"]
    )

    # Step 3: Correlate both results
    result = correlate_findings(
        sensor_result,
        service_result
    )

    print("\n===== CORRELATION INVESTIGATION =====")

    print("Vehicle ID:", result["vehicle_id"])

    print("\nCorrelated Findings:")

    for finding in result["correlated_findings"]:
        print("-", finding)
