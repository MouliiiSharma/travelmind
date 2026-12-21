import streamlit as st

from database.db import SessionLocal, Group, Member, Preference, Expense
from data.destinations import destinations
from utils.style_helper import (
    feature_card, section_title, chips, stat_tile, empty_state, remember_group,
)

# ---------------------------------------------------
# Live numbers for the hero
# ---------------------------------------------------
db = SessionLocal()
try:
    n_groups = db.query(Group).count()
    n_members = db.query(Member).count()
    groups = db.query(Group).order_by(Group.id.desc()).limit(6).all()
    group_rows = []
    for g in groups:
        members = db.query(Member).filter(Member.group_id == g.id).count()
        prefs = db.query(Preference).filter(Preference.group_id == g.id).count()
        spent = sum(e.amount for e in db.query(Expense).filter(Expense.group_id == g.id).all())
        group_rows.append((g, members, prefs, spent))
finally:
    db.close()

# ---------------------------------------------------
# Hero
# ---------------------------------------------------
st.markdown(
    f"""
    <div class="tm-hero">
        <span class="tm-hero-emoji">🧳</span>
        <span class="tm-hero-emoji e2">✈️</span>
        <span class="tm-hero-emoji e3">🏔️</span>
        <span class="tm-pill">✨ Multi-agent AI</span><span class="tm-pill">🔍 Hybrid RAG</span><span class="tm-pill">🧮 Route optimizer</span>
        <h1>Plan group trips that everyone actually loves.</h1>
        <p>TravelMind blends everyone's tastes into one fair decision, builds a route-optimized itinerary,
        splits the costs and answers questions about your trip, all in one place.</p>
        <div class="tm-hero-stats">
            <div class="tm-hero-stat"><b>{n_groups}</b><span>Groups</span></div>
            <div class="tm-hero-stat"><b>{n_members}</b><span>Travellers</span></div>
            <div class="tm-hero-stat"><b>{len(destinations)}</b><span>Destinations</span></div>
            <div class="tm-hero-stat"><b>7</b><span>AI agents</span></div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

c1, c2, c3, _ = st.columns([1.2, 1.2, 1.2, 2.4])
with c1:
    st.page_link("pages/2_Create_Group.py", label="Start a new trip", icon="🚀")
with c2:
    st.page_link("pages/4_Group_Decision_AI.py", label="Find a destination", icon="🌍")
with c3:
    st.page_link("pages/7_AI_Chat.py", label="Ask the AI", icon="🤖")

# ---------------------------------------------------
# Your groups
# ---------------------------------------------------
section_title("Your trips", "pick up where you left off")

if not group_rows:
    empty_state("🧭", "No trips yet", "Create your first group to start planning. It takes less than a minute.")
else:
    cols = st.columns(3)
    for i, (g, members, prefs, spent) in enumerate(group_rows):
        with cols[i % 3]:
            with st.container(border=True):
                dest = g.selected_destination or "Destination not chosen"
                st.markdown(f"#### {g.group_name}")
                st.caption(f"📍 {dest}" + (f" · {g.trip_days} days" if g.trip_days else ""))
                ready = members > 0 and prefs == members
                st.markdown(
                    chips([
                        f"👥 {members} member{'s' if members != 1 else ''}",
                        "✅ Prefs ready" if ready else f"🎯 {prefs}/{members} prefs",
                        f"💸 ₹{spent:,.0f}",
                    ]),
                    unsafe_allow_html=True,
                )
                st.write("")
                if st.button("Open dashboard →", key=f"open_{g.id}", use_container_width=True):
                    remember_group(g.id)
                    st.switch_page("pages/8_Trip_Dashboard.py")

# ---------------------------------------------------
# Features
# ---------------------------------------------------
section_title("What's inside", "everything a group trip needs")

features = [
    ("👥", "Group & preferences", "Add travellers and capture tastes with sliders or plain English. Gemini turns text into scores.", "Collaborative"),
    ("🌍", "Decision AI", "A hybrid fairness + cosine-similarity engine ranks destinations, then explains the compromise.", "Recommender"),
    ("🧬", "Traveller personas", "K-Means clusters destinations and places your group in a persona, so you see why it fits.", "Clustering"),
    ("🗺️", "Route optimizer", "Day clustering, opening hours, crowd levels and distance are balanced into a smart daily route.", "K-Means + TSP"),
    ("💸", "Smart expenses", "Track who paid what, get minimal settlements, and forecast the final bill with ML.", "Random Forest"),
    ("📎", "Document RAG", "Upload tickets, PDFs and photos. Gemini Vision reads them so the chat can cite them.", "Gemini Vision"),
]
for row in range(0, len(features), 3):
    cols = st.columns(3)
    for col, f in zip(cols, features[row:row + 3]):
        with col:
            st.markdown(feature_card(*f), unsafe_allow_html=True)
    st.write("")

# ---------------------------------------------------
# Journey
# ---------------------------------------------------
section_title("How it works", "from idea to itinerary in 7 steps")
steps = [
    ("Create a group", "Add everyone coming along"),
    ("Share tastes", "Each member sets preferences"),
    ("Pick a place", "AI ranks destinations fairly"),
    ("Plan the route", "Optimized day-by-day plan"),
    ("Split costs", "Expenses and settlements"),
    ("Add documents", "Tickets & bookings in one place"),
    ("Ask anything", "Trip-aware AI copilot"),
]
st.markdown(
    '<div class="tm-steps">'
    + "".join(
        f'<div class="tm-stepcard"><b>{i}</b><h5>{t}</h5><p>{d}</p></div>'
        for i, (t, d) in enumerate(steps, 1)
    )
    + "</div>",
    unsafe_allow_html=True,
)

section_title("Under the hood")
st.markdown(
    chips([
        "Streamlit", "SQLite + SQLAlchemy", "Gemini 2.5 Flash", "FAISS", "Sentence-Transformers",
        "scikit-learn", "K-Means", "Haversine routing", "Random Forest forecasting",
    ]),
    unsafe_allow_html=True,
)
