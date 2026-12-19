
import json
from pathlib import Path


# Find the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Location of our simulated sensor data
SENSOR_FILE = PROJECT_ROOT / "data" / "car_sensor_data.json"


def get_sensor_data():
    """
    Read sensor readings from the JSON file.
    """

    if not SENSOR_FILE.exists():
        raise FileNotFoundError(
            f"Sensor data file not found: {SENSOR_FILE}"
        )

    with open(SENSOR_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data


def investigate_sensors():
    """
    Check sensor readings and identify possible abnormalities.
    """

    data = get_sensor_data()

    sensors = data["sensors"]

    anomalies = []

    # Check engine temperature
    if sensors["engine_temperature"] > 100:
        anomalies.append(
            "High engine temperature detected."
        )

    # Check coolant level
    if sensors["coolant_level"] < 25:
        anomalies.append(
            "Low coolant level detected."
        )

    # Check oil pressure
    if sensors["oil_pressure"] < 20:
        anomalies.append(
            "Low oil pressure detected."
        )

    # Check battery voltage
    if sensors["battery_voltage"] < 12.0:
        anomalies.append(
            "Low battery voltage detected."
        )

    return {
        "vehicle_id": data["vehicle_id"],
        "vehicle_model": data["vehicle_model"],
        "sensor_readings": sensors,
        "anomalies": anomalies
    }


if __name__ == "__main__":

    result = investigate_sensors()

    print("\n===== CAR SENSOR INVESTIGATION =====")

    print("Vehicle ID:", result["vehicle_id"])
    print("Vehicle Model:", result["vehicle_model"])

    print("\nSensor Readings:")

    for sensor, value in result["sensor_readings"].items():
        print(f"{sensor}: {value}")

    print("\nDetected Anomalies:")

    if result["anomalies"]:
        for anomaly in result["anomalies"]:
            print("-", anomaly)
    else:
        print("No abnormalities detected.")
