
import sqlite3
from pathlib import Path


# Find project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Database location
DB_PATH = PROJECT_ROOT / "database" / "car_health.db"


def get_connection():
    """Create a connection to the SQLite database."""
    return sqlite3.connect(DB_PATH)


def initialize_database():
    """Create the required database tables."""

    connection = get_connection()
    cursor = connection.cursor()

    # Vehicle details table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            vehicle_id TEXT PRIMARY KEY,
            vehicle_model TEXT NOT NULL
        )
    """)

    # Previous service history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS service_history (
            service_id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id TEXT NOT NULL,
            service_date TEXT NOT NULL,
            issue TEXT NOT NULL,
            action_taken TEXT NOT NULL,
            FOREIGN KEY (vehicle_id)
                REFERENCES vehicles(vehicle_id)
        )
    """)

    # Maintenance tickets table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS maintenance_tickets (
            ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id TEXT NOT NULL,
            issue TEXT NOT NULL,
            possible_causes TEXT,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (vehicle_id)
                REFERENCES vehicles(vehicle_id)
        )
    """)

    connection.commit()
    connection.close()

    print("Database and tables created successfully!")


def insert_sample_data():
    """Insert sample vehicle and service records."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO vehicles
        (vehicle_id, vehicle_model)
        VALUES (?, ?)
    """, ("CAR001", "Hyundai Creta"))

    cursor.execute("""
        SELECT COUNT(*) FROM service_history
        WHERE vehicle_id = ?
    """, ("CAR001",))

    record_count = cursor.fetchone()[0]

    if record_count == 0:

        records = [
            (
                "CAR001",
                "2026-06-15",
                "Engine overheating complaint",
                "Cooling system inspected and coolant replaced"
            ),
            (
                "CAR001",
                "2026-09-10",
                "Coolant level was low",
                "Coolant topped up and leakage inspected"
            )
        ]

        cursor.executemany("""
            INSERT INTO service_history
            (vehicle_id, service_date, issue, action_taken)
            VALUES (?, ?, ?, ?)
        """, records)

    connection.commit()
    connection.close()

    print("Sample vehicle and service records inserted!")


def get_service_history(vehicle_id):
    """Retrieve previous service records for a vehicle."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT service_date, issue, action_taken
        FROM service_history
        WHERE vehicle_id = ?
        ORDER BY service_date DESC
    """, (vehicle_id,))

    records = cursor.fetchall()

    connection.close()

    return records


def create_maintenance_ticket(
    vehicle_id,
    issue,
    possible_causes,
    approved
):
    """Create a maintenance ticket only after approval."""

    if approved is not True:
        raise PermissionError(
            "Maintenance ticket creation requires human approval."
        )

    if not vehicle_id or not isinstance(vehicle_id, str):
        raise ValueError("A valid vehicle ID is required.")

    if not issue or not isinstance(issue, str):
        raise ValueError("A valid issue description is required.")

    if not isinstance(possible_causes, list):
        raise ValueError("Possible causes must be provided as a list.")

    from datetime import datetime

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO maintenance_tickets
            (vehicle_id, issue, possible_causes, status, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            vehicle_id,
            issue,
            "; ".join(possible_causes),
            "Open",
            datetime.now().isoformat(timespec="seconds")
        ))

        ticket_id = cursor.lastrowid

        connection.commit()

        return {
            "ticket_id": ticket_id,
            "vehicle_id": vehicle_id,
            "issue": issue,
            "status": "Open"
        }

    finally:
        connection.close()


def get_maintenance_tickets(vehicle_id):
    """Retrieve maintenance tickets for a vehicle."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT ticket_id, issue, possible_causes, status, created_at
        FROM maintenance_tickets
        WHERE vehicle_id = ?
        ORDER BY ticket_id DESC
    """, (vehicle_id,))

    records = cursor.fetchall()

    connection.close()

    return records


if __name__ == "__main__":

    initialize_database()

    insert_sample_data()

    history = get_service_history("CAR001")

    print("\n===== PREVIOUS SERVICE HISTORY =====")

    if history:
        for record in history:
            print("\nService Date:", record[0])
            print("Issue:", record[1])
            print("Action Taken:", record[2])
    else:
        print("No previous service records found.")
