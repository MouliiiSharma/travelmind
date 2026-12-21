import streamlit as st
from utils.style_helper import (
    page_header, empty_state, active_index, remember_group, section_title,
    rank_card, progress_bar, chips, stat_tile,
)
from utils.chat_helper import render_persistent_chat

from agents.recommendation_agent import run_recommendation_agent, save_selected_destination, get_groups
from agents.conflict_agent import generate_conflict_analysis

page_header('🌍', 'Decision AI', 'A fair, explainable destination pick for the whole group.', step='Step 3 of 7')


groups = get_groups()

if not groups:
    empty_state("👥", "No groups yet", "Create a group first, then come back here.")
    st.page_link("pages/2_Create_Group.py", label="Create a group", icon="👥")
    st.stop()

group_options = {group.group_name: group.id for group in groups}
selected_group_name = st.selectbox("Select Group", list(group_options.keys()), index=active_index(list(group_options.values())))
selected_group_id = group_options[selected_group_name]
remember_group(selected_group_id)

recommendation_result = run_recommendation_agent(selected_group_id)

if not recommendation_result["success"]:
    st.warning(recommendation_result["error"])
    st.stop()

selected_group = recommendation_result["group"]
members = recommendation_result["members"]
preferences = recommendation_result["preferences"]
avg_prefs = recommendation_result["avg_prefs"]
conflict_scores = recommendation_result["conflict_scores"]
ranked_results = recommendation_result["ranked_results"]
best_result = recommendation_result["best_result"]
group_cluster = recommendation_result["group_cluster"]
best_destination_cluster = recommendation_result["best_destination_cluster"]
explanation_markdown = recommendation_result["explanation_markdown"]

import json

adapted_prefs = None
if selected_group.adapted_preferences_json:
    try:
        adapted_prefs = json.loads(selected_group.adapted_preferences_json)
    except Exception:
        pass

CATS = ["adventure", "food", "history", "nightlife", "nature", "budget"]
CAT_ICON = {"adventure": "🧗", "food": "🍜", "history": "🏛️", "nightlife": "🌙", "nature": "🌲", "budget": "💰"}
shown_prefs = adapted_prefs or avg_prefs

# ---------------------------------------------------
# Group snapshot
# ---------------------------------------------------
st.markdown(chips(["👥 " + m.member_name for m in members]), unsafe_allow_html=True)
st.write("")

t1, t2, t3, t4 = st.columns(4)
t1.markdown(stat_tile("Top pick", best_result["destination"]), unsafe_allow_html=True)
t2.markdown(stat_tile("Match score", f"{best_result['hybrid_score']:.0f}%"), unsafe_allow_html=True)
t3.markdown(stat_tile("Persona", group_cluster["label"].replace(" Travelers", "")), unsafe_allow_html=True)
t4.markdown(stat_tile("Biggest clash", max(conflict_scores, key=conflict_scores.get).title()), unsafe_allow_html=True)

st.write("")
if selected_group.selected_destination:
    st.info(f"📍 Saved destination for this group: **{selected_group.selected_destination}**")
    if selected_group.learning_feedback:
        st.caption(f"🧠 {selected_group.learning_feedback}")

# ---------------------------------------------------
# Recommendations
# ---------------------------------------------------
section_title("Top destinations", "ranked by fairness + similarity")

for i, result in enumerate(ranked_results[:3], start=1):
    st.markdown(
        rank_card(
            i,
            result["destination"],
            f"Fairness {result['fairness_score']}  ·  Cosine similarity {result['cosine_percent']}%",
            f"{result['hybrid_score']:.0f}",
            "hybrid score",
        ),
        unsafe_allow_html=True,
    )

with st.expander("📖 Why this destination? (decision logic)"):
    st.markdown(explanation_markdown)

# ---------------------------------------------------
# Profile + conflicts
# ---------------------------------------------------
section_title("Group profile", "what the group wants vs. where it disagrees")

left, right = st.columns(2)
with left:
    with st.container(border=True):
        title = "Adaptive profile 🧠 (system learned)" if adapted_prefs else "Average preference profile"
        st.markdown(f"**{title}**")
        st.markdown(
            "".join(progress_bar(f"{CAT_ICON[c]} {c.title()}", round(float(shown_prefs.get(c, 0)), 1), 10, " / 10") for c in CATS),
            unsafe_allow_html=True,
        )
with right:
    with st.container(border=True):
        st.markdown("**Disagreement by category**")
        st.caption("Higher means members want very different things.")
        st.markdown(
            "".join(progress_bar(f"{CAT_ICON[c]} {c.title()}", conflict_scores[c], 8, " / 8") for c in CATS),
            unsafe_allow_html=True,
        )

# ---------------------------------------------------
# Personas
# ---------------------------------------------------
section_title("Traveller personas", "K-Means clustering")
p1, p2 = st.columns(2)
with p1:
    with st.container(border=True):
        st.caption("YOUR GROUP IS")
        st.markdown(f"### {group_cluster['label']}")
        st.markdown(chips(group_cluster["destinations"]), unsafe_allow_html=True)
with p2:
    with st.container(border=True):
        st.caption("TOP PICK BELONGS TO")
        st.markdown(f"### {best_destination_cluster['label']}")
        st.markdown(chips(best_destination_cluster["destinations"]), unsafe_allow_html=True)

if best_result["destination"] in group_cluster["destinations"]:
    st.success(
        f"**{best_result['destination']}** sits in the same cluster as your persona, **{group_cluster['label']}**. A strong match."
    )
else:
    st.warning(
        f"Your persona is **{group_cluster['label']}**, but **{best_result['destination']}** comes from "
        f"**{best_destination_cluster['label']}**. The hybrid engine found it the fairest compromise."
    )

# ---------------------------------------------------
# AI analysis
# ---------------------------------------------------
section_title("AI conflict analyzer", "plain-language compromise advice")

if st.button("🧠 Generate AI conflict analysis", type="primary", use_container_width=True):
    with st.spinner("Analyzing group conflicts and compromise patterns..."):
        conflict_result = generate_conflict_analysis(
            members=members,
            preferences=preferences,
            avg_prefs=avg_prefs,
            conflict_scores=conflict_scores,
            ranked_results=ranked_results,
        )
    with st.container(border=True):
        st.caption(f"Generated using: {conflict_result['model_used']}")
        st.markdown(conflict_result["analysis_text"])

# ---------------------------------------------------
# Save
# ---------------------------------------------------
section_title("Lock it in", "save the group's final destination")

sv1, sv2 = st.columns([3, 1])
with sv1:
    destination_to_save = st.selectbox(
        "Choose destination to save for this group",
        [result["destination"] for result in ranked_results],
        label_visibility="collapsed",
    )
with sv2:
    save_clicked = st.button("✅ Save destination", type="primary", use_container_width=True)

if save_clicked:
    success = save_selected_destination(selected_group_id, destination_to_save)

    if success:
        st.success(f"{destination_to_save} saved successfully for group '{selected_group_name}'.")
        st.rerun()
    else:
        st.error("Failed to save destination.")

render_persistent_chat(selected_group_id)
