
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_manager import get_service_history

def get_vehicle_service_history(vehicle_id):
    """
    Retrieve previous service records for a vehicle.
    """

    if not vehicle_id or not isinstance(vehicle_id, str):
        raise ValueError("A valid vehicle ID is required.")

    records = get_service_history(vehicle_id)

    service_history = []

    for record in records:
        service_history.append({
            "service_date": record[0],
            "issue": record[1],
            "action_taken": record[2]
        })

    return {
        "vehicle_id": vehicle_id,
        "total_records": len(service_history),
        "service_history": service_history
    }



def create_maintenance_ticket_tool(ticket, approved):

    if approved is not True:
        raise PermissionError(
            "Ticket creation rejected. Human approval is required."
        )

    from database.db_manager import create_maintenance_ticket

    result = create_maintenance_ticket(
        vehicle_id=ticket["vehicle_id"],
        issue=ticket["issue"],
        possible_causes=ticket["possible_causes"],
        approved=approved
    )

    return result

def get_vehicle_maintenance_tickets(vehicle_id):

    if not vehicle_id or not isinstance(vehicle_id, str):
        raise ValueError("A valid vehicle ID is required.")

    from database.db_manager import get_maintenance_tickets

    records = get_maintenance_tickets(vehicle_id)

    tickets = []

    for record in records:
        tickets.append({
            "ticket_id": record[0],
            "issue": record[1],
            "possible_causes": record[2].split("; ") if record[2] else [],
            "status": record[3],
            "created_at": record[4]
        })

    return {
        "vehicle_id": vehicle_id,
        "total_tickets": len(tickets),
        "tickets": tickets
    }
if __name__ == "__main__":

    # Test service history
    result = get_vehicle_service_history("CAR001")

    print("\n===== SERVICE HISTORY TOOL =====")
    print("Vehicle ID:", result["vehicle_id"])
    print("Total Records:", result["total_records"])

    for record in result["service_history"]:
        print("\nService Date:", record["service_date"])
        print("Issue:", record["issue"])
        print("Action Taken:", record["action_taken"])

    # Test ticket approval protection
    sample_ticket = {
        "vehicle_id": "CAR001",
        "issue": "Engine overheating and low coolant detected",
        "possible_causes": [
            "Cooling system problem",
            "Possible recurring cooling system issue"
        ]
    }

    
    print("\n===== APPROVED TICKET CREATION TEST =====")

    try:
        result = create_maintenance_ticket_tool(
            sample_ticket,
            approved=True
        )

        print("Ticket created successfully!")
        print("Ticket ID:", result["ticket_id"])
        print("Vehicle ID:", result["vehicle_id"])
        print("Issue:", result["issue"])
        print("Status:", result["status"])

    except Exception as error:
        print("Error:", error)
