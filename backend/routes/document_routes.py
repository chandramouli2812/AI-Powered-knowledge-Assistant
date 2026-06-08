import os
from uuid import uuid4
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..document_parser import extract_text
from ..models import Document
from ..rag import store_document, delete_document_vectors
from ..schemas import DocumentResponse

router = APIRouter()

UPLOAD_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "uploads"))
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    stored_filename = f"{uuid4().hex}_{file.filename}"
    destination = os.path.abspath(os.path.join(UPLOAD_DIR, stored_filename))

    with open(destination, "wb") as buffer:
        buffer.write(await file.read())

    text = extract_text(destination)
    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded document contains no readable text.",
        )

    document = Document(
        filename=file.filename,
        stored_filename=stored_filename,
        user_id=current_user.id,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    store_document(text, document.id, current_user.id, file.filename)

    return document

@router.get("/", response_model=list[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    documents = db.query(Document).filter(Document.user_id == current_user.id).order_by(Document.uploaded_at.desc()).all()
    return documents

@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    document = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    delete_document_vectors(document.id)
    stored_path = os.path.abspath(os.path.join(UPLOAD_DIR, document.stored_filename))
    if os.path.exists(stored_path):
        os.remove(stored_path)

    db.delete(document)
    db.commit()
    return {"detail": "Document deleted"}