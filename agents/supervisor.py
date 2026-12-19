def supervisor_decision(user_question):

    print("\n--- Supervisor Agent Running ---")

    question = user_question.lower()

    if any(word in question for word in ["overheat", "engine temperature", "coolant"]):
        decision = "full_investigation"

    elif any(word in question for word in ["service history", "previous service"]):
        decision = "service_history"

    elif any(word in question for word in ["manual", "maintenance guide", "what causes"]):
        decision = "knowledge_search"
    elif any(word in question for word in ["ticket", "maintenance status"]):
        decision = "ticket_lookup"
    else:
        decision = "general_question"

    print("Supervisor Decision:", decision)

    return decision


if __name__ == "__main__":

    question = "Why is my car engine overheating?"

    result = supervisor_decision(question)

    print("\nSupervisor Result:", result)