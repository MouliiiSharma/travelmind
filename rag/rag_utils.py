import json
import os
import numpy as np
import faiss

from sentence_transformers import SentenceTransformer


INDEX_PATH = "rag/travel_index.faiss"
METADATA_PATH = "rag/travel_chunks.json"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


_model = None
_index = None
_chunks = None


def get_embedding_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


def load_faiss_index():
    global _index
    if _index is None:
        if not os.path.exists(INDEX_PATH):
            raise FileNotFoundError(f"FAISS index not found at {INDEX_PATH}")
        _index = faiss.read_index(INDEX_PATH)
    return _index


def load_chunk_metadata():
    global _chunks
    if _chunks is None:
        if not os.path.exists(METADATA_PATH):
            raise FileNotFoundError(f"Chunk metadata file not found at {METADATA_PATH}")
        with open(METADATA_PATH, "r", encoding="utf-8") as f:
            _chunks = json.load(f)
    return _chunks


def embed_query(query):
    model = get_embedding_model()
    embedding = model.encode([query], convert_to_numpy=True)
    return embedding.astype("float32")


def search_similar_chunks(query, top_k=4):
    index = load_faiss_index()
    chunks = load_chunk_metadata()

    query_embedding = embed_query(query)

    distances, indices = index.search(query_embedding, top_k)

    results = []
    for i, idx in enumerate(indices[0]):
        if idx < len(chunks):
            results.append({
                "rank": i + 1,
                "score": float(distances[0][i]),
                "source": chunks[idx]["source"],
                "chunk_id": chunks[idx]["chunk_id"],
                "text": chunks[idx]["text"]
            })

    return results


def detect_destination_from_query(query):
    query_lower = query.lower()

    destination_map = {
        "goa": "goa",
        "jaipur": "jaipur",
        "manali": "manali",
        "rishikesh": "rishikesh"
    }

    for keyword, destination in destination_map.items():
        if keyword in query_lower:
            return destination

    return None


def filter_chunks_by_destination(results, destination_keyword):
    if not destination_keyword:
        return results

    filtered = []
    for item in results:
        source_lower = item["source"].lower()
        text_lower = item["text"].lower()

        if destination_keyword in source_lower or destination_keyword in text_lower:
            filtered.append(item)

    if filtered:
        return filtered

    return results


def retrieve_context(query, top_k=4):
    results = search_similar_chunks(query, top_k=top_k)

    destination_keyword = detect_destination_from_query(query)
    filtered_results = filter_chunks_by_destination(results, destination_keyword)

    context_blocks = []
    for item in filtered_results[:top_k]:
        block = (
            f"Source: {item['source']}\n"
            f"Chunk ID: {item['chunk_id']}\n"
            f"Content: {item['text']}"
        )
        context_blocks.append(block)

    combined_context = "\n\n---\n\n".join(context_blocks)

    return {
        "query": query,
        "destination_filter": destination_keyword,
        "results": filtered_results[:top_k],
        "context_text": combined_context
    }