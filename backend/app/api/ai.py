import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.ai import AIConversation, AIMessage
from app.models.user import User
from app.schemas.ai import (
    AIChatRequest,
    AIChatResponse,
    AIConversationSchema,
    AIConversationCreate,
    AIMessageSchema,
    CityInsight,
)
from app.ai.assistant import CityAIAssistant
from app.ai.insights import generate_proactive_city_insights

router = APIRouter(prefix="/ai", tags=["AI City Assistant"])


def get_default_user_id(db: Session) -> int:
    admin_user = db.query(User).filter(User.username == "admin").first()
    if admin_user:
        return admin_user.id
    first_user = db.query(User).first()
    return first_user.id if first_user else 1


@router.post("/chat", response_model=AIChatResponse)
async def chat_with_assistant(req: AIChatRequest, db: Session = Depends(get_db)):
    user_id = get_default_user_id(db)

    # Find or create conversation
    conv = None
    if req.conversation_id:
        conv = db.query(AIConversation).filter(AIConversation.id == req.conversation_id).first()

    if not conv:
        # Generate title from prompt
        title_snippet = req.prompt.strip()[:45] + ("..." if len(req.prompt.strip()) > 45 else "")
        conv = AIConversation(
            user_id=user_id,
            title=title_snippet or "Operations Inquiry",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    # 1. Save user message
    user_msg = AIMessage(
        conversation_id=conv.id,
        role="user",
        content=req.prompt,
        created_at=datetime.now(timezone.utc),
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    # 2. Process query via AI Engine
    assistant = CityAIAssistant(db)
    result = await assistant.process_query(prompt=req.prompt, zone_filter=req.zone_filter)

    # 3. Save assistant response
    metadata_payload = {
        "intent": result["query_intent"],
        "sources": result["data_sources_used"],
        "suggested_actions": result["suggested_actions"],
        "suggested_followups": result["suggested_followups"],
    }
    asst_msg = AIMessage(
        conversation_id=conv.id,
        role="assistant",
        content=result["reply"],
        metadata_json=json.dumps(metadata_payload),
        created_at=datetime.now(timezone.utc),
    )
    db.add(asst_msg)

    # Update conversation timestamp
    conv.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(asst_msg)

    return AIChatResponse(
        conversation_id=conv.id,
        user_message_id=user_msg.id,
        assistant_message_id=asst_msg.id,
        reply=result["reply"],
        query_intent=result["query_intent"],
        data_sources_used=result["data_sources_used"],
        structured_data=result.get("structured_data"),
        suggested_actions=result["suggested_actions"],
        suggested_followups=result["suggested_followups"],
    )


@router.get("/conversations", response_model=List[AIConversationSchema])
def list_conversations(skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    convs = (
        db.query(AIConversation)
        .order_by(AIConversation.updated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    result = []
    for c in convs:
        count = db.query(AIMessage).filter(AIMessage.conversation_id == c.id).count()
        result.append(
            AIConversationSchema(
                id=c.id,
                user_id=c.user_id,
                title=c.title,
                created_at=c.created_at,
                updated_at=c.updated_at,
                message_count=count,
            )
        )
    return result


@router.post("/conversations", response_model=AIConversationSchema)
def create_conversation(req: AIConversationCreate, db: Session = Depends(get_db)):
    user_id = get_default_user_id(db)
    conv = AIConversation(
        user_id=user_id,
        title=req.title or "Municipal Intelligence Inquiry",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)

    return AIConversationSchema(
        id=conv.id,
        user_id=conv.user_id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=0,
    )


@router.get("/conversations/{conversation_id}")
def get_conversation_detail(conversation_id: int, db: Session = Depends(get_db)):
    conv = db.query(AIConversation).filter(AIConversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == conv.id)
        .order_by(AIMessage.created_at.asc())
        .all()
    )

    return {
        "conversation": AIConversationSchema(
            id=conv.id,
            user_id=conv.user_id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=len(messages),
        ),
        "messages": [
            AIMessageSchema(
                id=m.id,
                role=m.role,
                content=m.content,
                metadata_json=m.metadata_json,
                created_at=m.created_at,
            )
            for m in messages
        ],
    }


@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: int, db: Session = Depends(get_db)):
    conv = db.query(AIConversation).filter(AIConversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Delete messages first
    db.query(AIMessage).filter(AIMessage.conversation_id == conv.id).delete()
    db.delete(conv)
    db.commit()
    return {"status": "success", "message": f"Conversation {conversation_id} deleted"}


@router.get("/insights", response_model=List[CityInsight])
def get_city_insights(db: Session = Depends(get_db)):
    return generate_proactive_city_insights(db)
