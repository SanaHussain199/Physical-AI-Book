import asyncio
import json
from agent import SimpleRAGAgent

def test_agent_functionality():
    """
    Test the agent functionality directly to ensure it works.
    """
    print("Testing RAG Agent functionality...")

    try:
        # Initialize the agent
        agent = SimpleRAGAgent(reuse_assistant=True)
        print("SUCCESS: Agent initialized successfully")

        # Test a simple query
        response = agent.chat("What is the main topic of the book?")
        print(f"SUCCESS: Query response: {response[:100]}...")

        return True
    except Exception as e:
        print(f"ERROR: Error testing agent: {e}")
        return False

def test_api_models():
    """
    Test the API request/response models.
    """
    print("\nTesting API models...")

    try:
        from backend_api import QueryRequest, QueryResponse

        # Test request model
        request = QueryRequest(query="Test query", max_tokens=500, temperature=0.7)
        print(f"SUCCESS: Request model created: {request.query}")

        # Test response model
        response = QueryResponse(response="Test response", success=True)
        print(f"SUCCESS: Response model created: {response.response}")

        return True
    except Exception as e:
        print(f"ERROR: Error testing API models: {e}")
        return False

if __name__ == "__main__":
    print("Running end-to-end functionality tests...\n")

    test1 = test_agent_functionality()
    test2 = test_api_models()

    if test1 and test2:
        print("\nSUCCESS: All tests passed! The RAG system is ready for use.")
        print("\nTo start the FastAPI server, run:")
        print("  uvicorn backend_api:app --reload --port 8000")
        print("\nThe API will be available at:")
        print("  GET  / - Health check")
        print("  POST /query - Query the RAG agent")
        print("  GET  /health - Health check")
    else:
        print("\nSome tests failed.")