import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.llm_config import get_llm
from tools.llm_tools import available_tools


def run_tool_agent(user_question, vehicle_id="CAR001"):

    print("\n--- LLM Tool Agent Running ---")

    llm = get_llm()

    llm_with_tools = llm.bind_tools(available_tools)

    prompt = f"""
    User Question: {user_question}

    Vehicle ID: {vehicle_id}

    Important:
    Always use the provided Vehicle ID when calling
    the ticket_lookup tool.
    Do not use default_vehicle.
    """

    response = llm_with_tools.invoke(prompt)

    if not response.tool_calls:
        return response.content

    tool_results = []

    for tool_call in response.tool_calls:

        print("\nSelected Tool:", tool_call["name"])
        print("Parameters:", tool_call["args"])

        tool_arguments = tool_call["args"]

        if tool_call["name"] == "ticket_lookup":
            tool_arguments["vehicle_id"] = vehicle_id

        for selected_tool in available_tools:

            if selected_tool.name == tool_call["name"]:

                result = selected_tool.invoke(tool_arguments)

                tool_results.append({
                    "tool": tool_call["name"],
                    "result": result
                })

                break

    final_prompt = f"""
    User Question: {user_question}

    Tool Results:
    {tool_results}

    Answer using only the tool results.
    Do not invent ticket IDs, sensor readings or diagnoses.
    """

    final_response = llm.invoke(final_prompt)

    return final_response.content