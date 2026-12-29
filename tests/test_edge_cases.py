from agents.supervisor import detect_vehicle_symptom
from tools.sensor_tools import investigate_sensors
from agents.root_cause import analyze_root_causes, synthesize_root_causes
from agents.incident_management import prepare_maintenance_ticket


def test_oil_leak_question_detected_as_oil_warning():
    assert detect_vehicle_symptom("My dashboard is showing oil leakage") == "oil_warning"


def test_sensor_investigation_accepts_current_vehicle():
    result = investigate_sensors("oil_warning", "CAR001")
    assert result["vehicle_id"] == "CAR001"
    assert "oil_pressure" in result["relevant_sensor_readings"]


def test_sensor_investigation_rejects_unknown_vehicle():
    try:
        investigate_sensors("oil_warning", "UNKNOWN")
        assert False, "Unknown vehicle should raise an error"
    except ValueError:
        assert True


def test_oil_report_prepares_specific_ticket():
    sensor = {
        "vehicle_id": "CAR001",
        "reported_symptom": "oil_warning",
        "sensor_readings": {"oil_pressure": 35},
    }
    root_cause = {
        "possible_causes": [{
            "cause": "Oil warning cause not confirmed",
            "reason": "Further inspection is needed.",
        }]
    }

    ticket = prepare_maintenance_ticket(sensor, root_cause)
    assert "Oil" in ticket["issue"]
    assert ticket["status"] == "Pending Approval"


def test_ac_noise_does_not_trigger_cooling_root_cause():
    sensor = investigate_sensors(
        reported_symptom="general",
        vehicle_id="CAR001",
        affected_system="air_conditioning"
    )
    correlation = {"correlated_findings": ["No direct relationship identified"]}

    result = analyze_root_causes(
        sensor,
        correlation,
        "general",
        "air_conditioning",
        "I am hearing noise when I turn on AC"
    )

    causes = " ".join(cause["cause"] for cause in result["possible_causes"])
    assert "Air-conditioning" in causes
    assert "Cooling system problem" not in causes


def test_ac_sensor_has_no_directly_matching_reading():
    result = investigate_sensors(
        reported_symptom="general",
        vehicle_id="CAR001",
        affected_system="air_conditioning"
    )

    assert "compressor_pressure" not in result["relevant_sensor_readings"]
    assert "blower_motor" not in result["relevant_sensor_readings"]
    assert result["relevant_anomalies"] == []


def test_supervisor_hypothesis_is_not_promoted_to_root_cause_finding():
    sensor = investigate_sensors(
        reported_symptom="general",
        vehicle_id="CAR001",
        affected_system="air_conditioning"
    )

    result = synthesize_root_causes(
        sensor,
        {"service_history": []},
        {"correlated_findings": ["No direct relationship identified"]},
        {"knowledge": []},
        {"likely_causes": ["AC compressor failure"], "urgency": "medium"},
        "I hear noise when I turn on the AC"
    )

    cause_text = " ".join(cause["cause"] for cause in result["possible_causes"])
    assert "compressor failure" not in cause_text.lower()
    assert result["supervisor_hypotheses"][0]["status"] == "unconfirmed"


def test_normal_oil_reading_has_no_confirmed_low_pressure_cause():
    sensor = investigate_sensors(
        reported_symptom="oil_warning",
        vehicle_id="CAR001",
        affected_system="lubrication"
    )

    result = synthesize_root_causes(
        sensor,
        {"service_history": []},
        {"correlated_findings": ["No direct relationship identified"]},
        {"knowledge": []},
        {"likely_causes": ["Oil pump failure"], "urgency": "medium"},
        "Oil symbol is showing"
    )

    cause_text = " ".join(cause["cause"] for cause in result["possible_causes"])
    assert "low engine oil pressure reading" not in cause_text.lower()
    assert "oil pump failure" not in cause_text.lower()


def test_conversation_history_is_bounded_and_appends_assistant():
    from workflow.multi_agent_graph import append_assistant_history

    history = [
        {"role": "user" if index % 2 == 0 else "assistant", "content": str(index)}
        for index in range(25)
    ]

    updated = append_assistant_history(
        {"conversation_history": history},
        "latest assistant response"
    )

    assert len(updated) == 20
    assert updated[-1] == {
        "role": "assistant",
        "content": "latest assistant response"
    }


def test_no_relationship_correlation_is_not_a_root_cause():
    sensor = investigate_sensors(
        reported_symptom="oil_warning",
        vehicle_id="CAR001",
        affected_system="lubrication"
    )

    result = synthesize_root_causes(
        sensor,
        {"service_history": []},
        {"correlated_findings": [
            "No direct relationship identified between current sensor abnormalities and previous service records."
        ]},
        {"knowledge": []},
        {"likely_causes": [], "urgency": "medium"},
        "My dashboard oil symbol is on"
    )

    causes = " ".join(cause["cause"] for cause in result["possible_causes"])
    assert "Possible recurring issue" not in causes


def test_what_to_do_next_is_a_context_followup():
    from agents.supervisor import is_context_followup

    history = [{"role": "assistant", "content": "CAR HEALTH INVESTIGATION REPORT"}]

    assert is_context_followup("what do I do next?", history)
    assert not is_context_followup("my car is overheating", [])
