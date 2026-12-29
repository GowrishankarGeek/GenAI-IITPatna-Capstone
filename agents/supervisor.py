
def detect_vehicle_symptom(user_question):
    """
    Identify the vehicle symptom from the user's
    natural-language question.
    """

    question = user_question.lower()

    oil_keywords = [
        "oil warning",
        "oil light",
        "oil icon",
        "oil symbol",
        "oil pressure",
        "oil lamp"
    ]

    battery_keywords = [
        "battery warning",
        "battery light",
        "battery icon",
        "battery symbol",
        "battery lamp"
    ]

    overheating_keywords = [
        "overheat",
        "engine temperature",
        "temperature warning",
        "temperature light",
        "coolant",
        "engine too hot"
    ]

    if any(word in question for word in oil_keywords):
        return "oil_warning"

    elif any(word in question for word in battery_keywords):
        return "battery_warning"

    elif any(word in question for word in overheating_keywords):
        return "overheating"

    elif any(word in question for word in [
        "check engine",
        "engine light",
        "engine warning"
    ]):
        return "check_engine_warning"

    return "general"


def supervisor_decision(user_question):

    print("\n--- Supervisor Agent Running ---")

    question = user_question.lower()

    investigation_keywords = [
        "overheat",
        "engine temperature",
        "coolant",
        "oil warning",
        "oil light",
        "oil icon",
        "oil symbol",
        "oil pressure",
        "oil lamp",
        "battery warning",
        "battery light",
        "battery icon",
        "battery symbol",
        "dashboard warning",
        "warning light",
        "check engine",
        "engine light"
    ]

    if any(word in question for word in investigation_keywords):
        decision = "full_investigation"

    elif any(word in question for word in [
        "service history",
        "previous service"
    ]):
        decision = "service_history"

    elif any(word in question for word in [
        "maintenance guide",
        "manual",
        "what causes"
    ]):
        decision = "knowledge_search"

    elif any(word in question for word in [
        "ticket",
        "maintenance status"
    ]):
        decision = "tool_agent"

    else:
        decision = "general_question"

    print("Supervisor Decision:", decision)

    symptom = detect_vehicle_symptom(user_question)
    print("Detected Vehicle Symptom:", symptom)

    return decision
