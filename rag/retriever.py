
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

PROJECT_ROOT = Path(__file__).resolve().parent.parent
VECTOR_DB_DIR = PROJECT_ROOT / "data" / "chroma_db"

load_dotenv(PROJECT_ROOT / ".env")


def get_vector_store():

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise ValueError("OPENAI_API_KEY is missing in .env")

    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        api_key=api_key
    )

    vector_store = Chroma(
        collection_name="car_maintenance_knowledge",
        embedding_function=embeddings,
        persist_directory=str(VECTOR_DB_DIR)
    )

    return vector_store


def search_knowledge(query):

    if not query or not isinstance(query, str):
        raise ValueError("A valid search question is required.")

    vector_store = get_vector_store()

    results = vector_store.similarity_search(
        query,
        k=3
    )

    knowledge = []

    for document in results:
        knowledge.append({
            "content": document.page_content,
            "source": document.metadata.get("source", "Unknown")
        })

    return knowledge


if __name__ == "__main__":

    question = "What can cause engine overheating?"

    results = search_knowledge(question)

    print("\n===== RAG KNOWLEDGE SEARCH =====")
    print("Question:", question)

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Source:", result["source"])
        print("Content:", result["content"])
