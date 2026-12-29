import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def correlate_findings(sensor_result, service_result, affected_system=None):
    """
    Correlate current sensor abnormalities
    with previous vehicle service history.
    """

    anomalies = sensor_result.get("relevant_anomalies")
    if anomalies is None:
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

    # Check oil-pressure or oil-leak-related symptoms
    current_oil_issue = any(
        "oil" in anomaly.lower()
        for anomaly in anomalies
    )

    previous_oil_service = any(
        "oil" in (
            record["issue"] + " " + record["action_taken"]
        ).lower()
        for record in service_records
    )

    if current_oil_issue and previous_oil_service:
        findings.append(
            "Possible recurring oil-system issue. "
            "Previous service history contains an oil-related repair or inspection."
        )

    # Check battery or charging-system symptoms
    current_battery_issue = any(
        "battery" in anomaly.lower()
        for anomaly in anomalies
    )

    previous_battery_service = any(
        any(term in (record["issue"] + " " + record["action_taken"]).lower()
            for term in ("battery", "alternator", "charging")
        )
        for record in service_records
    )

    if current_battery_issue and previous_battery_service:
        findings.append(
            "Possible recurring battery or charging-system issue. "
            "Previous service history includes related work."
        )

    if affected_system:
        system = affected_system.lower().replace("_", " ")
        system_terms = {
            "lubrication": ["oil"],
            "oil": ["oil"],
            "battery charging": ["battery", "alternator", "charging"],
            "cooling": ["coolant", "cooling", "radiator", "overheat"],
            "air conditioning": ["air conditioning", "a/c", "ac ", " compressor", "blower"],
            "brakes": ["brake"],
            "tires": ["tire", "tyre"],
            "transmission": ["transmission", "gear"],
            "suspension": ["suspension", "shock"],
            "steering": ["steering", "alignment"],
            "fuel": ["fuel", "injector"],
            "engine": ["engine"],
        }.get(system, [system])

        previous_related = []
        for record in service_records:
            history_text = (
                record["issue"] + " " + record["action_taken"]
            ).lower()
            if any(term in history_text for term in system_terms):
                previous_related.append(record)

        if previous_related:
            findings.append(
                f"Possible recurring {system} issue. "
                "Previous service history contains a related repair or inspection."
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
