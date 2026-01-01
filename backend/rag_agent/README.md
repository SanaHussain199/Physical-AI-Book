# RAG Agent with OpenAI and Qdrant

This project implements a Retrieval-Augmented Generation (RAG) agent using OpenAI's API, Cohere embeddings, and Qdrant vector database.

## Features

- OpenAI agent with tool-based retrieval capabilities
- Integration with Qdrant for efficient vector similarity search
- Cohere embeddings for semantic search over book content
- Tool function for content retrieval based on user queries
- Support for follow-up queries in conversation context
- Modular, minimal agent setup as requested

## Architecture

The RAG agent follows this workflow:
1. User sends a query to the agent
2. The agent uses OpenAI's function calling to invoke the retrieval tool
3. The retrieval tool queries Qdrant using Cohere embeddings to find relevant content
4. The retrieved content is provided to the OpenAI model
5. The model generates a response based on the retrieved content
6. Follow-up queries maintain conversation context

## Prerequisites

- Python 3.12+
- OpenAI API key
- Cohere API key
- Qdrant instance (local or cloud)

## Setup

1. Install dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```

2. Set up your environment variables in a `.env` file:
   ```env
   OPENAI_API_KEY=your_openai_api_key
   COHERE_API_KEY=your_cohere_api_key
   QDRANT_URL=http://localhost:6333  # or your Qdrant cloud URL
   QDRANT_API_KEY=your_qdrant_api_key  # only needed for cloud instances
   ```

3. Ensure you have content ingested into Qdrant:
   - The agent expects a collection named `docusaurus_docs`
   - Use the existing ingestion pipeline in `backend/main.py` to populate the collection

## Usage

Run the agent interactively:
```bash
python backend/rag_agent.py
```

The agent will:
1. Connect to OpenAI and Qdrant
2. Validate the collection exists
3. Start an interactive conversation session
4. Handle follow-up queries maintaining context

## Agent Components

- `RAGAgent` class: Main agent implementation
- `retrieve_content_tool`: Tool function for Qdrant retrieval
- `chat` method: Handles conversation flow with tool usage
- `run_conversation` method: Interactive conversation loop

## How It Works

The agent uses OpenAI's function calling feature to intelligently decide when to retrieve information from the knowledge base. When a query requires information not available in the model's training data, it automatically calls the `retrieve_content` tool, which:

1. Embeds the user's query using Cohere
2. Performs a similarity search in Qdrant
3. Returns the most relevant document chunks
4. Provides this information to the OpenAI model for response generation

This approach ensures the agent only retrieves information when necessary, making it efficient and focused on relevant content.