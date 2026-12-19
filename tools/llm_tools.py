import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.llm_config import get_llm
from langchain_core.tools import tool

from rag.retriever import search_knowledge
from tools.database_tools import get_vehicle_maintenance_tickets
from tools.sensor_tools import get_sensor_data



@tool
def knowledge_search(query: str):
    """Search car maintenance guides and technical knowledge."""

    if not query:
        raise ValueError("A search question is required.")

    return search_knowledge(query)


@tool
def ticket_lookup(vehicle_id: str):
    """Retrieve existing maintenance tickets for a vehicle."""

    if not vehicle_id:
        raise ValueError("A vehicle ID is required.")

    return get_vehicle_maintenance_tickets(vehicle_id)


@tool
def sensor_lookup():
    """Retrieve the latest simulated car sensor readings."""

    return get_sensor_data()


# List of tools available to the LLM
available_tools = [
    knowledge_search,
    ticket_lookup,
    sensor_lookup
]

def create_tool_calling_llm():

    llm = get_llm()

    llm_with_tools = llm.bind_tools(available_tools)

    return llm_with_tools

def execute_tool_call(tool_call):

    selected_tool_name = tool_call["name"]
    tool_arguments = tool_call["args"]

    for selected_tool in available_tools:

        if selected_tool.name == selected_tool_name:

            result = selected_tool.invoke(tool_arguments)

            return result

    raise ValueError(f"Unknown tool: {selected_tool_name}")

if __name__ == "__main__":

    llm = create_tool_calling_llm()

    question = "What are the possible reasons for car engine overheating?"
    response = llm.invoke(question)

    print("\n===== LLM TOOL CALLING RESULT =====")

    if response.tool_calls:

        for tool_call in response.tool_calls:

            print("\nSelected Tool:", tool_call["name"])
            print("Parameters:", tool_call["args"])

            tool_result = execute_tool_call(tool_call)

            print("\n===== TOOL EXECUTION RESULT =====")
            print(tool_result)

            final_prompt = f"""
                        You are a car maintenance assistant.

                        User Question:
                        {question}

                        Tool Result:
                        {tool_result}

                        Instructions:
                        1. Answer using only the information in the tool result.
                        2. Explain the information in simple language.
                        3. Do not invent ticket IDs, ticket statuses, sensor values,
                        or mechanical findings.
                        4. If the tool result does not contain requested information,
                        clearly say that it is unavailable.
                        5. Mention the document source when available.
                     """

            final_response = get_llm().invoke(final_prompt)

            print("\n===== FINAL LLM RESPONSE =====")
            print(final_response.content)

    else:
        print(response.content)