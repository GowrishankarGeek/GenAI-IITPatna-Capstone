import streamlit as st
import uuid
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from workflow.multi_agent_graph import build_graph


st.set_page_config(
    page_title="Smart Car Maintenance Assistant",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 Smart Car Maintenance Assistant")

st.write(
    "An Agentic AI assistant for car sensor investigation, "
    "maintenance history and troubleshooting."
)


# Initialize conversation
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

if "graph" not in st.session_state:
    st.session_state.graph = build_graph()


# Vehicle selection
vehicle_id = st.sidebar.text_input(
    "Vehicle ID",
    value="CAR001"
)

st.sidebar.info("Demo vehicle: Hyundai Creta (CAR001)")


# Display previous messages
for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# Chat input
user_question = st.chat_input(
    "Ask something about your car..."
)


if user_question:

    st.session_state.messages.append({
        "role": "user",
        "content": user_question
    })

    with st.chat_message("user"):
        st.markdown(user_question)

    with st.chat_message("assistant"):

        with st.spinner("Investigating your request..."):

            config = {
                "configurable": {
                    "thread_id": st.session_state.thread_id
                }
            }

            try:

                result = st.session_state.graph.invoke(
                    {
                        "user_question": user_question,
                        "vehicle_id": vehicle_id
                    },
                    config=config
                )

                response = result.get("final_response")

                if not response and "investigation_report" in result:
                    response = result["investigation_report"]

                if not response:
                    response = "Investigation completed. Please see the results below."

                st.markdown(response)

                # Display investigation report
                if "investigation_report" in result:

                    with st.expander("View Investigation Report"):
                        st.text(result["investigation_report"])

                # Display prepared ticket
                if "maintenance_ticket" in result:

                    with st.expander("Prepared Maintenance Ticket"):

                        st.json(result["maintenance_ticket"])

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response
                })

            except Exception as error:

                st.error(f"Something went wrong: {error}")