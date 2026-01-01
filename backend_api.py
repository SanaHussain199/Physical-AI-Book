from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add the project root to the path to import agent.py
sys.path.append(os.path.dirname(__file__))

# Import the RAG agent from agent.py
from agent import SimpleRAGAgent

app = FastAPI(
    title="RAG Agent API",
    description="API for RAG Agent with retrieval capabilities",
    version="1.0.0"
)

# Request model
class QueryRequest(BaseModel):
    query: str
    conversation_id: Optional[str] = None
    max_tokens: Optional[int] = 1000
    temperature: Optional[float] = 0.7

# Response model
class QueryResponse(BaseModel):
    response: str
    conversation_id: Optional[str] = None
    success: bool = True
    error: Optional[str] = None

# We don't need to store agents since each query creates a new thread
# The conversation_id is just for frontend tracking if needed

@app.get("/")
def read_root():
    return {"message": "RAG Agent API is running!"}

@app.post("/query", response_model=QueryResponse)
async def query_agent(request: QueryRequest):
    """
    Query the RAG agent with user input and return the response.
    Each query creates a new thread to ensure conversation isolation.
    """
    try:
        # Create a new agent instance for each query
        # Each call to agent.chat() creates its own thread for isolation
        agent = SimpleRAGAgent(reuse_assistant=True)  # Reuse the same assistant but create new threads

        # Call the agent's chat method
        response = agent.chat(
            user_message=request.query,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )

        return QueryResponse(
            response=response,
            conversation_id=request.conversation_id
        )

    except Exception as e:
        error_msg = f"Error processing query: {str(e)}"
        print(error_msg)  # Log the error
        return QueryResponse(
            response="Sorry, I encountered an error processing your request.",
            conversation_id=request.conversation_id,
            success=False,
            error=error_msg
        )

@app.get("/health")
async def health_check():
    """
    Health check endpoint to verify the API is running.
    """
    return {"status": "healthy", "service": "RAG Agent API"}

# Optional: Endpoint to clear conversation history
@app.delete("/conversation/{conversation_id}")
async def clear_conversation(conversation_id: str):
    """
    Clear a specific conversation from memory.
    """
    if conversation_id in active_agents:
        del active_agents[conversation_id]
        return {"message": f"Conversation {conversation_id} cleared"}
    else:
        raise HTTPException(status_code=404, detail="Conversation not found")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)