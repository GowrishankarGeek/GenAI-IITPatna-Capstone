
import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# Find project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load API key from .env
load_dotenv(PROJECT_ROOT / ".env")


def get_llm():

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is missing in the .env file"
        )

    model_name = os.getenv(
        "OPENAI_MODEL",
        "gpt-4.1-mini"
    )

    llm = ChatOpenAI(
        model=model_name,
        temperature=0,
        api_key=api_key
    )

    return llm
if __name__ == "__main__":

    llm = get_llm()

    response = llm.invoke(
        "Explain why a car engine may overheat in simple words."
    )

    print("\n===== OPENAI LLM RESPONSE =====")
    print(response.content)