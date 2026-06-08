# AI-Powered Knowledge Assistant

This repository contains a FastAPI backend and a React frontend for an AI assistant that lets users upload documents, ask questions about their contents, and track conversation history.

## Features

- User registration and JWT login
- Document upload for PDF, DOCX, TXT files
- Document storage with per-user access control
- Vector search using ChromaDB and Sentence Transformers
- AI answers generated with Gemini (via `google-generativeai`)
- Conversation history for each user
- Analytics dashboard with document, question and user activity
- Docker setup for backend and MySQL

## Backend Setup

1. Install Python dependencies:

```bash
pip install -r requirements.txt
```

2. Configure `.env` with your database and Gemini credentials:

```env
DATABASE_URL=sqlite:///./knowledge_assistant.db
JWT_SECRET=supersecretkey
GEMINI_API_KEY=your_api_key_here
# Optional: force a specific Gemini model if you have access
# GEMINI_MODEL=models/gemini-3.1-flash-lite
```

3. Start the backend service:

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Frontend Setup

1. Install frontend dependencies:

```bash
cd frontend
npm install
```

2. Start the React development server:

```bash
npm run dev
```

3. Open `http://localhost:5173`

## Docker Setup

Run the full stack with Docker Compose:

```bash
docker-compose up --build
```

This starts:
- MySQL on port `3306`
- FastAPI backend on port `8000`

## API Endpoints

### Authentication

- `POST /auth/register`
  - Request: `{ "name": "...", "email": "...", "password": "..." }`
  - Response: `{ "access_token": "...", "token_type": "bearer" }`

- `POST /auth/login`
  - Request: `{ "email": "...", "password": "..." }`
  - Response: `{ "access_token": "...", "token_type": "bearer" }`

### Documents

- `POST /documents/upload`
  - `multipart/form-data` with `file`
  - Authenticated user only

- `GET /documents`
  - Returns user documents

- `DELETE /documents/{id}`
  - Deletes the user's document and vector data

### Chat

- `POST /chat/ask`
  - Request: `{ "question": "..." }`
  - Returns AI answer and matching source snippets

- `GET /chat/history`
  - Returns conversation history for the user

### Analytics

- `GET /analytics`
  - Returns totals, recent conversations, and most active users

## Architecture Overview

- `backend/main.py` registers route modules and enables CORS for the React app.
- `backend/auth.py` handles JWT authentication and password hashing.
- `backend/models.py` defines `User`, `Document`, and `Conversation` tables.
- `backend/document_parser.py` extracts text from PDF, DOCX, and TXT files.
- `backend/rag.py` stores document chunks in ChromaDB and performs semantic search.
- `backend/routes/` contains modular FastAPI endpoints.
- `frontend/` includes a Vite-powered React application for login, uploads, chat, history, and analytics.

## AI Workflow

1. User uploads a document.
2. Backend parses the file and splits text into chunks.
3. Each chunk is embedded with `sentence-transformers` and stored in ChromaDB.
4. User asks a question via `/chat/ask`.
5. The backend retrieves the most relevant chunks for that user.
6. The relevant text is sent to Gemini to generate an answer with source references.

## Notes

- Ensure `GEMINI_API_KEY` is set in `.env` before using the AI chat feature.
- Document uploads are stored in `backend/uploads/`.
- Chroma vector data is persisted under `./chroma_db`.
