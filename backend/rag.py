import os
from typing import List
import chromadb
from sentence_transformers import SentenceTransformer
import google.generativeai as genai
from dotenv import load_dotenv


def split_text(text: str, chunk_size: int = 800, chunk_overlap: int = 150) -> List[str]:
    text = text.strip()
    if not text:
        return []

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)
        chunk = text[start:end]

        if end < text_length:
            separator_positions = [chunk.rfind(sep) for sep in ["\n", ". ", "? ", "! ", ", ", " "]]
            split_pos = max(separator_positions)
            if split_pos > chunk_size // 2:
                end = start + split_pos + 1
                chunk = text[start:end]

        chunks.append(chunk.strip())
        start = max(end - chunk_overlap, end)

    return chunks


load_dotenv()
CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_db")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection("documents")

embedding_model = SentenceTransformer("all-MiniLM-L6-v2")


def store_document(text: str, doc_id: int, user_id: int, filename: str) -> None:
    chunks = [chunk for chunk in split_text(text, chunk_size=800, chunk_overlap=150) if chunk]
    if not chunks:
        return

    embeddings = embedding_model.encode(chunks).tolist()
    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    metadatas = [
        {"doc_id": doc_id, "user_id": user_id, "filename": filename}
        for _ in chunks
    ]

    collection.add(
        ids=ids,
        documents=chunks,
        metadatas=metadatas,
        embeddings=embeddings,
    )


def search_documents(query: str, user_id: int, top_k: int = 5) -> List[dict]:
    query_embedding = embedding_model.encode(query).tolist()
    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"user_id": user_id},
        include=["documents", "metadatas"],
    )

    documents = []
    if result and result.get("documents"):
        for doc_text, metadata in zip(result["documents"][0], result["metadatas"][0]):
            documents.append({"document": doc_text, "metadata": metadata})
    return documents


def delete_document_vectors(doc_id: int) -> None:
    collection.delete(where={"doc_id": doc_id})


def get_available_model() -> str | None:
    try:
        available = [
            m.name for m in genai.list_models()
            if "generateContent" in m.supported_generation_methods
        ]
        print("Available Gemini models:", available)

        gemini_model_override = os.getenv("GEMINI_MODEL")
        if gemini_model_override:
            if gemini_model_override in available:
                print(f"Using GEMINI_MODEL override: {gemini_model_override}")
                return gemini_model_override
            print(f"Requested GEMINI_MODEL '{gemini_model_override}' is not available. Falling back to default selection.")

        preferred = [
            "models/gemini-3.1-flash-lite",
            "models/gemini-3.5-flash",
            "models/gemini-3.1-flash",
            "models/gemini-2.5-flash",
            "models/gemini-2.5-pro",
            "models/gemini-2.0-flash-lite",
            "models/gemini-2.0-flash",
        ]
        for model_name in preferred:
            if model_name in available:
                return model_name

        non_quota_limited = [m for m in available if m != "models/gemini-2.0-flash"]
        if non_quota_limited:
            return non_quota_limited[0]

        return available[0] if available else None
    except Exception as e:
        print(f"Error listing models: {e}")
        return None


def build_answer(question: str, matches: List[dict]) -> str:
    if not GEMINI_API_KEY:
        return "AI model is not configured. Please set GEMINI_API_KEY in the environment."

    genai.configure(api_key=GEMINI_API_KEY)

    model_name = get_available_model()
    if not model_name:
        return "No Gemini model is available for your API key. Please check your GEMINI_API_KEY."

    print(f"Using model: {model_name}")

    context = "\n\n".join(
        [f"File: {item['metadata']['filename']}\n{item['document']}" for item in matches]
    )

    prompt = (
        "Use the following document excerpts to answer the question. "
        "Only respond with information that is available in the provided content. "
        "If the answer cannot be determined from the materials, say that the information is unavailable.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}\n\nAnswer:"
    )

    try:
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(prompt)
        return response.text or "I could not generate an answer from the available documents."
    except Exception as e:
        print(f"Gemini error with {model_name}: {e}")
        last_error = e

    try:
        available = [
            m.name for m in genai.list_models()
            if "generateContent" in m.supported_generation_methods
        ]
        fallback_models = [m for m in available if m != model_name]
        for candidate in fallback_models:
            try:
                print(f"Retrying with fallback model: {candidate}")
                model = genai.GenerativeModel(candidate)
                response = model.generate_content(prompt)
                return response.text or "I could not generate an answer from the available documents."
            except Exception as e:
                print(f"Gemini error with fallback {candidate}: {e}")
                last_error = e
    except Exception as e:
        print(f"Error listing fallback models: {e}")
        last_error = last_error or e

    return f"Error generating answer: {str(last_error)}"