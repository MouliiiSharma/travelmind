import streamlit as st
import time
from database.db import SessionLocal, Group, Member, Preference, Expense
from utils.genai_helper import generate_with_fallback
from models.recommendation_engine import calculate_group_average_preferences

def get_chat_context(group_id):
    db = SessionLocal()
    try:
        group = db.query(Group).filter(Group.id == group_id).first()
        if not group:
            return None
        
        # Load averages, members, expenses
        members = group.members
        preferences = group.preferences
        expenses = group.expenses
        
        member_names = [m.member_name for m in members]
        
        # Calculate group averages
        import json
        if group.adapted_preferences_json:
            try:
                avg_prefs = json.loads(group.adapted_preferences_json)
            except Exception:
                avg_prefs = calculate_group_average_preferences(preferences)
        else:
            avg_prefs = calculate_group_average_preferences(preferences)
            
        active_destination = group.selected_destination if group.selected_destination else "Not selected yet"
        trip_days = group.trip_days if group.trip_days else "Not set"
        itinerary = group.saved_itinerary if group.saved_itinerary else "No saved itinerary."
        
        total_expense = sum(e.amount for e in expenses)
        
        return {
            "group_name": group.group_name,
            "members": member_names,
            "avg_prefs": avg_prefs,
            "active_destination": active_destination,
            "trip_days": trip_days,
            "itinerary": itinerary,
            "total_expense": total_expense
        }
    finally:
        db.close()

def generate_copilot_response(group_id, question):
    # Heavy ML imports (torch / faiss) are loaded lazily so pages open fast.
    from agents.document_agent import run_document_agent
    from rag.rag_utils import retrieve_context

    context = get_chat_context(group_id)
    if not context:
        return "Please select or create a group to start chatting.", []
        
    # Hybrid RAG retrieval
    doc_res = run_document_agent(group_id, question)
    doc_context = doc_res.get("context_text", "")
    doc_results = doc_res.get("results", [])
    
    global_res = retrieve_context(question)
    global_context = global_res.get("context_text", "")
    global_results = global_res.get("results", [])
    
    sources = []
    if doc_results:
        for r in doc_results:
            sources.append(f"📄 **{r['filename']}** (chunk {r['chunk_index']}): {r['chunk_text'][:120]}...")
    if global_results:
        for r in global_results:
            sources.append(f"🌍 **General**: {r['text'][:120]}...")
            
    prompt = f"""
You are TravelMind AI Copilot, a helpful and friendly travel chatbot.
Help the group plan their trip using the context below. Keep it concise and practical.

GROUP CONTEXT:
- Group: {context['group_name']}
- Members: {", ".join(context['members'])}
- Destination: {context['active_destination']} ({context['trip_days']} days)
- Itinerary: {context['itinerary'][:600]}
- Total Expenses: INR {context['total_expense']:.2f}

RAG CONTEXT (DOCUMENTS):
{doc_context}

RAG CONTEXT (GENERAL KNOWLEDGE):
{global_context}

USER QUESTION:
{question}
"""
    fallback_text = "I'm having trouble connecting to Gemini. Please ask again in a moment."
    response, model = generate_with_fallback(prompt, fallback_text)
    return response, sources


def render_persistent_chat(group_id=None):
    """
    Renders a collapsible, persistent chatbot at the bottom of the page.
    Maintains chat state in st.session_state across page changes.
    """
    if "global_chat_history" not in st.session_state:
        st.session_state["global_chat_history"] = []
        
    if not group_id:
        return # No group selected, don't show chat assistant

    st.write("---")
    
    with st.expander("💬 Chat with TravelMind Assistant (Persistent)", expanded=False):
        # Display chat history
        chat_container = st.container(height=280)
        with chat_container:
            if not st.session_state["global_chat_history"]:
                st.write("*No messages yet. Ask me anything about your trip, tickets, or split expenses!*")
            for msg in st.session_state["global_chat_history"]:
                role_icon = "🤖" if msg["role"] == "assistant" else "👤"
                st.markdown(f"**{role_icon} {msg['role'].title()}**")
                st.write(msg["text"])
                if msg.get("sources"):
                    with st.expander("Show Sources Used", expanded=False):
                        for s in msg["sources"]:
                            st.caption(s)
                            
        # Chat input
        q_key = f"copilot_input_{group_id}"
        q_val = st.chat_input("Ask AI Copilot...", key=q_key)
        
        if q_val:
            # Append user message
            st.session_state["global_chat_history"].append({"role": "user", "text": q_val})
            
            with st.spinner("Thinking..."):
                response, sources = generate_copilot_response(group_id, q_val)
                
            # Append assistant response
            st.session_state["global_chat_history"].append({
                "role": "assistant",
                "text": response,
                "sources": sources
            })
            st.rerun()
