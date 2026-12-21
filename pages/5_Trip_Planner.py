import time
import streamlit as st
from utils.style_helper import (
    page_header, empty_state, active_index, remember_group, section_title,
    chips, progress_bar,
)
from utils.chat_helper import render_persistent_chat

from agents.itinerary_agent import (
    get_groups,
    get_group_by_id,
    get_group_members,
    get_group_preferences,
    run_itinerary_agent,
    save_trip_plan,
)
from data.destinations import destinations
from models.recommendation_engine import calculate_group_average_preferences

page_header('🗺️', 'Trip planner', 'A route-optimized itinerary, refined by Gemini and your travel knowledge base.', step='Step 4 of 7')

# ---------------------------------------------------
# Load groups
# ---------------------------------------------------
groups = get_groups()

if not groups:
    empty_state("👥", "No groups yet", "Create a group first, then come back here.")
    st.page_link("pages/2_Create_Group.py", label="Create a group", icon="👥")
    st.stop()

group_options = {group.group_name: group.id for group in groups}
selected_group_name = st.selectbox("Select Group", list(group_options.keys()), index=active_index(list(group_options.values())))
selected_group_id   = group_options[selected_group_name]
remember_group(selected_group_id)

selected_group = get_group_by_id(selected_group_id)
members        = get_group_members(selected_group_id)
preferences    = get_group_preferences(selected_group_id)

if not members:
    st.warning("No members found in this group.")
    st.stop()

member_names = [m.member_name for m in members]

# Load adapted preferences if they exist (Adaptive Learning)
import json
adapted_prefs = None
if selected_group and selected_group.adapted_preferences_json:
    try:
        adapted_prefs = json.loads(selected_group.adapted_preferences_json)
    except Exception:
        pass

if adapted_prefs:
    avg_prefs = adapted_prefs
else:
    avg_prefs = calculate_group_average_preferences(preferences) if preferences else {}

# ---------------------------------------------------
# Destination + days + budget selection
# ---------------------------------------------------
destination_list          = list(destinations.keys())
default_destination_index = 0

if selected_group and selected_group.selected_destination in destination_list:
    default_destination_index = destination_list.index(selected_group.selected_destination)

col1, col2, col3 = st.columns(3)

with col1:
    destination_name = st.selectbox(
        "Choose Destination",
        destination_list,
        index=default_destination_index
    )

with col2:
    default_days = selected_group.trip_days if selected_group and selected_group.trip_days else 4
    days = st.slider("Number of Days", 1, 10, default_days)

with col3:
    max_budget = st.slider("Max Activity Budget (INR)", 1000, 50000, 15000, step=1000)

if selected_group and selected_group.selected_destination:
    st.info(f"Saved final destination from Decision AI: **{selected_group.selected_destination}**")

# ---------------------------------------------------
# Group vs destination comparison
# ---------------------------------------------------
destination_profile = destinations[destination_name]
CATS = ["adventure", "food", "history", "nightlife", "nature", "budget"]
CAT_ICON = {"adventure": "🧗", "food": "🍜", "history": "🏛️", "nightlife": "🌙", "nature": "🌲", "budget": "💰"}

section_title("Group vs destination", f"how {destination_name} fits {selected_group_name}")
st.markdown(chips(["👥 " + n for n in member_names]), unsafe_allow_html=True)
st.write("")

left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.markdown("**Your group**" + (" 🧠 (adapted)" if adapted_prefs else ""))
        if avg_prefs:
            st.markdown(
                "".join(progress_bar(f"{CAT_ICON[c]} {c.title()}", round(float(avg_prefs.get(c, 0)), 1), 10, " / 10") for c in CATS),
                unsafe_allow_html=True,
            )
        else:
            st.caption("No preferences yet. The itinerary will be more generic.")
with right:
    with st.container(border=True):
        st.markdown(f"**{destination_name}**")
        st.markdown(
            "".join(progress_bar(f"{CAT_ICON[c]} {c.title()}", destination_profile[c], 10, " / 10") for c in CATS),
            unsafe_allow_html=True,
        )

st.divider()

# ---------------------------------------------------
# Session State Initialization
# ---------------------------------------------------
if "last_trip_api_call_time"  not in st.session_state:
    st.session_state["last_trip_api_call_time"]  = 0
if "generated_itinerary"      not in st.session_state:
    st.session_state["generated_itinerary"]      = None
if "generated_trip_group_id"  not in st.session_state:
    st.session_state["generated_trip_group_id"]  = None
if "generated_trip_destination" not in st.session_state:
    st.session_state["generated_trip_destination"] = None
if "generated_trip_days"      not in st.session_state:
    st.session_state["generated_trip_days"]      = None
if "last_trip_rag_result"     not in st.session_state:
    st.session_state["last_trip_rag_result"]     = None
if "blacklist"                not in st.session_state:
    st.session_state["blacklist"]                = []
if "optimized_data"           not in st.session_state:
    st.session_state["optimized_data"]           = None

# ---------------------------------------------------
# Re-routing helper
# ---------------------------------------------------
def swap_activity(activity_name):
    st.session_state["blacklist"].append(activity_name)
    with st.spinner(f"Swapping '{activity_name}' and re-routing..."):
        try:
            result = run_itinerary_agent(
                group_id         = selected_group_id,
                destination_name = destination_name,
                days             = days,
                max_budget       = max_budget,
                blacklist        = st.session_state["blacklist"]
            )
            if result["success"]:
                st.session_state["generated_itinerary"]       = result["itinerary_text"]
                st.session_state["generated_trip_group_id"]   = selected_group_id
                st.session_state["generated_trip_destination"] = destination_name
                st.session_state["generated_trip_days"]       = days
                st.session_state["last_trip_api_call_time"]   = time.time()
                st.session_state["last_trip_rag_result"]      = result["rag_result"]
                st.session_state["optimized_data"]            = result["optimized_data"]
                st.success("Activity swapped and route re-optimized successfully!")
                st.rerun()
            else:
                st.error(f"Re-routing failed: {result['error']}")
        except Exception as e:
            st.error(f"Error: {e}")

# ---------------------------------------------------
# Generate itinerary — delegates to Itinerary Agent
# ---------------------------------------------------
st.subheader("Generate Itinerary")
st.caption("This planner uses mathematical route optimization (TSP/clustering) + Gemini + RAG.")

generate_clicked = st.button("🪄 Generate AI Itinerary", type="primary", use_container_width=True)

if generate_clicked:
    now     = time.time()
    elapsed = now - st.session_state["last_trip_api_call_time"]

    if elapsed < 10:
        st.warning(f"Please wait {int(10 - elapsed)} more seconds before generating again.")
    else:
        st.session_state["blacklist"] = [] # reset blacklist on fresh generation
        with st.spinner("Itinerary Agent is generating optimized plan..."):
            try:
                result = run_itinerary_agent(
                    group_id         = selected_group_id,
                    destination_name = destination_name,
                    days             = days,
                    max_budget       = max_budget,
                    blacklist        = []
                )

                if result["success"]:
                    st.session_state["generated_itinerary"]       = result["itinerary_text"]
                    st.session_state["generated_trip_group_id"]   = selected_group_id
                    st.session_state["generated_trip_destination"] = destination_name
                    st.session_state["generated_trip_days"]       = days
                    st.session_state["last_trip_api_call_time"]   = time.time()
                    st.session_state["last_trip_rag_result"]      = result["rag_result"]
                    st.session_state["optimized_data"]            = result["optimized_data"]
                else:
                    st.error(f"Itinerary Agent failed: {result['error']}")

            except Exception as e:
                if "429" in str(e):
                    st.error("Rate limit reached. Please wait 15 seconds and try again.")
                else:
                    st.error(f"Error: {e}")

# ---------------------------------------------------
# Display generated itinerary
# ---------------------------------------------------
show_current_generated = (
    st.session_state.get("generated_itinerary")
    and st.session_state.get("generated_trip_group_id") == selected_group_id
)

if show_current_generated:
    opt_data = st.session_state.get("optimized_data")
    if opt_data:
        st.subheader("🗺️ Optimized Route Summary")
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Route Distance", f"{opt_data['total_distance']:.1f} km")
        m2.metric("Total Activity Cost", f"INR {opt_data['total_cost']:,}")
        m3.metric("Average Crowd Level", f"{opt_data['avg_crowd']}/10")

        if st.session_state["blacklist"]:
            if st.button("🧹 Reset Swaps (Re-include all activities)"):
                st.session_state["blacklist"] = []
                # Force regenerate
                st.session_state["last_trip_api_call_time"] = 0
                st.rerun()

        st.write("### 📅 Daily Route Timeline")
        for day in opt_data["days"]:
            with st.container(border=True):
                st.markdown(f"##### 📍 Day {day['day']} — (Distance: {day['day_distance']:.1f} km, Cost: INR {day['day_cost']})")
                cols = st.columns(3)
                for i, slot in enumerate(day["slots"]):
                    with cols[i]:
                        cat_emoji = {"adventure": "🏃‍♂️", "food": "🍲", "history": "🏛️", "nightlife": "🌙", "nature": "🌲", "budget": "🏷️"}
                        emoji = cat_emoji.get(slot["category"], "📍")
                        slot_icon = {"Morning": "🌅", "Afternoon": "☀️", "Evening": "🌆"}.get(slot["slot"], "")
                        travel = f"<span>🚗 +{slot['distance_from_prev']:.1f} km</span>" if slot["distance_from_prev"] > 0 else ""
                        st.markdown(
                            f'''<div class="tm-slot">
                                <small class="slot">{slot_icon} {slot["slot"]}</small>
                                <h5>{emoji} {slot["name"]}</h5>
                                <small>{slot["category"].title()}</small>
                                <p>{slot["description"]}</p>
                                <div class="meta"><span>⏱️ {slot["duration"]}h</span><span>💰 ₹{slot["cost"]:,.0f}</span><span>👥 Crowd {slot["crowd_level"]}/10</span>{travel}</div>
                            </div>''',
                            unsafe_allow_html=True,
                        )

                        if slot["name"] != "Relax / Free Time":
                            if st.button("🔄 Swap Slot", key=f"swap_{day['day']}_{slot['slot']}_{slot['name']}"):
                                swap_activity(slot["name"])

    st.subheader("📍 Refined AI Details & Local Tips")
    st.markdown(st.session_state["generated_itinerary"])

    save_col1, save_col2 = st.columns(2)

    with save_col1:
        if st.button("💾 Save This Itinerary to Group", type="primary", use_container_width=True):
            success = save_trip_plan(
                group_id         = selected_group_id,
                destination_name = st.session_state["generated_trip_destination"],
                days             = st.session_state["generated_trip_days"],
                itinerary_text   = st.session_state["generated_itinerary"],
            )

            if success:
                st.success("Itinerary saved successfully to the group.")
                st.rerun()
            else:
                st.error("Failed to save itinerary.")

    with save_col2:
        st.info(
            f"Will save: {st.session_state['generated_trip_destination']} • "
            f"{st.session_state['generated_trip_days']} days"
        )

    if st.session_state.get("last_trip_rag_result"):
        with st.expander("📚 Retrieved Travel Knowledge Used"):
            rag_result = st.session_state["last_trip_rag_result"]
            if rag_result.get("destination_filter"):
                st.write(f"**Detected destination filter:** {rag_result['destination_filter']}")
            for item in rag_result.get("results", []):
                st.markdown(f"**Source:** {item['source']}")
                st.markdown(f"**Chunk ID:** {item['chunk_id']}")
                st.write(item["text"])
                st.write("---")

st.divider()

# ---------------------------------------------------
# Saved itinerary
# ---------------------------------------------------
st.subheader("Saved Group Trip Plan")

if selected_group and selected_group.saved_itinerary:
    st.success("A saved itinerary already exists for this group.")
    st.markdown(selected_group.saved_itinerary)
    if selected_group.trip_days:
        st.caption(f"Saved trip duration: {selected_group.trip_days} days")
else:
    st.info("No itinerary saved yet for this group.")

render_persistent_chat(selected_group_id)
