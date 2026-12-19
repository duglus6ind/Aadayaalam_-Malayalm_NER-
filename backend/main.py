from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import text

from app.database import (
    engine,
    DEMO_USER_ID,
    DEMO_COLLECTION_ID,
)
from app.services.text_extractor import extract_text

app = FastAPI(title="Adayaalam API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)

MAX_FILE_SIZE = 50 * 1024 * 1024

SCOPE = {
    "owner_id": DEMO_USER_ID,
    "collection_id": DEMO_COLLECTION_ID
}


class PastedText(BaseModel):
    title: str = "Pasted Malayalam Text"
    content: str


@app.get("/")
def home():
    return {"message": "Adayaalam backend running"}


def save_document(filename, file_type, extracted_text):

    if not extracted_text.strip():
        raise HTTPException(
            status_code=422,
            detail="No readable text found"
        )

    if "\x00" in extracted_text:
        raise HTTPException(
            status_code=422,
            detail="Invalid text content"
        )

    if len(extracted_text.split()) > 20000:
        raise HTTPException(
            status_code=413,
            detail="Document exceeds 20,000 words"
        )

    if not filename.strip() or len(filename) > 255:
        raise HTTPException(
            status_code=400,
            detail="Invalid document name"
        )

    query = text("""
        INSERT INTO documents (
            owner_id,
            collection_id,
            filename,
            file_type,
            extracted_text,
            processing_status
        )
        SELECT
            :owner_id,
            collection_id,
            :filename,
            :file_type,
            :extracted_text,
            'pending'
        FROM document_collections
        WHERE collection_id = :collection_id
          AND owner_id = :owner_id
        RETURNING document_id, filename, processing_status
    """)

    values = {
        **SCOPE,
        "filename": filename,
        "file_type": file_type,
        "extracted_text": extracted_text
    }

    with engine.begin() as conn:
        result = conn.execute(query, values).mappings().first()

        if result is None:
            raise HTTPException(400, "Invalid collection")

        return dict(result)


@app.post("/documents/upload", status_code=201)
def upload_document(file: UploadFile = File(...)):

    filename = (file.filename or "").replace("\\", "/").split("/")[-1]
    extension = Path(filename).suffix.lower()

    if extension not in [".txt", ".pdf", ".docx"]:
        raise HTTPException(400, "Unsupported file type")

    content = file.file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "File exceeds 50 MB")

    try:
        extracted = extract_text(content, extension)

    except Exception:
        raise HTTPException(
            422,
            "Unable to extract text from this document"
        )

    return save_document(filename, extension[1:], extracted)


@app.post("/documents/text", status_code=201)
def upload_text(data: PastedText):
    return save_document(
        data.title,
        "text",
        data.content
    )


@app.get("/documents")
def get_documents():

    query = text("""
        SELECT document_id, filename, uploaded_at,
               processing_status
        FROM documents
        WHERE collection_id = :collection_id
          AND owner_id = :owner_id
        ORDER BY uploaded_at DESC
    """)

    with engine.connect() as conn:
        return [
            dict(row)
            for row in conn.execute(query, SCOPE).mappings()
        ]


@app.get("/documents/{document_id}")
def get_document(document_id: int):

    query = text("""
        SELECT document_id, filename, extracted_text,
               processing_status
        FROM documents
        WHERE document_id = :document_id
          AND collection_id = :collection_id
          AND owner_id = :owner_id
    """)

    with engine.connect() as conn:
        result = conn.execute(
            query,
            {**SCOPE, "document_id": document_id}
        ).mappings().first()

    if result is None:
        raise HTTPException(404, "Document not found")

    return dict(result)