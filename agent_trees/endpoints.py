from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

from agent_trees import process_message
from agent_trees.core.logger import api_logger as logger

app = FastAPI(title="Agent Trees API", version="1.0.0")


class MessageRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class MessageResponse(BaseModel):
    session_id: str
    response: str


@app.post("/process", response_model=MessageResponse)
async def process_user_message(request: MessageRequest):
    """Process a user message through the agent system."""
    try:
        session_id, response = await process_message(
            request.message, request.session_id
        )
        return MessageResponse(session_id=session_id, response=response)
    except Exception as e:
        logger.error(f"Error processing message: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
