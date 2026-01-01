import os
import json
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.beta.assistant import Assistant

# Load environment variables
load_dotenv()

# Import the existing retrieval functions from retrieve.py
import sys
import importlib.util

# Load the retrieve.py module to access its functions
spec = importlib.util.spec_from_file_location("retrieve", os.path.join(os.path.dirname(__file__), "retrieve.py"))
retrieve_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retrieve_module)

# Now we can use functions from retrieve.py
initialize_qdrant_client = retrieve_module.initialize_qdrant_client
search_similar_chunks = retrieve_module.search_similar_chunks

# Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

class SimpleRAGAgent:
    """
    A simple RAG agent that uses OpenAI's Assistants API and calls existing retrieval functions.
    """

    def __init__(self, reuse_assistant=True):
        # Initialize OpenAI client
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not set in .env file")

        self.openai_client = OpenAI(api_key=OPENAI_API_KEY)

        # Initialize Qdrant client using existing function
        self.qdrant_client = initialize_qdrant_client()
        if not self.qdrant_client:
            raise ValueError("Failed to initialize Qdrant client")

        # Create or reuse an assistant with tool capabilities
        if reuse_assistant:
            # For API usage, we'll create a single assistant and reuse it
            # In a real application, you might want to cache this at the application level
            self.assistant = self.openai_client.beta.assistants.create(
                name="RAG Book Assistant",
                instructions=(
                    "You are a helpful assistant that answers questions based on retrieved content from a knowledge base. "
                    "Always base your answers on the information provided in the retrieved content. "
                    "If the retrieved content doesn't contain the information needed to answer a question, "
                    "clearly state that the information is not available in the knowledge base. "
                    "Be concise but thorough in your responses."
                ),
                model="gpt-4-turbo",  # Using GPT-4 Turbo for better reasoning
                tools=[self.create_retrieve_content_tool_definition()]
            )
        else:
            # Create a new assistant if needed
            self.assistant = self.openai_client.beta.assistants.create(
                name="RAG Book Assistant",
                instructions=(
                    "You are a helpful assistant that answers questions based on retrieved content from a knowledge base. "
                    "Always base your answers on the information provided in the retrieved content. "
                    "If the retrieved content doesn't contain the information needed to answer a question, "
                    "clearly state that the information is not available in the knowledge base. "
                    "Be concise but thorough in your responses."
                ),
                model="gpt-4-turbo",  # Using GPT-4 Turbo for better reasoning
                tools=[self.create_retrieve_content_tool_definition()]
            )

        print("RAG Agent initialized successfully with Assistants API!")

    def retrieve_content(self, query: str, top_k: int = 5) -> str:
        """
        Retrieve content from the knowledge base using existing search logic.
        """
        results = search_similar_chunks(self.qdrant_client, query, top_k)

        if not results:
            return "No relevant content found in the knowledge base."

        # Format the retrieved content for the LLM
        formatted_content = []
        for i, result in enumerate(results, 1):
            formatted_content.append(
                f"Document {i} (Score: {result['score']:.4f}):\n"
                f"Source: {result['source_title']} ({result['source_url']})\n"
                f"Content: {result['text']}\n"
            )

        return "\n".join(formatted_content)

    def create_retrieve_content_tool_definition(self):
        """
        Define the tool schema for OpenAI Assistants API.
        """
        return {
            "type": "function",
            "function": {
                "name": "retrieve_content",
                "description": "Retrieve relevant content from the knowledge base based on the user's query",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The search query to find relevant content in the knowledge base"
                        },
                        "top_k": {
                            "type": "integer",
                            "description": "Number of top results to retrieve (default: 5)",
                            "default": 5
                        }
                    },
                    "required": ["query"]
                }
            }
        }

    def chat(self, user_message: str, max_tokens: int = 1000, temperature: float = 0.7):
        """
        Main chat function that processes user input and generates responses using retrieved content.
        Creates a new thread for each conversation to ensure isolation.
        """
        # Create a new thread for this conversation
        thread = self.openai_client.beta.threads.create()

        # Add user message to the thread
        self.openai_client.beta.threads.messages.create(
            thread_id=thread.id,
            role="user",
            content=user_message
        )

        # Run the assistant
        run = self.openai_client.beta.threads.runs.create(
            thread_id=thread.id,
            assistant_id=self.assistant.id,
            max_tokens=max_tokens,
            temperature=temperature
        )

        # Wait for the run to complete and handle tool calls
        while True:
            run_status = self.openai_client.beta.threads.runs.retrieve(
                thread_id=thread.id,
                run_id=run.id
            )

            if run_status.status == "completed":
                break
            elif run_status.status == "requires_action":
                # Handle tool calls
                tool_outputs = []
                for tool_call in run_status.required_action.submit_tool_outputs.tool_calls:
                    if tool_call.function.name == "retrieve_content":
                        # Parse the arguments
                        args = json.loads(tool_call.function.arguments)
                        query = args.get("query")
                        top_k = args.get("top_k", 5)

                        # Execute the tool using existing retrieval logic
                        retrieved_content = self.retrieve_content(query, top_k)

                        # Add the tool output
                        tool_outputs.append({
                            "tool_call_id": tool_call.id,
                            "output": retrieved_content
                        })

                # Submit tool outputs
                self.openai_client.beta.threads.runs.submit_tool_outputs(
                    thread_id=thread.id,
                    run_id=run.id,
                    tool_outputs=tool_outputs
                )
            else:
                import time
                time.sleep(0.5)  # Wait before checking again

        # Get the latest messages from the thread
        messages = self.openai_client.beta.threads.messages.list(
            thread_id=thread.id,
            order="desc",
            limit=1
        )

        # Clean up the thread after getting the response (optional, depending on your needs)
        # self.openai_client.beta.threads.delete(thread.id)

        if messages.data:
            # Return the content of the latest assistant message
            message_content = messages.data[0].content[0]
            if hasattr(message_content, 'text'):
                return message_content.text.value
            else:
                return str(message_content)
        else:
            return "No response generated."

    def run_conversation(self, initial_query: str):
        """
        Run a complete conversation with the agent, including follow-up queries.
        """
        print("🤖 RAG Agent initialized with Assistants API. Starting conversation...")
        print("="*60)

        # Process the initial query
        response = self.chat(initial_query)
        print(f"Assistant: {response}")

        # Continue with follow-up queries
        while True:
            user_input = input("\nYour follow-up question (or 'quit' to exit): ").strip()

            if user_input.lower() in ['quit', 'exit', 'q']:
                print("Ending conversation. Goodbye!")
                break

            if not user_input:
                continue

            # Get response from agent
            response = self.chat(user_input)
            print(f"Assistant: {response}")


def main():
    """
    Main function to run the RAG agent.
    """
    print("🤖 Initializing RAG Agent with OpenAI Assistants API and existing retrieval pipeline...")

    try:
        agent = SimpleRAGAgent()
        print("✅ RAG Agent initialized successfully!")

        # Example usage
        initial_query = input("Enter your initial query: ").strip()
        if initial_query:
            agent.run_conversation(initial_query)
        else:
            print("No query provided. Using a default example...")
            agent.run_conversation("What is the main topic of the book?")

    except Exception as e:
        print(f"❌ Error initializing RAG Agent: {e}")
        print("Make sure all required environment variables are set in your .env file:")
        print("- OPENAI_API_KEY")
        print("- COHERE_API_KEY")
        print("- QDRANT_URL (default: http://localhost:6333)")


if __name__ == "__main__":
    main()