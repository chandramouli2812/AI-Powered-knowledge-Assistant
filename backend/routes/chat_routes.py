from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..rag import search_documents, build_answer
from ..models import Conversation
from ..schemas import ConversationResponse, QuestionRequest, AnswerResponse

router = APIRouter()

@router.post("/ask", response_model=AnswerResponse)
def ask_question(payload: QuestionRequest, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    question = payload.question
    if not question or not question.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Question is required")

    matches = search_documents(question, current_user.id)
    if not matches:
        answer_text = "I could not find relevant information in your uploaded documents."
        return {"answer": answer_text, "sources": []}

    answer_text = build_answer(question, matches)
    conversation = Conversation(
        user_id=current_user.id,
        question=question,
        answer=answer_text,
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    sources = [
        {
            "doc_id": item["metadata"]["doc_id"],
            "filename": item["metadata"]["filename"],
            "snippet": item["document"][:400],
        }
        for item in matches
    ]

    return {"answer": answer_text, "sources": sources}

@router.get("/history", response_model=list[ConversationResponse])
def chat_history(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    conversations = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.created_at.desc())
        .all()
    )
    return conversations
