import json
import sys
from pathlib import Path

from config.llm_config import get_llm

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def detect_vehicle_symptom(user_question):
    """Identify the primary symptom or maintenance concern."""

    question = user_question.lower()

    symptom_rules = [
        ("oil_warning", ["oil warning", "oil light", "oil leak", "oil pressure", "oil lamp", "oil symbol"]),
        ("battery_warning", ["battery warning", "battery light", "battery leak", "battery voltage", "battery icon"]),
        ("overheating", ["overheat", "engine temperature", "temperature warning", "coolant", "engine too hot"]),
        ("check_engine_warning", ["check engine", "engine light", "engine warning"]),
        ("brake_warning", ["brake warning", "brake light", "brake pedal", "braking"]),
        ("tire_warning", ["tire pressure", "tyre pressure", "flat tire", "flat tyre"]),
    ]

    for symptom, keywords in symptom_rules:
        if any(keyword in question for keyword in keywords):
            return symptom

    return "general"


def supervisor_decision_details(user_question, conversation_history=None):
    """Classify routing, primary symptom, and affected vehicle system."""

    print("\n--- Supervisor Agent Running ---")

    fallback_symptom = detect_vehicle_symptom(user_question)

    previous_conversation = ""
    for message in list(conversation_history or [])[-20:]:
        previous_conversation += f"\n{message['role']}: {message['content']}"

    prompt = f"""
You are the supervisor for a car maintenance assistant.
Analyze the complete user question and return only valid JSON.

User question:
{user_question}

Previous conversation:
{previous_conversation or "No previous conversation."}

Choose exactly one action:
- full_investigation: dashboard warning, leak, noise, vibration, smoke, sensor problem, overheating, or another vehicle fault
- service_history: request for only previous services or repair history
- knowledge_search: ask for only general maintenance causes or documentation
- ticket_lookup: ask to view or check existing maintenance tickets
- tool_agent: ask to use live/sensor/database tools
- general_question: a general question unrelated to a specific vehicle fault

Choose a symptom from this list:
- oil_warning
- battery_warning
- overheating
- check_engine_warning
- brake_warning
- tire_warning
- general

Return an affected_system name describing the user's concern, such as lubrication, battery_charging, cooling, air_conditioning, brakes, tires, engine, transmission, suspension, steering, or fuel.

Also suggest:
- likely_causes: array of the most plausible causes
- sensor_keys: array of sensor names that may be useful; use only names already present in the user's vehicle data if known
- suggested_checks: array of technician or visual checks
- urgency: low, medium, high, or safety_critical
- rag_query: a focused maintenance knowledge search query

Return this exact JSON shape:
{{"action":"...","symptom":"...","affected_system":"...","likely_causes":["..."],"sensor_keys":["..."],"suggested_checks":["..."],"urgency":"...","rag_query":"...","reason":"..."}}
"""

    try:
        response = get_llm().invoke(prompt)
        content = response.content.strip()

        if content.startswith("```"):
            content = content.strip("`").strip()
            if content.startswith("json"):
                content = content[4:].strip()

        decision = json.loads(content)

        valid_actions = {
            "full_investigation", "service_history", "knowledge_search",
            "ticket_lookup", "tool_agent", "general_question",
        }
        valid_symptoms = {
            "oil_warning", "battery_warning", "overheating",
            "check_engine_warning", "brake_warning", "tire_warning", "general",
        }

        action = decision.get("action")
        symptom = decision.get("symptom")
        affected_system = str(decision.get("affected_system", "unknown")).strip().lower().replace(" ", "_")

        likely_causes = decision.get("likely_causes", [])
        sensor_keys = decision.get("sensor_keys", [])
        suggested_checks = decision.get("suggested_checks", [])
        urgency = decision.get("urgency", "medium")
        rag_query = decision.get("rag_query", user_question)

        if not isinstance(likely_causes, list):
            likely_causes = []
        if not isinstance(sensor_keys, list):
            sensor_keys = []
        if not isinstance(suggested_checks, list):
            suggested_checks = []
        if urgency not in {"low", "medium", "high", "safety_critical"}:
            urgency = "medium"

        if action not in valid_actions:
            action = "full_investigation" if fallback_symptom != "general" else "general_question"
        if symptom not in valid_symptoms:
            symptom = fallback_symptom
        if not affected_system:
            affected_system = "unknown"

        reason = decision.get("reason", "LLM classification")

    except Exception as error:
        print("Supervisor LLM unavailable; using keyword fallback:", error)
        action = "full_investigation" if fallback_symptom != "general" else "general_question"
        symptom = fallback_symptom
        if fallback_symptom == "oil_warning":
            affected_system = "lubrication"
        elif fallback_symptom == "battery_warning":
            affected_system = "battery_charging"
        elif fallback_symptom == "overheating":
            affected_system = "cooling"
        elif fallback_symptom in {"brake_warning", "tire_warning"}:
            affected_system = fallback_symptom.replace("_warning", "")
        else:
            affected_system = "unknown"
        reason = "Keyword fallback classification"
        likely_causes = []
        sensor_keys = []
        suggested_checks = ["Have a qualified technician inspect the affected system"]
        urgency = "medium"
        rag_query = user_question

    print("Supervisor Decision:", action)
    print("Detected Vehicle Symptom:", symptom)
    print("Affected System:", affected_system)

    return {
        "action": action,
        "symptom": symptom,
        "affected_system": affected_system,
        "likely_causes": likely_causes,
        "sensor_keys": sensor_keys,
        "suggested_checks": suggested_checks,
        "urgency": urgency,
        "rag_query": rag_query,
        "reason": reason,
    }


def supervisor_decision(user_question, conversation_history=None):
    """Backward-compatible wrapper for callers that need only the action."""

    return supervisor_decision_details(user_question, conversation_history)["action"]


def is_context_followup(user_question, conversation_history=None):
    """Detect questions that ask about the previous diagnosis or next action."""

    question = (user_question or "").lower().strip()
    followup_phrases = (
        "what do i do next",
        "what should i do next",
        "what now",
        "next step",
        "next steps",
        "what does this mean",
        "is it safe",
        "can i drive",
        "should i drive",
        "explain that",
        "what happens if",
        "how urgent",
    )

    has_history = bool(conversation_history)
    return has_history and any(phrase in question for phrase in followup_phrases)
