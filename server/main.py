"""
Main FastAPI server for the RAG chatbot application.
Provides REST API endpoints for chat and feedback functionality.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
from datetime import datetime

from database import Database

# Rating constants
RATING_THUMBS_UP = "thumbs_up"
RATING_THUMBS_DOWN = "thumbs_down"

# Follow-up prompt template
FOLLOW_UP_PROMPT = "抱歉，请问我的回答有什么问题？能告诉我哪里不够清楚或不准确吗？"

app = FastAPI(title="RAG Chatbot API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: In production, restrict to specific domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
db = Database()


class MessageRequest(BaseModel):
    """Request model for sending a message."""
    content: str
    session_id: Optional[str] = None


class FeedbackRequest(BaseModel):
    """Request model for submitting feedback."""
    message_id: int
    rating: str  # "thumbs_up" or "thumbs_down"
    user_feedback: Optional[str] = None


class MessageResponse(BaseModel):
    """Response model for a message."""
    id: int
    role: str
    content: str
    timestamp: str


class FeedbackResponse(BaseModel):
    """Response model for feedback submission."""
    success: bool
    feedback_id: int
    follow_up_message: Optional[MessageResponse] = None


def answer_agent(prompt: str, context: str = "") -> str:
    """
    Mock answer agent that generates responses.
    In production, this would call the actual DART API.
    
    Args:
        prompt: The user's question or the follow-up prompt
        context: Optional context for the response
        
    Returns:
        Generated response text
    """
    # This is a mock implementation
    # In production, integrate with the DART API
    if "追问" in context or "follow" in context.lower():
        return FOLLOW_UP_PROMPT
    
    return f"这是对'{prompt}'的回答。(这是一个模拟回答，实际应该调用DART API)"


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "RAG Chatbot API", "version": "1.0.0"}


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/api/chat", response_model=MessageResponse)
async def chat(request: MessageRequest):
    """
    Handle chat messages.
    
    Args:
        request: Message request containing user input
        
    Returns:
        Assistant's response message
    """
    try:
        # Store user message
        user_message_id = db.add_message(
            role="user",
            content=request.content,
            session_id=request.session_id
        )
        
        # Generate response using answer agent
        response_content = answer_agent(request.content)
        
        # Store assistant message
        assistant_message_id = db.add_message(
            role="assistant",
            content=response_content,
            session_id=request.session_id
        )
        
        # Get the stored message to return
        message = db.get_message_by_id(assistant_message_id)
        
        return MessageResponse(
            id=message["id"],
            role=message["role"],
            content=message["content"],
            timestamp=message["timestamp"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/feedback", response_model=FeedbackResponse)
async def submit_feedback(request: FeedbackRequest):
    """
    Handle feedback submission.
    
    When a user clicks thumbs down, the system will:
    1. Store the feedback
    2. Generate a follow-up question asking what went wrong
    3. Store the follow-up as a new assistant message
    4. Return the follow-up message to be displayed
    
    Args:
        request: Feedback request containing message ID and rating
        
    Returns:
        Feedback response with optional follow-up message
    """
    try:
        # Validate rating
        if request.rating not in [RATING_THUMBS_UP, RATING_THUMBS_DOWN]:
            raise HTTPException(
                status_code=400,
                detail=f"Rating must be '{RATING_THUMBS_UP}' or '{RATING_THUMBS_DOWN}'"
            )
        
        # Get the original message to check if it exists
        original_message = db.get_message_by_id(request.message_id)
        if not original_message:
            raise HTTPException(status_code=404, detail="Message not found")
        
        # Store the feedback
        feedback_id = db.add_feedback(
            message_id=request.message_id,
            rating=request.rating,
            user_feedback=request.user_feedback
        )
        
        follow_up_message = None
        
        # If thumbs down, generate and store a follow-up question
        if request.rating == RATING_THUMBS_DOWN:
            # Generate follow-up question using answer agent
            follow_up_content = answer_agent(
                prompt="",
                context="追问用户反馈原因"
            )
            
            # Store the follow-up message with the same session
            follow_up_id = db.add_message(
                role="assistant",
                content=follow_up_content,
                session_id=original_message.get("session_id")
            )
            
            # Get the stored follow-up message
            follow_up_data = db.get_message_by_id(follow_up_id)
            
            follow_up_message = MessageResponse(
                id=follow_up_data["id"],
                role=follow_up_data["role"],
                content=follow_up_data["content"],
                timestamp=follow_up_data["timestamp"]
            )
        
        return FeedbackResponse(
            success=True,
            feedback_id=feedback_id,
            follow_up_message=follow_up_message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/messages", response_model=List[MessageResponse])
async def get_messages(session_id: Optional[str] = None, limit: Optional[int] = 100):
    """
    Get chat message history.
    
    Args:
        session_id: Optional session ID to filter messages
        limit: Maximum number of messages to return
        
    Returns:
        List of messages
    """
    try:
        messages = db.get_messages(session_id=session_id, limit=limit)
        return [
            MessageResponse(
                id=msg["id"],
                role=msg["role"],
                content=msg["content"],
                timestamp=msg["timestamp"]
            )
            for msg in messages
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/feedback/{message_id}")
async def get_message_feedback(message_id: int):
    """
    Get feedback for a specific message.
    
    Args:
        message_id: The message ID
        
    Returns:
        List of feedback records for the message
    """
    try:
        feedback = db.get_feedback(message_id=message_id)
        return feedback
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
