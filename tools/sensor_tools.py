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


def investigate_sensors(reported_symptom=None, vehicle_id=None, affected_system=None, sensor_keys=None):

    data = get_sensor_data()

    if vehicle_id and vehicle_id != data["vehicle_id"]:
        raise ValueError(
            f"No sensor data is available for vehicle '{vehicle_id}'. "
            f"The demo currently has data for '{data['vehicle_id']}'.",
        )

    sensors = data["sensors"]
    symptom = (reported_symptom or "").lower()
    system = (affected_system or "unknown").lower()

    anomalies = []
    relevant_anomalies = []

    if sensors["engine_temperature"] > 100:
        anomalies.append("High engine temperature detected.")

    if sensors["coolant_level"] < 25:
        anomalies.append("Low coolant level detected.")

    if sensors["oil_pressure"] < 20:
        anomalies.append("Low oil pressure detected.")

    if sensors["battery_voltage"] < 12.0:
        anomalies.append("Low battery voltage detected.")

    system_sensor_map = {
        "lubrication": ["oil_pressure"],
        "oil": ["oil_pressure", "engine_temperature"],
        "battery_charging": ["battery_voltage", "engine_rpm"],
        "battery": ["battery_voltage", "engine_rpm"],
        "cooling": ["engine_temperature", "coolant_level"],
        "overheating": ["engine_temperature", "coolant_level"],
        "brakes": ["engine_rpm"],
        "tires": [],
        "air_conditioning": ["engine_rpm", "engine_temperature"],
        "engine": ["engine_temperature", "engine_rpm", "oil_pressure", "coolant_level"],
        "transmission": ["engine_rpm"],
        "fuel": [],
        "steering": [],
        "suspension": [],
    }

    relevant_names = system_sensor_map.get(system, [])

    if "oil" in symptom:
        relevant_names = ["oil_pressure"]
    elif "battery" in symptom:
        relevant_names = ["battery_voltage"]
    elif any(word in symptom for word in ["overheat", "temperature", "coolant"]):
        relevant_names = ["engine_temperature", "coolant_level"]

    relevant_sensors = {
        name: sensors.get(name)
        for name in relevant_names
        if name in sensors
    }

    if not relevant_sensors:
        relevant_sensors = {}

    if sensor_keys:
        relevant_names = list(dict.fromkeys(relevant_names + [
            key for key in sensor_keys
            if isinstance(key, str) and key in sensors
        ]))

    relevant_anomaly_words = {
        "lubrication": ("oil",),
        "oil": ("oil",),
        "battery_charging": ("battery",),
        "battery": ("battery",),
        "cooling": ("temperature", "coolant"),
        "overheating": ("temperature", "coolant"),
        "air_conditioning": (),
        "engine": ("temperature", "coolant", "oil",),
    }

    words = relevant_anomaly_words.get(system, ())
    if "oil" in symptom:
        words = ("oil",)
    elif "battery" in symptom:
        words = ("battery",)
    elif any(word in symptom for word in ["overheat", "temperature", "coolant"]):
        words = ("temperature", "coolant")

    relevant_anomalies = [
        anomaly for anomaly in anomalies
        if any(word in anomaly.lower() for word in words)
    ]

    return {
        "vehicle_id": data["vehicle_id"],
        "vehicle_model": data["vehicle_model"],
        "sensor_readings": sensors,
        "anomalies": anomalies,
        "relevant_anomalies": relevant_anomalies,
        "reported_symptom": reported_symptom,
        "affected_system": system,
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

    print("\nRelevant Anomalies:")
    for relevant_anomaly in result["relevant_anomalies"]:
        print("-", relevant_anomaly)
