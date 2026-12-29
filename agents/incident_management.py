from datetime import datetime
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

def generate_investigation_report(
    sensor_result,
    service_result,
    root_cause_result,
    recommendation_result
):

    report = []

    report.append("CAR HEALTH INVESTIGATION REPORT")
    report.append("=" * 40)

    report.append(f"Vehicle ID: {sensor_result['vehicle_id']}")
    report.append(f"Vehicle Model: {sensor_result['vehicle_model']}")
    report.append(f"Affected System: {sensor_result.get('affected_system', 'unknown').replace('_', ' ')}")

    report.append(f"Report Generated: {datetime.now()}")

    report.append("\nCURRENT SENSOR READINGS")
    report.append("-" * 30)

    for sensor, value in sensor_result["sensor_readings"].items():
        report.append(f"{sensor}: {value}")

    relevant_readings = sensor_result.get("relevant_sensor_readings", {})
    if relevant_readings:
        report.append("\nRELEVANT SENSOR READINGS")
        report.append("-" * 30)
        for sensor, value in relevant_readings.items():
            report.append(f"{sensor}: {value}")
    else:
        report.append("\nRELEVANT SENSOR READINGS")
        report.append("-" * 30)
        report.append("No directly matching sensor is available in the demo data.")

    report.append("\nDETECTED ANOMALIES")
    report.append("-" * 30)

    relevant_anomalies = sensor_result.get(
        "relevant_anomalies",
        sensor_result["anomalies"]
    )
    if relevant_anomalies:
        for anomaly in relevant_anomalies:
            report.append(f"- {anomaly}")
    else:
        report.append("- No anomaly directly related to this affected system was detected.")

    report.append("\nPREVIOUS SERVICE HISTORY")
    report.append("-" * 30)

    for record in service_result["service_history"]:
        report.append(
            f"{record['service_date']} - {record['issue']}"
        )

    report.append("\nPOSSIBLE ROOT CAUSES")
    report.append("-" * 30)

    for cause in root_cause_result["possible_causes"]:
        report.append(
            f"- {cause['cause']}: {cause['reason']}"
        )

    report.append("\nRECOMMENDATIONS")
    report.append("-" * 30)

    for recommendation in recommendation_result["recommendations"]:
        report.append(f"- {recommendation}")

    hypotheses = root_cause_result.get("supervisor_hypotheses", [])
    if hypotheses:
        report.append("\nUNCONFIRMED SUPERVISOR HYPOTHESIS")
        report.append("-" * 30)
        for item in hypotheses:
            report.append(f"- {item['hypothesis']} (unconfirmed; not a sensor finding)")

    ledger = root_cause_result.get("evidence_ledger", {})
    if ledger:
        report.append("\nEVIDENCE LEDGER")
        report.append("-" * 30)
        sensor_evidence = ledger.get("sensor_evidence", [])
        history_evidence = ledger.get("history_evidence", [])

        report.append("Sensor evidence:")
        if sensor_evidence:
            for item in sensor_evidence:
                report.append(f"- {item}")
        else:
            report.append("- No directly matching sensor evidence.")

        report.append("History evidence:")
        if history_evidence:
            for item in history_evidence:
                report.append(f"- {item}")
        else:
            report.append("- No directly matching service-history correlation.")

    report.append("\nIMPORTANT NOTE")
    report.append(
        "These are possible causes based on available data. "
        "A qualified technician must confirm the actual fault."
    )

    return "\n".join(report)


def prepare_maintenance_ticket(sensor_result, root_cause_result):

    symptom = sensor_result.get("reported_symptom", "general")
    issue_by_symptom = {
        "oil_warning": "Oil warning, possible leakage or lubrication issue",
        "battery_warning": "Battery or charging-system warning",
        "overheating": "Engine overheating and low coolant detected",
        "brake_warning": "Dashboard brake warning requiring inspection",
        "tire_warning": "Tire pressure or tire-condition warning",
        "check_engine_warning": "Check-engine warning requiring diagnostic scan",
    }

    affected_system = sensor_result.get("affected_system", "unknown")
    if affected_system not in {"unknown", "general"}:
        issue = f"{affected_system.replace('_', ' ').title()} issue reported"
    else:
        issue = issue_by_symptom.get(symptom, "Vehicle warning or fault reported")

    return {
        "vehicle_id": sensor_result["vehicle_id"],
        "issue": issue,
        "possible_causes": [
            cause["cause"]
            for cause in root_cause_result["possible_causes"]
        ],
        "status": "Pending Approval"
    }



if __name__ == "__main__":

    from tools.sensor_tools import investigate_sensors
    from tools.database_tools import (
        get_vehicle_service_history,
        create_maintenance_ticket_tool
    )
    from agents.correlation import correlate_findings
    from agents.root_cause import analyze_root_causes
    from agents.rag_agent import investigate_knowledge
    from agents.recommendation import generate_recommendations

    # Step 1: Investigate current sensor readings
    sensor_result = investigate_sensors()

    # Step 2: Retrieve previous service history
    service_result = get_vehicle_service_history(
        sensor_result["vehicle_id"]
    )

    # Step 3: Correlate current and previous findings
    correlation_result = correlate_findings(
        sensor_result,
        service_result
    )

    # Step 4: Analyze possible root causes
    root_cause_result = analyze_root_causes(
        sensor_result,
        correlation_result
    )

    # Step 5: Search maintenance knowledge using RAG
    knowledge_result = investigate_knowledge(
        "What can cause engine overheating?"
    )

    # Step 6: Generate recommendations
    recommendation_result = generate_recommendations(
        sensor_result,
        root_cause_result,
        knowledge_result
    )

    # Step 7: Generate investigation report
    report = generate_investigation_report(
        sensor_result,
        service_result,
        root_cause_result,
        recommendation_result
    )

    print("\n" + report)

    # Step 8: Prepare maintenance ticket
    ticket = prepare_maintenance_ticket(
        sensor_result,
        root_cause_result
    )

    print("\n===== MAINTENANCE TICKET =====")
    print(ticket)

    # Step 9: Ask for human approval
    print("\n===== HUMAN APPROVAL REQUIRED =====")

    approval = input(
        "Do you approve creating this maintenance ticket? (yes/no): "
    )

    # Step 10: Create ticket only if approved
    if approval.strip().lower() == "yes":

        try:
            result = create_maintenance_ticket_tool(
                ticket,
                approved=True
            )

            print("\nTicket created successfully!")
            print("Ticket ID:", result["ticket_id"])
            print("Vehicle ID:", result["vehicle_id"])
            print("Status:", result["status"])

        except Exception as error:
            print("\nTicket creation failed:", error)

    else:
        print("\nTicket creation rejected by user.")
        print("No maintenance ticket was created.")
