# Smart Car Maintenance Assistant

Smart Car Maintenance Assistant is a Streamlit-based agentic AI application for investigating vehicle warnings and symptoms. It uses LangGraph to route questions through a supervisor and specialized agents that examine simulated sensor data, vehicle service history, maintenance knowledge, root-cause evidence, and recommendations.

<img width="1672" height="941" alt="image" src="https://github.com/user-attachments/assets/ac772b85-2bdd-476a-9633-1cf8e7b9578f" />

The project demonstrates the following course requirements:

1. Understand the user's question and decide whether a tool or investigation workflow is required.
2. Use at least three functional tools.
3. Select tools and pass the required parameters.
4. Implement a LangGraph multi-agent workflow.
5. Maintain conversation state across messages.
6. Validate inputs and handle invalid, missing, and unavailable data.

## Project Features

- Natural-language car maintenance chat interface.
- Vehicle ID selection with the demo vehicle `CAR001` and Hyundai Creta.
- LLM-assisted supervisor classification and routing.
- Detection of affected vehicle systems, including oil, battery, cooling, braking, tires, engine, AC, transmission, fuel, steering, and suspension.
- Simulated sensor investigation using JSON data.
- SQLite retrieval of previous service history and maintenance tickets.
- Correlation of current sensor findings with previous vehicle service records.
- RAG search across maintenance documents stored in ChromaDB.
- Evidence-grounded root-cause analysis.
- Separation of confirmed evidence from unconfirmed supervisor hypotheses.
- Safety-aware recommendations and investigation reports.
- Preparation of maintenance ticket details.
- General chat responses and follow-up conversation context.
- Missing-parameter and invalid-vehicle error handling.

## Workflow

```mermaid
flowchart TD
    U[User] --> UI[Streamlit Chat UI]
    UI --> SUP[Supervisor Agent]

    SUP -->|full_investigation| SENSOR[Sensor Investigation]
    SUP -->|service_history| HISTORY[Service History]
    SUP -->|knowledge_search| RAG_ONLY[RAG Knowledge Search]
    SUP -->|ticket_lookup| TICKET[Ticket Lookup Tool]
    SUP -->|tool_agent| TOOLS[LLM Tool Agent]
    SUP -->|general_question| GENERAL[General Response]

    SENSOR --> DB_HISTORY[Service History Agent]
    DB_HISTORY --> CORRELATION[Correlation Agent]
    CORRELATION --> RAG[RAG Knowledge Agent]
    RAG --> ROOT[Root Cause Agent]
    ROOT --> RECOMMEND[Recommendation Agent]
    RECOMMEND --> INCIDENT[Incident Management Agent]

    INCIDENT --> REPORT[Investigation Report]
    INCIDENT --> PREP[Prepared Maintenance Ticket]

    HISTORY --> RESPONSE[Response to User]
    RAG_ONLY --> RESPONSE
    TICKET --> RESPONSE
    TOOLS --> RESPONSE
    GENERAL --> RESPONSE
    REPORT --> RESPONSE
    PREP --> RESPONSE
```

### Full Investigation Sequence

1. The supervisor receives the question and analyzes its intent.
2. It identifies an action, reported symptom, affected system, likely causes, relevant sensors, urgency, and RAG query.
3. The sensor agent reads the available vehicle sensor data.
4. The service-history agent retrieves records for the selected vehicle from SQLite.
5. The correlation agent compares current sensor anomalies with previous repairs.
6. The RAG agent searches maintenance documents for relevant technical information.
7. The root-cause agent combines only supported evidence and keeps supervisor guesses clearly marked as unconfirmed.
8. The recommendation agent creates safety guidance and inspection recommendations.
9. The incident-management agent creates an investigation report and prepared ticket details.

## Working Tools

The project implements at least three functional tools:

| Tool | Location | Purpose | Required Input |
|---|---|---|---|
| `sensor_lookup` | `tools/llm_tools.py` | Retrieve latest simulated vehicle sensor readings | None |
| `knowledge_search` | `tools/llm_tools.py` | Search maintenance knowledge in ChromaDB | `query` |
| `ticket_lookup` | `tools/llm_tools.py` | Retrieve existing maintenance tickets for a vehicle | `vehicle_id` |

Additional project tools provide sensor investigation, service-history retrieval, and maintenance-ticket handling:

- `investigate_sensors(...)`
- `get_vehicle_service_history(...)`
- `get_vehicle_maintenance_tickets(...)`
- `create_maintenance_ticket_tool(...)`

The tool-calling agent validates required parameters and overrides ticket lookup with the vehicle ID supplied by the user interface.

## Project Structure

```text
app.py                         Streamlit user interface
agents/                        Supervisor, investigation, recommendation, and incident agents
config/                        OpenAI and application configuration
data/                          Sensor JSON and ChromaDB vector database
database/                      SQLite database and database operations
documents/                     Source maintenance guides
rag/                           Document ingestion and knowledge retrieval
schemas/                       Shared LangGraph state schemas
tools/                         Sensor, database, RAG, and LLM tool implementations
workflow/                      LangGraph workflow and graph state
reports/                       Report-related project folder
tests/                         Pytest edge-case and workflow tests
```

## Technologies

- Python
- Streamlit
- LangGraph
- LangChain
- OpenAI Chat Models
- OpenAI Embeddings
- ChromaDB
- SQLite
- Python-dotenv
- Pytest

## Setup

### 1. Create an environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure the OpenAI API key

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4.1-mini
```

Keep `.env` private and do not commit API keys.

### 4. Initialize the SQLite database

```powershell
python database/db_manager.py
```

This creates the SQLite tables and inserts the demo `CAR001` vehicle and sample service history.

### 5. Ingest maintenance documents

```powershell
python rag/ingest_documents.py
```

This loads the maintenance guides from `documents/` and stores their embeddings in `data/chroma_db/`.

### 6. Run the application

```powershell
streamlit run app.py
```

Open the local URL provided by Streamlit.

## Example Questions

```text
My dashboard is showing an oil symbol.
I am hearing noise when I turn on the AC.
Why is my engine overheating?
Show my previous service history.
Do I have any maintenance tickets for this vehicle?
What does my low coolant warning mean?
```

The demo vehicle is:

- Vehicle ID: `CAR001`
- Model: Hyundai Creta
- Sensor source: `data/car_sensor_data.json`

## Conversation State

LangGraph uses `CarHealthState` to retain and transfer information between nodes.

Important state fields include:

- `user_question`
- `vehicle_id`
- `supervisor_decision`
- `reported_symptom`
- `affected_system`
- `likely_causes`
- `sensor_keys`
- `sensor_result`
- `service_result`
- `correlation_result`
- `knowledge_result`
- `root_cause_result`
- `recommendation_result`
- `conversation_history`
- `investigation_report`
- `maintenance_ticket`

Streamlit also stores the chat messages and the LangGraph thread ID in `st.session_state`. `MemorySaver` provides graph-level conversation memory for a thread.

The supervisor receives the most recent conversation turns, and every graph route appends the final assistant response to `conversation_history`. Conversation history is limited to the latest 20 messages to keep prompts bounded.

## Input Validation and Edge Cases

The project handles these cases:

- Missing vehicle ID is rejected by database tools.
- Unknown vehicle IDs are rejected when they do not match the demo sensor vehicle.
- Missing RAG search queries are rejected.
- Missing maintenance-ticket parameters are rejected.
- Ticket creation requires explicit approval.
- Missing sensor values do not produce fabricated readings.
- Missing matching sensors are reported as unavailable evidence.
- Unknown or unrelated questions do not force cooling or oil conclusions.
- Supervisor LLM hypotheses are kept separate and marked as unconfirmed.
- Missing or unavailable evidence produces an inspection-needed result instead of a confirmed diagnosis.
- Streamlit displays unexpected workflow errors in the chat interface.

## Testing

Run the test suite with:

```powershell
pytest -q
```

The tests cover symptom detection, sensor filtering, unknown vehicles, ticket preparation, AC-noise handling, and preventing unsupported supervisor guesses from becoming sensor findings.

## Safety Limitations

This project uses simulated sensor data and maintenance guides for demonstration. It does not replace diagnosis by a qualified automotive technician. Root-cause findings are possible causes based on available evidence, and unsafe or uncertain conditions should be inspected before continued driving.

## Project Requirement Coverage

| Requirement | Implementation in this project |
|---|---|
| Understand and decide | `agents/supervisor.py` uses an LLM to classify the question, choose an action, identify the affected system, and determine whether investigation or a tool is needed. |
| At least 3 working tools | The project provides `sensor_lookup`, `knowledge_search`, `ticket_lookup`, plus sensor, service-history, and ticket database tools. |
| Select tool and pass parameters | `agents/tool_agent.py` reads the LLM tool call, validates tool arguments, overrides `ticket_lookup.vehicle_id` with the selected vehicle ID, and executes the selected LangChain tool. |
| LangGraph workflow | `workflow/multi_agent_graph.py` registers nodes and conditional edges for supervisor routing and the complete investigation pipeline. |
| Maintain conversation state | `CarHealthState` stores shared workflow data, `MemorySaver` retains the LangGraph thread, and Streamlit retains chat messages in `st.session_state`. |
| Validate and handle edge cases | Tools validate missing values, sensor and vehicle mismatch cases, ticket approval, unknown routes, unavailable evidence, and application exceptions. |

Demo Link:
https://app.screencastify.com/watch/wfCA1tJs0oqjahnxPEPY
