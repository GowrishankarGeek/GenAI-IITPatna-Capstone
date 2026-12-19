import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
def analyze_root_causes(sensor_result, correlation_result):
    """
    Identify possible root causes using sensor
    abnormalities and correlated service findings.
    """

    anomalies = sensor_result.get("anomalies", [])

    correlated_findings = correlation_result.get(
        "correlated_findings", []
    )

    possible_causes = []

    high_temperature = any(
        "temperature" in item.lower()
        for item in anomalies
    )

    low_coolant = any(
        "coolant" in item.lower()
        for item in anomalies
    )

    recurring_overheating = any(
        "recurring engine overheating" in item.lower()
        for item in correlated_findings
    )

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
        "possible_causes": possible_causes
    }



if __name__ == "__main__":

    from tools.sensor_tools import investigate_sensors
    from tools.database_tools import get_vehicle_service_history
    from agents.correlation import correlate_findings

    # Step 1: Investigate current sensor readings
    sensor_result = investigate_sensors()

    # Step 2: Retrieve previous service history
    service_result = get_vehicle_service_history(
        sensor_result["vehicle_id"]
    )

    # Step 3: Correlate current and historical findings
    correlation_result = correlate_findings(
        sensor_result,
        service_result
    )

    # Step 4: Analyze possible root causes
    result = analyze_root_causes(
        sensor_result,
        correlation_result
    )

    print("\n===== ROOT CAUSE ANALYSIS =====")

    print("Vehicle ID:", result["vehicle_id"])

    for cause in result["possible_causes"]:
        print("\nPossible Cause:", cause["cause"])
        print("Reason:", cause["reason"])
