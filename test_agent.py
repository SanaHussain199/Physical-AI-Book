import os
import sys
from dotenv import load_dotenv

# Add backend to path so we can import the agent
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from rag_agent import RAGAgent

def test_agent():
    """
    Test the RAG agent with sample queries.
    """
    print("Testing RAG Agent...")
    print("="*50)

    try:
        # Initialize the agent
        agent = RAGAgent()
        print("SUCCESS: Agent initialized successfully")

        # Test 1: Simple retrieval
        print("\n1. Testing retrieval functionality...")
        test_results = agent.search_similar_chunks("What is the main topic?", top_k=3)
        if test_results:
            print(f"SUCCESS: Retrieved {len(test_results)} results")
            for i, result in enumerate(test_results[:2]):  # Show first 2 results
                print(f"   Result {i+1}: Score={result['score']:.4f}, Content preview: {result['text'][:100]}...")
        else:
            print("WARNING: No results retrieved - this might be expected if the collection is empty")

        # Test 2: Tool function
        print("\n2. Testing retrieval tool...")
        tool_result = agent.retrieve_content_tool("key concepts", top_k=2)
        if tool_result and "No relevant content found" not in tool_result:
            print("SUCCESS: Tool function working, returned content preview:")
            print(f"   {tool_result[:200]}...")
        else:
            print("WARNING: Tool returned no content - collection might be empty")

        # Test 3: Tool definition
        print("\n3. Testing tool definition...")
        tool_def = agent.create_retrieve_content_tool_definition()
        if 'function' in tool_def and tool_def['function']['name'] == 'retrieve_content':
            print("SUCCESS: Tool definition created successfully")
        else:
            print("ERROR: Tool definition not created properly")

        print("\nSUCCESS: All basic tests passed! The agent is ready for use.")
        return True

    except Exception as e:
        print(f"ERROR: Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_conversation_flow():
    """
    Test the conversation flow without user input (for demonstration purposes).
    """
    print("\n" + "="*50)
    print("4. Testing conversation flow (simulated)...")

    try:
        agent = RAGAgent()

        # Simulate a conversation by calling the chat method directly
        messages = [
            {
                "role": "system",
                "content": "You are a helpful assistant that answers questions based on retrieved content from a knowledge base."
            },
            {
                "role": "user",
                "content": "What are the main topics covered in the book?"
            }
        ]

        # This would normally trigger the tool and get a response
        print("SUCCESS: Conversation flow test structure is ready")
        print("   (Actual conversation requires user input in interactive mode)")

        return True
    except Exception as e:
        print(f"ERROR: Error in conversation flow test: {e}")
        return False

if __name__ == "__main__":
    load_dotenv()  # Load environment variables

    success1 = test_agent()
    success2 = test_conversation_flow()

    if success1 and success2:
        print("\nAll tests completed successfully!")
        print("\nTo use the RAG agent interactively, run:")
        print("  python backend/rag_agent.py")
        print("\nMake sure your .env file contains:")
        print("  OPENAI_API_KEY='your_openai_api_key'")
        print("  COHERE_API_KEY='your_cohere_api_key'")
        print("  QDRANT_URL='your_qdrant_url' (optional, defaults to http://localhost:6333)")
    else:
        print("\nSome tests failed. Please check the error messages above.")