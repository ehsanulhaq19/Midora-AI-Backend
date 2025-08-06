# app/api/v1/endpoints/chat_persistence.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field
from app.core.database import get_db
from app.services.chat_persistence_service import ChatPersistenceService
from app.services.auth import get_current_user  # Assuming you have auth

router = APIRouter()


# Pydantic models for request/response
class MessageCreate(BaseModel):
    role: str = Field(..., pattern="^(user|assistant|system)$")  # FIXED: Changed regex to pattern
    content: str = Field(..., min_length=1, max_length=10000)


class MessageResponse(BaseModel):
    id: int
    session_id: str
    role: str
    content: str
    created_at: str
    message_order: int

    class Config:
        from_attributes = True


class SessionCreate(BaseModel):
    model_name: Optional[str] = None
    title: Optional[str] = None


class SessionUpdate(BaseModel):
    title: Optional[str] = None
    model_name: Optional[str] = None


class SessionResponse(BaseModel):
    id: str
    user_id: str
    title: Optional[str]
    model_name: Optional[str]
    created_at: str
    updated_at: str
    message_count: int = 0

    class Config:
        from_attributes = True


class SessionWithMessages(SessionResponse):
    messages: List[MessageResponse] = []


class BatchMessagesCreate(BaseModel):
    messages: List[MessageCreate]


class UserStats(BaseModel):
    total_sessions: int
    total_messages: int
    favorite_model: str


# Endpoints
@router.post("/sessions", response_model=SessionResponse)
async def create_session(
        session_data: SessionCreate,
        db: Session = Depends(get_db),
        current_user: dict = Depends(get_current_user)
):
    """Create a new chat session"""
    service = ChatPersistenceService(db)

    try:
        session = service.create_session(
            user_id=current_user["id"],
            model_name=session_data.model_name,
            title=session_data.title
        )

        return SessionResponse(
            id=session.id,
            user_id=session.user_id,
            title=session.title,
            model_name=session.model_name,
            created_at=session.created_at.isoformat(),
            updated_at=session.updated_at.isoformat(),
            message_count=0
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create session: {str(e)}"
        )


@router.get("/sessions", response_model=List[SessionResponse])
async def get_user_sessions(
        limit: int = 50,
        offset: int = 0,
        db: Session = Depends(get_db),
        current_user: dict = Depends(get_current_user)
):
    """Get all chat sessions for current user"""
    service = ChatPersistenceService(db)

    try:
        sessions = service.get_user_sessions(
            user_id=current_user["id"],
            limit=limit,
            offset=offset
        )

        response = []
        for session in sessions:
            response.append(SessionResponse(
                id=session.id,
                user_id=session.user_id,
                title=session.title,
                model_name=session.model_name,
                created_at=session.created_at.isoformat(),
                updated_at=session.updated_at.isoformat(),
                message_count=len(session.messages)
            ))

        return response
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch sessions: {str(e)}"
        )


@router.get("/sessions/{session_id}", response_model=SessionWithMessages)
async def get_session_with_messages(
        session_id: str,
        db: Session = Depends(get_db),
        current_user: dict = Depends(get_current_user)
):
    """Get a specific session with all messages"""
    service = ChatPersistenceService(db)

    try:
        session = service.get_session_with_messages(session_id, current_user["id"])

        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )

        messages = [
            MessageResponse(
                id=msg.id,
                session_id=msg.session_id,
                role=msg.role.value,
                content=msg.content,
                created_at=msg.created_at.isoformat(),
                message_order=msg.message_order
            )
            for msg in session.messages
        ]

        return SessionWithMessages(
            id=session.id,
            user_id=session.user_id,
            title=session.title,
            model_name=session.model_name,
            created_at=session.created_at.isoformat(),
            updated_at=session.updated_at.isoformat(),
            message_count=len(messages),
            messages=messages
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch session: {str(e)}"
        )


@router.post("/sessions/{session_id}/messages", response_model=MessageResponse)
async def save_message(
        session_id: str,
        message_data: MessageCreate,
        db: Session = Depends(get_db),
        current_user: dict = Depends(get_current_user)
):
    """Save a single message to a session"""
    service = ChatPersistenceService(db)

    try:
        # Verify session belongs to user
        session = service.get_session_with_messages(session_id, current_user["id"])
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )

        message = service.save_message(
            session_id=session_id,
            role=message_data.role,
            content=message_data.content
        )

        return MessageResponse(
            id=message.id,
            session_id=message.session_id,
            role=message.role.value,
            content=message.content,
            created_at=message.created_at.isoformat(),
            message_order=message.message_order
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save message: {str(e)}"
        )


@router.post("/sessions/{session_id}/messages/batch", response_model=List[MessageResponse])
async def save_messages_batch(
        session_id: str,
        batch_data: BatchMessagesCreate,
        db: Session = Depends(get_db),
        current_user: dict = Depends(get_current_user)
):
    """Save multiple messages at once"""
    service = ChatPersistenceService(db)

    try:
        # Verify session belongs to user
        session = service.get_session_with_messages(session_id, current_user["id"])
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )

        messages_data = [
            {"role": msg.role, "content": msg.content}
            for msg in batch_data.messages
        ]

        saved_messages = service.save_messages_batch(session_id, messages_data)

        return [
            MessageResponse(
                id=msg.id,
                session_id=msg.session_id,
                role=msg.role.value,
                content=msg.content,
                created_at=msg.created_at.isoformat(),
                message_order=msg.message_order
            )
            for msg in saved_messages
        ]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save messages: {str(e)}"
        )


# V-- UPDATE THIS LINE FROM .put to .patch --V
@router.patch("/sessions/{session_id}", response_model=SessionResponse)
async def update_session(
        session_id: str,
        session_data: SessionUpdate,
        db: Session = Depends(get_db),
        current_user: dict = Depends(get_current_user)
):
    """Update session details"""
    service = ChatPersistenceService(db)

    try:
        session = service.update_session(
            session_id=session_id,
            user_id=current_user["id"],
            title=session_data.title,
            model_name=session_data.model_name
        )

        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )

        return SessionResponse(
            id=session.id,
            user_id=session.user_id,
            title=session.title,
            model_name=session.model_name,
            created_at=session.created_at.isoformat(),
            updated_at=session.updated_at.isoformat(),
            message_count=len(session.messages)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update session: {str(e)}"
        )


@router.delete("/sessions/{session_id}")
async def delete_session(
        session_id: str,
        db: Session = Depends(get_db),
        current_user: dict = Depends(get_current_user)
):
    """Delete a chat session"""
    service = ChatPersistenceService(db)

    try:
        success = service.delete_session(session_id, current_user["id"])

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )

        return {"message": "Session deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete session: {str(e)}"
        )


@router.get("/stats", response_model=UserStats)
async def get_user_stats(
        db: Session = Depends(get_db),
        current_user: dict = Depends(get_current_user)
):
    """Get user's chat statistics"""
    service = ChatPersistenceService(db)

    try:
        stats = service.get_user_stats(current_user["id"])
        return UserStats(**stats)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch stats: {str(e)}"
        )