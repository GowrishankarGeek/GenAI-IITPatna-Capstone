
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SENSOR_FILE = PROJECT_ROOT / "data" / "car_sensor_data.json"


def get_sensor_data():

    if not SENSOR_FILE.exists():
        raise FileNotFoundError(
            f"Sensor data file not found: {SENSOR_FILE}"
        )

    with open(SENSOR_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data


def investigate_sensors(reported_symptom=None):

    data = get_sensor_data()
    sensors = data["sensors"]

    anomalies = []

    if sensors["engine_temperature"] > 100:
        anomalies.append("High engine temperature detected.")

    if sensors["coolant_level"] < 25:
        anomalies.append("Low coolant level detected.")

    if sensors["oil_pressure"] < 20:
        anomalies.append("Low oil pressure detected.")

    if sensors["battery_voltage"] < 12.0:
        anomalies.append("Low battery voltage detected.")

    # Identify symptom-related evidence
    symptom = (reported_symptom or "").lower()

    if "oil" in symptom:
        relevant_sensors = {
            "oil_pressure": sensors.get("oil_pressure")
        }

    elif "battery" in symptom:
        relevant_sensors = {
            "battery_voltage": sensors.get("battery_voltage")
        }

    elif any(word in symptom for word in [
        "overheat", "temperature", "coolant"
    ]):
        relevant_sensors = {
            "engine_temperature": sensors.get("engine_temperature"),
            "coolant_level": sensors.get("coolant_level")
        }

    else:
        relevant_sensors = sensors

    return {
        "vehicle_id": data["vehicle_id"],
        "vehicle_model": data["vehicle_model"],
        "sensor_readings": sensors,
        "anomalies": anomalies,
        "reported_symptom": reported_symptom,
        "relevant_sensor_readings": relevant_sensors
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
    for anomaly in result["anomalies"]:
        print("-", anomaly)

    print("\nRelevant Sensor Readings:")
    print(result["relevant_sensor_readings"])
