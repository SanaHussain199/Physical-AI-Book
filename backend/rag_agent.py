import os
import json
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv
from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.http import models
import cohere

# Load environment variables
load_dotenv()

# Configuration constants - matching the existing pipeline
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")  # Only needed for cloud instances
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Extract API key from URL if it's a cloud instance
from urllib.parse import urlparse
parsed_url = urlparse(QDRANT_URL)
is_cloud = parsed_url.scheme == 'https'
api_key = QDRANT_API_KEY if is_cloud else None

# Cohere embedding configuration
COHERE_EMBEDDING_MODEL = "embed-english-v3.0"
COHERE_EMBEDDING_DIMENSION = 1024

# Collection name - same as in main.py
COLLECTION_NAME = "docusaurus_docs"

class RAGAgent:
    def __init__(self):
        # Initialize OpenAI client
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not set in .env file")

        self.openai_client = OpenAI(api_key=OPENAI_API_KEY)

        # Initialize Qdrant client
        self.qdrant_client = QdrantClient(
            url=QDRANT_URL,
            api_key=api_key,
            prefer_grpc=False  # Set to True if using Qdrant Cloud
        )

        # Initialize Cohere client for embeddings
        if not COHERE_API_KEY:
            raise ValueError("COHERE_API_KEY not set in .env file")

        self.cohere_client = cohere.Client(COHERE_API_KEY)

        # Verify collection exists
        try:
            collection_info = self.qdrant_client.get_collection(COLLECTION_NAME)
            print(f"SUCCESS: Collection '{COLLECTION_NAME}' exists with {collection_info.points_count} points")
        except Exception as e:
            print(f"ERROR: Error accessing collection '{COLLECTION_NAME}': {e}")
            raise

    def embed_query(self, query: str) -> Optional[List[float]]:
        """
        Convert a user query text to embedding using Cohere.
        Uses the same model and configuration as the ingestion pipeline.
        """
        try:
            response = self.cohere_client.embed(
                texts=[query],
                model=COHERE_EMBEDDING_MODEL,
                input_type="search_query"  # Using search_query for user queries
            )
            return response.embeddings[0]  # Return the first (and only) embedding
        except Exception as e:
            print(f"Error generating query embedding: {e}")
            return None

    def search_similar_chunks(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Perform top-k similarity search in Qdrant using the query embedding.
        Returns the most relevant text chunks with their metadata and scores.
        """
        # Generate embedding for the query
        query_embedding = self.embed_query(query)
        if query_embedding is None:
            return []

        try:
            # Perform search in Qdrant
            search_results = self.qdrant_client.search(
                collection_name=COLLECTION_NAME,
                query_vector=query_embedding,
                limit=top_k,
                with_payload=True
            )

            # Format results
            results = []
            for result in search_results:
                result_dict = {
                    "text": result.payload.get("text", ""),
                    "score": result.score,
                    "metadata": result.payload,
                    "source_url": result.payload.get("source_url", "N/A"),
                    "chunk_number": result.payload.get("chunk_number", "N/A"),
                    "source_title": result.payload.get("source_title", "N/A")
                }
                results.append(result_dict)

            return results

        except Exception as e:
            print(f"Error performing similarity search: {e}")
            return []

    def retrieve_content_tool(self, query: str, top_k: int = 5) -> str:
        """
        Tool function that retrieves relevant content from the knowledge base.
        This will be registered with the OpenAI agent.
        """
        results = self.search_similar_chunks(query, top_k)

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
        Define the tool schema for OpenAI function calling.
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

    def chat(self, messages: List[Dict[str, str]], max_tokens: int = 1000, temperature: float = 0.7):
        """
        Main chat function that processes user input and generates responses using retrieved content.
        """
        # Add the retrieval tool to the call
        tools = [self.create_retrieve_content_tool_definition()]

        # Make the API call with tools
        response = self.openai_client.chat.completions.create(
            model="gpt-4-turbo",  # Using GPT-4 Turbo for better reasoning
            messages=messages,
            tools=tools,
            tool_choice="auto",  # Let the model decide when to use the tool
            max_tokens=max_tokens,
            temperature=temperature
        )

        # Process the response
        response_message = response.choices[0].message

        # If the model wants to use a tool
        if response_message.tool_calls:
            for tool_call in response_message.tool_calls:
                if tool_call.function.name == "retrieve_content":
                    # Parse the arguments
                    args = json.loads(tool_call.function.arguments)
                    query = args.get("query")
                    top_k = args.get("top_k", 5)

                    # Execute the tool
                    retrieved_content = self.retrieve_content_tool(query, top_k)

                    # Add the tool result to the messages
                    messages.append({
                        "role": "tool",
                        "content": retrieved_content,
                        "tool_call_id": tool_call.id
                    })

            # Make a second call to generate the final response based on tool results
            final_response = self.openai_client.chat.completions.create(
                model="gpt-4-turbo",
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature
            )

            return final_response.choices[0].message.content
        else:
            # If no tool was used, return the direct response
            return response_message.content

    def run_conversation(self, initial_query: str):
        """
        Run a complete conversation with the agent, including follow-up queries.
        """
        print("🤖 RAG Agent initialized. Starting conversation...")
        print("="*60)

        # Initialize conversation history
        conversation_history = [
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant that answers questions based on retrieved content from a knowledge base. "
                    "Always base your answers on the information provided in the retrieved content. "
                    "If the retrieved content doesn't contain the information needed to answer a question, "
                    "clearly state that the information is not available in the knowledge base. "
                    "Be concise but thorough in your responses."
                )
            }
        ]

        # Process the initial query
        conversation_history.append({"role": "user", "content": initial_query})

        response = self.chat(conversation_history)
        print(f"Assistant: {response}")

        conversation_history.append({"role": "assistant", "content": response})

        # Continue with follow-up queries
        while True:
            user_input = input("\nYour follow-up question (or 'quit' to exit): ").strip()

            if user_input.lower() in ['quit', 'exit', 'q']:
                print("Ending conversation. Goodbye!")
                break

            if not user_input:
                continue

            # Add user input to conversation history
            conversation_history.append({"role": "user", "content": user_input})

            # Get response from agent
            response = self.chat(conversation_history)
            print(f"Assistant: {response}")

            # Add assistant response to conversation history
            conversation_history.append({"role": "assistant", "content": response})


def main():
    """
    Main function to run the RAG agent.
    """
    print("Initializing RAG Agent with OpenAI and Qdrant integration...")

    try:
        agent = RAGAgent()
        print("SUCCESS: RAG Agent initialized successfully!")

        # Example usage
        initial_query = input("Enter your initial query: ").strip()
        if initial_query:
            agent.run_conversation(initial_query)
        else:
            print("No query provided. Using a default example...")
            agent.run_conversation("What is the main topic of the book?")

    except Exception as e:
        print(f"ERROR: Error initializing RAG Agent: {e}")
        print("Make sure all required environment variables are set in your .env file:")
        print("- OPENAI_API_KEY")
        print("- COHERE_API_KEY")
        print("- QDRANT_URL (default: http://localhost:6333)")


if __name__ == "__main__":
    main()