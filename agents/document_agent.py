# =============================================================
# Agent 6: Document Agent  (Advanced RAG)
# Responsibility: Ingest uploaded trip documents (PDF / image /
# plain-text), chunk and embed them per group, store embeddings
# in SQLite, and retrieve the most relevant chunks at query time
# using cosine similarity in numpy — no per-group FAISS index
# needed for the small per-group document sets.
#
# Supports:
#   PDF   → pdfplumber text extraction
#   Image → Gemini Vision API (multimodal) text extraction
#   Text  → plain read
#
# The agent is called by:
#   pages/9_Trip_Documents.py  (upload + management)
#   pages/7_AI_Chat.py         (retrieval side of hybrid RAG)
# =============================================================

import io
import json
import base64
import datetime

import numpy as np
import pdfplumber

from database.db import SessionLocal, GroupDocument, GroupDocumentChunk
from utils.genai_helper import get_genai_client

# Reuse the shared SentenceTransformer model singleton from rag_utils
from rag.rag_utils import get_embedding_model


# ------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------
CHUNK_SIZE    = 400   # characters per chunk
CHUNK_OVERLAP = 80    # overlap between consecutive chunks

SUPPORTED_PDF_TYPES   = {".pdf"}
SUPPORTED_IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp"}
SUPPORTED_TEXT_TYPES  = {".txt", ".md", ".csv"}


# ------------------------------------------------------------------
# Text extraction — PDF
# ------------------------------------------------------------------

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Use pdfplumber to extract all text from a PDF byte stream.
    Returns concatenated text across all pages.
    """
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text.strip())
    return "\n\n".join(text_parts)


# ------------------------------------------------------------------
# Text extraction — Image (Gemini Vision)
# ------------------------------------------------------------------

def extract_text_from_image(file_bytes: bytes, filename: str) -> str:
    """
    Send an image to Gemini Vision and ask it to extract all readable
    text — hotel names, check-in times, flight numbers, ticket details,
    map annotations, etc.

    Returns the extracted text as a string.
    """
    client = get_genai_client()

    # Detect MIME type from filename extension
    ext = filename.lower().rsplit(".", 1)[-1]
    mime_map = {"png": "image/png", "jpg": "image/jpeg",
                "jpeg": "image/jpeg", "webp": "image/webp"}
    mime_type = mime_map.get(ext, "image/jpeg")

    # Encode image as base64
    image_b64 = base64.standard_b64encode(file_bytes).decode("utf-8")

    prompt = """
You are an intelligent document reader.

This image is a travel document: it may be a hotel booking confirmation,
flight ticket, activity voucher, map, itinerary printout, or brochure.

Extract ALL readable text and key details from the image.
Include:
- Hotel/property name and address
- Check-in and check-out times/dates
- Booking/reservation numbers
- Guest names
- Flight numbers, departure times, arrival times, airports
- Activity names, dates, times, locations
- Prices and payment details
- Any instructions or special notes

Format the output as structured readable text.
If the image contains a map, describe the locations and routes shown.
"""
    try:
        from google.genai import types as genai_types
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                genai_types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
                prompt,
            ],
        )
        if response and getattr(response, "text", None):
            return response.text.strip()
        return f"[Image content extracted from {filename} — no text detected]"
    except Exception as e:
        return f"[Could not extract image content: {e}]"


# ------------------------------------------------------------------
# Text extraction — plain text
# ------------------------------------------------------------------

def extract_text_from_textfile(file_bytes: bytes) -> str:
    """Decode a plain-text / markdown / CSV upload."""
    try:
        return file_bytes.decode("utf-8").strip()
    except UnicodeDecodeError:
        return file_bytes.decode("latin-1").strip()


# ------------------------------------------------------------------
# Chunking
# ------------------------------------------------------------------

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE,
               overlap: int = CHUNK_OVERLAP) -> list[str]:
    """
    Split text into overlapping character-level chunks.
    Tries to break at sentence boundaries ('. ') for cleaner chunks.
    """
    chunks  = []
    start   = 0
    length  = len(text)

    while start < length:
        end   = min(start + chunk_size, length)
        chunk = text[start:end].strip()

        # Try to cut at the last sentence boundary inside the window
        if end < length:
            last_period = chunk.rfind(". ")
            if last_period > chunk_size // 2:
                end   = start + last_period + 1
                chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= length:
            break
        start = end - overlap

    return chunks


# ------------------------------------------------------------------
# Embedding
# ------------------------------------------------------------------

def embed_chunks(chunks: list[str]) -> list[list[float]]:
    """
    Embed a list of text chunks using the shared SentenceTransformer
    model (all-MiniLM-L6-v2).  Returns list of float lists.
    """
    model      = get_embedding_model()
    embeddings = model.encode(chunks, convert_to_numpy=True)
    return embeddings.tolist()


# ------------------------------------------------------------------
# Storage
# ------------------------------------------------------------------

def store_group_document(group_id: int, filename: str, doc_type: str,
                          chunks: list[str],
                          embeddings: list[list[float]]) -> int | None:
    """
    Persist a document and all its embedded chunks to SQLite.

    Returns the new GroupDocument.id on success, None on failure.
    """
    db = SessionLocal()
    try:
        doc = GroupDocument(
            group_id    = group_id,
            filename    = filename,
            doc_type    = doc_type,
            chunk_count = len(chunks),
            uploaded_at = datetime.datetime.utcnow(),
        )
        db.add(doc)
        db.flush()   # get doc.id before committing

        for idx, (chunk_text_str, emb) in enumerate(zip(chunks, embeddings)):
            db.add(GroupDocumentChunk(
                group_id       = group_id,
                document_id    = doc.id,
                filename       = filename,
                chunk_index    = idx,
                chunk_text     = chunk_text_str,
                embedding_json = json.dumps(emb),
            ))

        db.commit()
        return doc.id
    except Exception as e:
        db.rollback()
        return None
    finally:
        db.close()


# ------------------------------------------------------------------
# Retrieval — cosine similarity in numpy
# ------------------------------------------------------------------

def cosine_similarity_np(query_vec: np.ndarray,
                          stored_vecs: np.ndarray) -> np.ndarray:
    """
    Compute cosine similarity between one query vector and a matrix
    of stored vectors.  Returns a 1-D array of similarity scores.
    """
    q_norm = query_vec / (np.linalg.norm(query_vec) + 1e-10)
    s_norm = stored_vecs / (
        np.linalg.norm(stored_vecs, axis=1, keepdims=True) + 1e-10
    )
    return s_norm @ q_norm


def retrieve_from_group_docs(group_id: int, query: str,
                              top_k: int = 5) -> list[dict]:
    """
    Retrieve the top-k most relevant chunks from this group's uploaded
    documents using cosine similarity.

    Returns a list of dicts:
        { rank, score, filename, chunk_index, chunk_text }
    """
    db = SessionLocal()
    try:
        chunks = (
            db.query(GroupDocumentChunk)
            .filter(GroupDocumentChunk.group_id == group_id)
            .all()
        )
    finally:
        db.close()

    if not chunks:
        return []

    # Embed the query
    model        = get_embedding_model()
    query_vec    = model.encode([query], convert_to_numpy=True)[0]
    query_vec    = query_vec.astype("float32")

    # Build stored-embedding matrix
    stored_texts = [c.chunk_text for c in chunks]
    stored_embs  = np.array(
        [json.loads(c.embedding_json) for c in chunks], dtype="float32"
    )

    scores = cosine_similarity_np(query_vec, stored_embs)

    # Pick top-k
    top_indices = np.argsort(scores)[::-1][:top_k]

    results = []
    for rank, idx in enumerate(top_indices, start=1):
        results.append({
            "rank":        rank,
            "score":       float(scores[idx]),
            "filename":    chunks[idx].filename,
            "chunk_index": chunks[idx].chunk_index,
            "chunk_text":  chunks[idx].chunk_text,
        })

    return results


# ------------------------------------------------------------------
# Document management helpers
# ------------------------------------------------------------------

def get_group_documents(group_id: int) -> list[dict]:
    """Return metadata for all documents uploaded by a group."""
    db = SessionLocal()
    try:
        docs = (
            db.query(GroupDocument)
            .filter(GroupDocument.group_id == group_id)
            .order_by(GroupDocument.uploaded_at.desc())
            .all()
        )
        return [
            {
                "id":          d.id,
                "filename":    d.filename,
                "doc_type":    d.doc_type,
                "chunk_count": d.chunk_count,
                "uploaded_at": d.uploaded_at.strftime("%Y-%m-%d %H:%M")
                               if d.uploaded_at else "—",
            }
            for d in docs
        ]
    finally:
        db.close()


def delete_group_document(doc_id: int) -> bool:
    """Delete a document and all its chunks (cascade)."""
    db = SessionLocal()
    try:
        doc = db.query(GroupDocument).filter(GroupDocument.id == doc_id).first()
        if doc:
            db.delete(doc)
            db.commit()
            return True
        return False
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()


def get_total_chunk_count(group_id: int) -> int:
    """Return total number of stored chunks for a group."""
    db = SessionLocal()
    try:
        return (
            db.query(GroupDocumentChunk)
            .filter(GroupDocumentChunk.group_id == group_id)
            .count()
        )
    finally:
        db.close()


# ------------------------------------------------------------------
# Master ingestion pipeline — called by the upload page
# ------------------------------------------------------------------

def ingest_document(group_id: int, filename: str,
                    file_bytes: bytes) -> dict:
    """
    Full ingestion pipeline for one uploaded file:
        1. Detect type and extract text
        2. Chunk
        3. Embed
        4. Store in SQLite

    Returns:
        {
          success:     bool,
          error:       str   (only on failure),
          doc_type:    str,
          chunk_count: int,
          doc_id:      int,
          preview:     str   (first 300 chars of extracted text),
        }
    """
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    # ---- 1. Extract text ----
    if ext in SUPPORTED_PDF_TYPES:
        doc_type = "pdf"
        try:
            raw_text = extract_text_from_pdf(file_bytes)
        except Exception as e:
            return {"success": False, "error": f"PDF extraction failed: {e}"}

    elif ext in SUPPORTED_IMAGE_TYPES:
        doc_type = "image"
        raw_text = extract_text_from_image(file_bytes, filename)

    elif ext in SUPPORTED_TEXT_TYPES:
        doc_type = "text"
        raw_text = extract_text_from_textfile(file_bytes)

    else:
        return {
            "success": False,
            "error": f"Unsupported file type '{ext}'. "
                     f"Supported: PDF, PNG, JPG, JPEG, WEBP, TXT, MD, CSV",
        }

    if not raw_text or len(raw_text.strip()) < 20:
        return {
            "success": False,
            "error":   "Could not extract meaningful text from this file.",
        }

    # ---- 2. Chunk ----
    chunks = chunk_text(raw_text)
    if not chunks:
        return {"success": False, "error": "No text chunks could be created."}

    # ---- 3. Embed ----
    try:
        embeddings = embed_chunks(chunks)
    except Exception as e:
        return {"success": False, "error": f"Embedding failed: {e}"}

    # ---- 4. Store ----
    doc_id = store_group_document(group_id, filename, doc_type,
                                  chunks, embeddings)
    if doc_id is None:
        return {"success": False, "error": "Database storage failed."}

    return {
        "success":     True,
        "doc_type":    doc_type,
        "chunk_count": len(chunks),
        "doc_id":      doc_id,
        "preview":     raw_text[:300].strip(),
    }


# ------------------------------------------------------------------
# Agent runner — called by AI Chat for hybrid retrieval
# ------------------------------------------------------------------

def run_document_agent(group_id: int, query: str,
                        top_k: int = 5) -> dict:
    """
    Retrieve the most relevant chunks from this group's uploaded
    trip documents for the given query.

    Returns:
        {
          success:         bool,
          has_docs:        bool,
          results:         list[dict],   — ranked chunks
          context_text:    str,          — ready to inject into prompt
          total_chunks:    int,
        }
    """
    total_chunks = get_total_chunk_count(group_id)

    if total_chunks == 0:
        return {
            "success":      True,
            "has_docs":     False,
            "results":      [],
            "context_text": "",
            "total_chunks": 0,
        }

    results = retrieve_from_group_docs(group_id, query, top_k=top_k)

    context_blocks = []
    for item in results:
        block = (
            f"Document: {item['filename']}\n"
            f"Relevance score: {item['score']:.3f}\n"
            f"Content: {item['chunk_text']}"
        )
        context_blocks.append(block)

    context_text = "\n\n---\n\n".join(context_blocks)

    return {
        "success":      True,
        "has_docs":     True,
        "results":      results,
        "context_text": context_text,
        "total_chunks": total_chunks,
    }
