from fastapi import APIRouter, Depends
from sqlalchemy import func, desc
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import Document, Conversation, User

router = APIRouter()

@router.get("/")
def analytics(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    total_documents = db.query(func.count(Document.id)).scalar() or 0
    total_questions = db.query(func.count(Conversation.id)).scalar() or 0

    recent_conversations = (
        db.query(Conversation)
        .order_by(Conversation.created_at.desc())
        .limit(5)
        .all()
    )

    active_users = (
        db.query(User.name, func.count(Conversation.id).label("questions"))
        .join(Conversation, Conversation.user_id == User.id)
        .group_by(User.id)
        .order_by(desc("questions"))
        .limit(5)
        .all()
    )

    return {
        "total_documents": total_documents,
        "total_questions": total_questions,
        "recent_conversations": [
            {
                "id": convo.id,
                "user": convo.user.name if convo.user else None,
                "question": convo.question,
                "answer": convo.answer,
                "created_at": convo.created_at,
            }
            for convo in recent_conversations
        ],
        "most_active_users": [
            {"name": row.name, "questions": row.questions}
            for row in active_users
        ],
    }
