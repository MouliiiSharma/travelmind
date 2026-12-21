import streamlit as st
import pandas as pd
from utils.style_helper import (
    page_header, empty_state, active_index, remember_group, section_title,
)
from utils.chat_helper import render_persistent_chat

from database.db import SessionLocal, Group
from agents.document_agent import (
    ingest_document,
    get_group_documents,
    delete_group_document,
    get_total_chunk_count,
    SUPPORTED_PDF_TYPES,
    SUPPORTED_IMAGE_TYPES,
    SUPPORTED_TEXT_TYPES,
)



# ------------------------------------------------------------------
# helpers
# ------------------------------------------------------------------

def get_all_groups():
    db = SessionLocal()
    try:
        return db.query(Group).all()
    finally:
        db.close()


# ------------------------------------------------------------------
# Page header
# ------------------------------------------------------------------
page_header('📎', 'Trip documents', 'Upload bookings and tickets. The AI copilot answers questions straight from them.', step='Step 6 of 7')

# supported types info
with st.expander("ℹ️ Supported file types"):
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**📄 PDF**")
        st.caption("Hotel confirmations, flight tickets, e-tickets, booking receipts")
    with c2:
        st.markdown("**🖼️ Images** (PNG, JPG, JPEG, WEBP)")
        st.caption("Scanned docs, hotel brochures, maps, screenshots — read by Gemini Vision")
    with c3:
        st.markdown("**📝 Text** (TXT, MD, CSV)")
        st.caption("Pasted itineraries, notes, timetables, CSV expense sheets")

st.divider()

# ------------------------------------------------------------------
# Group selection
# ------------------------------------------------------------------
groups = get_all_groups()

if not groups:
    empty_state("👥", "No groups yet", "Create a group first, then come back here.")
    st.page_link("pages/2_Create_Group.py", label="Create a group", icon="👥")
    st.stop()

group_options       = {g.group_name: g.id for g in groups}
selected_group_name = st.selectbox("Select Group", list(group_options.keys()), index=active_index(list(group_options.values())))
selected_group_id   = group_options[selected_group_name]
remember_group(selected_group_id)

total_chunks = get_total_chunk_count(selected_group_id)
docs         = get_group_documents(selected_group_id)

# Summary metrics
m1, m2, m3 = st.columns(3)
m1.metric("Documents Uploaded", len(docs))
m2.metric("Total Knowledge Chunks", total_chunks)
m3.metric("AI Chatbot Status",
          "✅ Your docs" if total_chunks > 0 else "📚 General")

st.divider()

# ------------------------------------------------------------------
# Upload section
# ------------------------------------------------------------------
st.subheader("📤 Upload a Trip Document")

all_extensions = (
    [t.lstrip(".") for t in SUPPORTED_PDF_TYPES]
    + [t.lstrip(".") for t in SUPPORTED_IMAGE_TYPES]
    + [t.lstrip(".") for t in SUPPORTED_TEXT_TYPES]
)

uploaded_file = st.file_uploader(
    "Choose a file",
    type=all_extensions,
    help="PDF, image, or text files related to your trip",
)

if uploaded_file is not None:
    col_prev, col_btn = st.columns([3, 1])

    with col_prev:
        st.info(
            f"**{uploaded_file.name}** — "
            f"{uploaded_file.size / 1024:.1f} KB — "
            f"type: {uploaded_file.type}"
        )

    with col_btn:
        upload_clicked = st.button(
            "⚡ Process & Store", use_container_width=True, type="primary"
        )

    if upload_clicked:
        file_bytes = uploaded_file.read()
        filename   = uploaded_file.name

        # Determine what we're about to do
        ext = "." + filename.rsplit(".", 1)[-1].lower()
        if ext in SUPPORTED_IMAGE_TYPES:
            method_msg = "🔍 Reading image with Gemini Vision..."
        elif ext in SUPPORTED_PDF_TYPES:
            method_msg = "📄 Extracting text from PDF..."
        else:
            method_msg = "📝 Reading text file..."

        with st.spinner(method_msg):
            result = ingest_document(
                group_id   = selected_group_id,
                filename   = filename,
                file_bytes = file_bytes,
            )

        if result["success"]:
            st.success(
                f"✅ **{filename}** ingested successfully! "
                f"Created **{result['chunk_count']} knowledge chunks** "
                f"(type: {result['doc_type']})"
            )

            with st.expander("📖 Preview — extracted text"):
                st.text(result["preview"] + ("..." if len(result["preview"]) >= 300 else ""))

            st.info(
                "💬 The AI chatbot on the **AI Chat** page now has access to "
                "this document. Try asking about it!"
            )
            st.rerun()

        else:
            st.error(f"❌ Processing failed: {result['error']}")

st.divider()

# ------------------------------------------------------------------
# Uploaded documents table
# ------------------------------------------------------------------
st.subheader("📂 Uploaded Documents")

if not docs:
    st.info(
        "No documents uploaded yet for this group. "
        "Upload a hotel PDF or flight ticket above to get started."
    )
else:
    type_icon = {"pdf": "📄", "image": "🖼️", "text": "📝"}

    for doc in docs:
        with st.container(border=True):
            c1, c2, c3, c4, c5 = st.columns([3, 1, 1, 2, 1])

            with c1:
                icon = type_icon.get(doc["doc_type"], "📎")
                st.markdown(f"**{icon} {doc['filename']}**")
            with c2:
                st.caption(doc["doc_type"].upper())
            with c3:
                st.caption(f"{doc['chunk_count']} chunks")
            with c4:
                st.caption(f"Uploaded: {doc['uploaded_at']}")
            with c5:
                if st.button("🗑️ Delete", key=f"del_doc_{doc['id']}"):
                    deleted = delete_group_document(doc["id"])
                    if deleted:
                        st.success(f"Deleted {doc['filename']}")
                        st.rerun()
                    else:
                        st.error("Failed to delete document.")

st.divider()

# ------------------------------------------------------------------
# How the AI uses these documents
# ------------------------------------------------------------------
with st.expander("🤖 How does the AI use your documents?"):
    st.markdown("""
**When you ask a question in AI Chat, the system now does hybrid retrieval:**

1. **Your trip documents** (this page) are searched first using semantic similarity
2. **General travel knowledge** (destination tips, activities, food) from the global index is also searched
3. Both sets of results are combined and sent to **Gemini 2.5 Flash**

**Example questions you can now ask:**
- *"What time is our hotel check-in?"*
- *"Which flight are we taking and when does it land?"*
- *"What activities are included in our rafting booking?"*
- *"What is the cancellation policy for our stay?"*
- *"What are the baggage limits on our flight?"*

**What works best:**
- Clear PDFs with printed text (booking confirmations, e-tickets)
- Screenshots of confirmations (Gemini Vision reads them)
- Typed or copy-pasted itinerary text files
""")

render_persistent_chat(selected_group_id)
