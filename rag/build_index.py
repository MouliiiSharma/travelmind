import os
import json
import numpy as np
import faiss

from sentence_transformers import SentenceTransformer


DOCS_FOLDER = "rag/travel_docs"
INDEX_PATH = "rag/travel_index.faiss"
METADATA_PATH = "rag/travel_chunks.json"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 100


def read_text_files(folder_path):
    documents = []

    for filename in os.listdir(folder_path):
        if filename.endswith(".txt"):
            file_path = os.path.join(folder_path, filename)

            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read().strip()

            documents.append({
                "source": filename,
                "text": text
            })

    return documents


def chunk_text(text, chunk_size=500, overlap=100):
    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == text_length:
            break

        start += chunk_size - overlap

    return chunks


def prepare_chunks(documents):
    all_chunks = []

    for doc in documents:
        chunks = chunk_text(doc["text"], CHUNK_SIZE, CHUNK_OVERLAP)

        for i, chunk in enumerate(chunks):
            all_chunks.append({
                "id": len(all_chunks),
                "source": doc["source"],
                "chunk_id": i,
                "text": chunk
            })

    return all_chunks


def build_faiss_index(chunks, model_name=EMBEDDING_MODEL):
    model = SentenceTransformer(model_name)

    texts = [chunk["text"] for chunk in chunks]
    embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=True)

    embeddings = embeddings.astype("float32")

    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)

    return index, chunks


def save_index(index, chunks, index_path=INDEX_PATH, metadata_path=METADATA_PATH):
    faiss.write_index(index, index_path)

    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)


def main():
    print("Reading travel documents...")
    documents = read_text_files(DOCS_FOLDER)

    if not documents:
        print("No .txt files found in rag/travel_docs")
        return

    print(f"Loaded {len(documents)} documents.")

    print("Chunking documents...")
    chunks = prepare_chunks(documents)
    print(f"Created {len(chunks)} chunks.")

    print("Generating embeddings and building FAISS index...")
    index, chunk_metadata = build_faiss_index(chunks)

    print("Saving index and metadata...")
    save_index(index, chunk_metadata)

    print("Done.")
    print(f"FAISS index saved to: {INDEX_PATH}")
    print(f"Chunk metadata saved to: {METADATA_PATH}")


if __name__ == "__main__":
    main()