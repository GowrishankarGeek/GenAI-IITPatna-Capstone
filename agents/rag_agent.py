
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rag.retriever import search_knowledge


def investigate_knowledge(query):

    results = search_knowledge(query)

    return {
        "question": query,
        "total_results": len(results),
        "knowledge": results
    }


if __name__ == "__main__":

    question = "What can cause engine overheating?"

    result = investigate_knowledge(question)

    print("\n===== RAG KNOWLEDGE AGENT =====")
    print("Question:", result["question"])
    print("Total results:", result["total_results"])

    for index, item in enumerate(result["knowledge"], start=1):
        print(f"\nResult {index}")
        print("Source:", item["source"])
        print("Information:", item["content"])
