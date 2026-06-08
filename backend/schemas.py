from datetime import datetime
from pydantic import BaseModel, EmailStr
from typing import Optional, List

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class DocumentResponse(BaseModel):
    id: int
    filename: str
    uploaded_at: datetime

    class Config:
        orm_mode = True

class ConversationResponse(BaseModel):
    id: int
    question: str
    answer: str
    created_at: datetime

    class Config:
        orm_mode = True

class QuestionRequest(BaseModel):
    question: str

class SourceReference(BaseModel):
    doc_id: int
    filename: str
    snippet: str

class AnswerResponse(BaseModel):
    answer: str
    sources: List[SourceReference]

class AnalyticsResponse(BaseModel):
    total_documents: int
    total_questions: int
    recent_conversations: List[ConversationResponse]
    most_active_users: List[dict]
