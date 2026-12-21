import json

import streamlit as st
from utils.style_helper import (
    page_header, empty_state, active_index, remember_group, section_title,
)

from database.db import SessionLocal, Group, Member, Preference, Expense
from data.destinations import destinations
from utils.genai_helper import generate_with_fallback
from rag.rag_utils import retrieve_context
from agents.document_agent import run_document_agent
from agents.budget_agent import run_budget_agent
from models.recommendation_engine import (
    calculate_group_average_preferences,
    calculate_conflict_scores,
    build_member_profiles,
    recommend_destinations,
)

page_header('🤖', 'AI assistant', 'Ask anything, grounded in your itinerary, documents and expenses.', step='Step 7 of 7')


hidden_gems = {
    "Goa": [
        {
            "name": "Sarzora Lake",
            "description": "A quieter South Goa side spot away from the usual crowded beach circuit.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Sarzora+Lake+Goa"
        },
        {
            "name": "Salaulim Dam",
            "description": "A scenic offbeat place with greenery and a relaxed local feel.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Salaulim+Dam+Goa"
        },
        {
            "name": "Galgibaga Beach",
            "description": "A calmer, less commercial beach choice for a more peaceful Goa experience.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Galgibaga+Beach+Goa"
        },
        {
            "name": "Cansaulim Monte",
            "description": "A quiet viewpoint area with a scenic and less touristy vibe.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Cansaulim+Monte+Goa"
        }
    ],
    "Jaipur": [
        {
            "name": "Panna Meena ka Kund",
            "description": "A visually striking stepwell that many visitors miss compared with Jaipur's more famous forts.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Panna+Meena+ka+Kund+Jaipur"
        },
        {
            "name": "Gaitore Ki Chhatriyan",
            "description": "A peaceful heritage site with royal cenotaphs and lighter crowds.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Gaitore+Ki+Chhatriyan+Jaipur"
        },
        {
            "name": "Chand Baori, Abhaneri",
            "description": "A strong offbeat architecture and history add-on for groups who enjoy heritage day trips.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Chand+Baori+Abhaneri"
        }
    ],
    "Manali": [
        {
            "name": "Sethan Village",
            "description": "A quieter mountain-side village near Manali with open views and a more offbeat feel.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Sethan+Village+Manali"
        },
        {
            "name": "Jagatsukh",
            "description": "A peaceful old settlement area near Manali that feels less touristy.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Jagatsukh+Manali"
        },
        {
            "name": "Parsha Waterfall",
            "description": "A nice scenic side trip away from the main crowded market area.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Parsha+Waterfall+Manali"
        },
        {
            "name": "Sajla Waterfall",
            "description": "A good nature stop for groups that like relaxed outdoor exploration.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Sajla+Waterfall+Manali"
        }
    ],
    "Rishikesh": [
        {
            "name": "Neer Garh Waterfall",
            "description": "A scenic waterfall stop for nature-loving groups.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Neer+Garh+Waterfall+Rishikesh"
        },
        {
            "name": "Phool Chatti area",
            "description": "A quieter area around Rishikesh for slower exploration and a calmer riverside feel.",
            "map_link": "https://www.google.com/maps/search/?api=1&query=Phool+Chatti+Rishikesh"
        }
    ]
}


def format_inr(value):
    return f"₹{value:,.2f}"


def get_all_groups():
    db = SessionLocal()
    try:
        return db.query(Group).all()
    finally:
        db.close()


def get_group_by_id(group_id):
    db = SessionLocal()
    try:
        return db.query(Group).filter(Group.id == group_id).first()
    finally:
        db.close()


def get_group_members(group_id):
    db = SessionLocal()
    try:
        return db.query(Member).filter(Member.group_id == group_id).all()
    finally:
        db.close()


def get_group_preferences(group_id):
    db = SessionLocal()
    try:
        return db.query(Preference).filter(Preference.group_id == group_id).all()
    finally:
        db.close()


def get_group_expenses(group_id):
    db = SessionLocal()
    try:
        return db.query(Expense).filter(Expense.group_id == group_id).all()
    finally:
        db.close()


def generate_ai_response(
    question,
    group_name,
    members,
    group_avg,
    ranked_destinations,
    active_destination,
    trip_days,
    saved_itinerary,
    total_expense,
    balance_lines,
    settlement_lines,
    group_id=None
):
    active_destination_profile = destinations.get(active_destination, {})
    active_destination_hidden_gems = hidden_gems.get(active_destination, [])

    top_matches_text = "\n".join(
        [f"- {name}: match score {score}" for name, score in ranked_destinations[:3]]
    ) if ranked_destinations else "No ranked destination data available yet."

    if active_destination_hidden_gems:
        hidden_gems_text = "\n".join([
            f"- {spot['name']}: {spot['description']} | Google Maps: {spot['map_link']}"
            for spot in active_destination_hidden_gems
        ])
    else:
        hidden_gems_text = "No hidden gem data available for this destination."

    itinerary_context = saved_itinerary if saved_itinerary else "No saved itinerary available yet."
    expense_context = "\n".join(balance_lines) if balance_lines else "No expense data available yet."
    settlement_context = "\n".join(settlement_lines) if settlement_lines else "No pairwise settlements available yet."

    # RAG Retrieval
    doc_res = run_document_agent(group_id, question) if group_id else {"context_text": "", "results": []}
    doc_context = doc_res.get("context_text", "") if doc_res else ""
    doc_results = doc_res.get("results", []) if doc_res else []

    global_res = retrieve_context(question)
    global_context = global_res.get("context_text", "") if global_res else ""
    global_results = global_res.get("results", []) if global_res else []

    # Compile source list for displaying in UI
    sources = []
    if doc_results:
        for r in doc_results:
            sources.append(
                f"📄 **{r['filename']}** (chunk {r['chunk_index']}, score: {r['score']:.3f}):\n"
                f"> {r['chunk_text']}"
            )
    if global_results:
        for r in global_results:
            sources.append(
                f"🌍 **General Knowledge: {r['source']}** (score: {r['score']:.3f}):\n"
                f"> {r['text']}"
            )

    prompt = f"""
You are TravelMind AI, a smart travel planning assistant for group trips.

You must answer the user using the real group data, group trip documents, and general travel knowledge provided below.
Be practical, helpful, and specific.
Do not say you do not have context, because context is already provided.
Use markdown formatting.

GROUP DETAILS:
- Group name: {group_name}
- Members: {", ".join(members)}
- Saved destination: {active_destination}
- Trip days: {trip_days if trip_days else "Not saved yet"}

GROUP AVERAGE PREFERENCES (scale 1-10):
- Adventure: {group_avg.get("adventure", 0)}
- Food: {group_avg.get("food", 0)}
- History: {group_avg.get("history", 0)}
- Nightlife: {group_avg.get("nightlife", 0)}
- Nature: {group_avg.get("nature", 0)}
- Budget: {group_avg.get("budget", 0)}

TOP DESTINATION MATCHES:
{top_matches_text}

ACTIVE DESTINATION PROFILE:
- Adventure: {active_destination_profile.get("adventure")}
- Food: {active_destination_profile.get("food")}
- History: {active_destination_profile.get("history")}
- Nightlife: {active_destination_profile.get("nightlife")}
- Nature: {active_destination_profile.get("nature")}
- Budget: {active_destination_profile.get("budget")}

HIDDEN GEM SPOTS FOR ACTIVE DESTINATION:
{hidden_gems_text}

SAVED ITINERARY:
{itinerary_context}

GROUP EXPENSE SUMMARY:
- Total expense so far: {format_inr(total_expense)}
{expense_context}

PAIRWISE SETTLEMENTS:
{settlement_context}

--------------------------------------------------
ADDITIONAL RETRIEVED CONTEXT (RAG):

1. Specific Uploaded Trip Documents (Hotel bookings, flight itineraries, tickets, vouchers etc.):
{doc_context if doc_context.strip() else "No uploaded documents match this query or no documents have been uploaded."}

2. General Travel Knowledge (Sightseeing recommendations, transport, general travel rules):
{global_context if global_context.strip() else "No general travel knowledge matching this query found."}
--------------------------------------------------

USER QUESTION:
{question}

INSTRUCTIONS:
- Prioritize information from the "Specific Uploaded Trip Documents" for questions about hotel bookings, check-in times, flight details, personal tickets, and custom travel arrangements.
- Use the saved destination as the main trip context.
- Use the saved itinerary when the question is about plans, day flow, timing, or trip schedule.
- Use expense and settlement context when the question is about cost, dues, spending, or fairness.
- If the user asks for hidden gems, secret spots, offbeat places, or maps, include the hidden gems clearly.
- If the user asks about whether this destination fits the group, connect the answer to the group preferences.
- If there is no saved itinerary or no expenses yet, say that clearly and then give the best helpful next-step answer.
- Keep the answer practical and not too short.
"""

    fallback_text = f"""
### TravelMind AI Answer

For group **{group_name}**, the current saved destination is **{active_destination}**.

Top destination matches:
{top_matches_text}

Total expense so far: **{format_inr(total_expense)}**

If you asked about planning, budget, or hidden gems, try asking in a more specific way like:
- "Give me a 3-day food-focused plan"
- "What are the hidden gems near our destination?"
- "Who should pay whom right now?"
- "Is this destination a good fit for our group?"
"""

    response_text, used_model = generate_with_fallback(
        prompt=prompt,
        fallback_text=fallback_text
    )

    return response_text, sources


groups = get_all_groups()

if not groups:
    empty_state("👥", "No groups yet", "Create a group first, then come back here.")
    st.page_link("pages/2_Create_Group.py", label="Create a group", icon="👥")
    st.stop()

group_options = {group.group_name: group.id for group in groups}
selected_group_name = st.selectbox("Select Group", list(group_options.keys()), index=active_index(list(group_options.values())))
selected_group_id = group_options[selected_group_name]
remember_group(selected_group_id)

selected_group = get_group_by_id(selected_group_id)
members = get_group_members(selected_group_id)
preferences = get_group_preferences(selected_group_id)
expenses = get_group_expenses(selected_group_id)

if not members:
    st.warning("No members found in this group.")
    st.stop()

member_names = [member.member_name for member in members]
if selected_group and selected_group.adapted_preferences_json:
    try:
        group_avg = json.loads(selected_group.adapted_preferences_json)
    except Exception:
        group_avg = calculate_group_average_preferences(preferences) if preferences else {}
else:
    group_avg = calculate_group_average_preferences(preferences) if preferences else {}

if group_avg:
    _ranked = recommend_destinations(
        group_avg,
        calculate_conflict_scores(preferences),
        build_member_profiles(members, preferences),
    )
    ranked_destinations = [(r["destination"], r["hybrid_score"]) for r in _ranked]
else:
    ranked_destinations = []

active_destination = selected_group.selected_destination if selected_group and selected_group.selected_destination else (
    ranked_destinations[0][0] if ranked_destinations else "Goa"
)

_budget = run_budget_agent(selected_group_id)
total_expense = _budget["current_spend"]
balance_lines = [
    f"- {b['member_name']}: paid {format_inr(b['paid'])}, owes {format_inr(b['owes'])}, "
    f"net {'+' if b['net'] > 0 else ''}{format_inr(b['net'])}"
    for b in _budget["balances"]
]
settlement_lines = [
    f"- {t['from']} pays {t['to']} {format_inr(t['amount'])}"
    for t in _budget["settlements"]
]

st.subheader("Current Trip Context")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Group", selected_group.group_name if selected_group else selected_group_name)
c2.metric("Destination", active_destination)
c3.metric("Trip Days", selected_group.trip_days if selected_group and selected_group.trip_days else "Not set")
c4.metric("Total Expense", format_inr(total_expense))

if selected_group and selected_group.saved_itinerary:
    st.success("Saved itinerary found for this group.")
else:
    st.info("No saved itinerary yet. The AI can still answer using destination and preferences.")

with st.expander("View trip context"):
    st.write(f"**Members:** {', '.join(member_names)}")

    if group_avg:
        st.write("**Average Preferences:**")
        for key, value in group_avg.items():
            st.write(f"- {key.title()}: {value}")

    if ranked_destinations:
        st.write("**Top Destination Matches:**")
        for name, score in ranked_destinations[:3]:
            st.write(f"- {name}: {score}")

    if settlement_lines:
        st.write("**Current Settlement Plan:**")
        for line in settlement_lines:
            st.write(line)

suggestion_cols = st.columns(4)
with suggestion_cols[0]:
    if st.button("Ask for hidden gems"):
        st.session_state["ai_chat_question"] = "Suggest hidden gems and offbeat spots for our trip with map links."
with suggestion_cols[1]:
    if st.button("Ask for food plan"):
        st.session_state["ai_chat_question"] = "Suggest the best food-focused plan for our group."
with suggestion_cols[2]:
    if st.button("Ask for budget help"):
        st.session_state["ai_chat_question"] = "Summarize our current trip expenses and tell who should pay whom."
with suggestion_cols[3]:
    if st.button("Ask itinerary advice"):
        st.session_state["ai_chat_question"] = "Improve our itinerary for better balance and flow."

question = st.text_area(
    "Ask TravelMind AI",
    value=st.session_state.get("ai_chat_question", ""),
    placeholder="Example: Is our saved destination a good fit for the group? Who should pay whom? Suggest hidden gems with maps."
)

if st.button("✨ Ask AI", type="primary", use_container_width=True):
    if not question.strip():
        st.warning("Please enter a question.")
    else:
        with st.spinner("Thinking..."):
            response_text, retrieved_sources = generate_ai_response(
                question=question.strip(),
                group_name=selected_group.group_name if selected_group else selected_group_name,
                members=member_names,
                group_avg=group_avg,
                ranked_destinations=ranked_destinations,
                active_destination=active_destination,
                trip_days=selected_group.trip_days if selected_group else None,
                saved_itinerary=selected_group.saved_itinerary if selected_group else None,
                total_expense=total_expense,
                balance_lines=balance_lines,
                settlement_lines=settlement_lines,
                group_id=selected_group_id
            )

        st.subheader("TravelMind AI Response")
        st.markdown(response_text)

        if retrieved_sources:
            st.divider()
            with st.expander("📚 View Retrieved RAG Sources"):
                for src in retrieved_sources:
                    st.markdown(src)
                    st.write("")

