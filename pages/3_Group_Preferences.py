import streamlit as st
from utils.style_helper import (
    page_header, empty_state, active_index, remember_group, section_title,
)
from utils.chat_helper import render_persistent_chat

from agents.preference_agent import (
    extract_preferences_from_text,
    get_all_groups,
    get_group_members,
    get_member_preference,
    save_or_update_preference,
)

page_header('🎯', 'Travel preferences', 'Tell us what each traveller loves, using sliders or plain English.', step='Step 2 of 7')

PREFERENCE_KEYS = ["adventure", "food", "history", "nightlife", "nature", "budget"]



# ---------------------------------------------------
# Load groups
# ---------------------------------------------------
groups = get_all_groups()

if len(groups) == 0:
    empty_state("👥", "No groups yet", "Create a group first, then come back here.")
    st.page_link("pages/2_Create_Group.py", label="Create a group", icon="👥")
    st.stop()

# ---------------------------------------------------
# Group selection
# ---------------------------------------------------
group_names = [group.group_name for group in groups]
selected_group_name = st.selectbox("Select Group", group_names, index=active_index([g.id for g in groups]))

selected_group = next(group for group in groups if group.group_name == selected_group_name)
remember_group(selected_group.id)
members = get_group_members(selected_group.id)

if len(members) == 0:
    st.warning("This group has no members. Please add members first in Page 2.")
    st.stop()

st.caption(f"Setting preferences for **{selected_group.group_name}**. Budget = how much you prefer affordable travel.")
st.divider()

# ---------------------------------------------------
# Preference form
# ---------------------------------------------------
for member in members:
    existing_pref = get_member_preference(selected_group.id, member.id)

    default_values = {
        "adventure": existing_pref.adventure if existing_pref else 3,
        "food": existing_pref.food if existing_pref else 3,
        "history": existing_pref.history if existing_pref else 3,
        "nightlife": existing_pref.nightlife if existing_pref else 3,
        "nature": existing_pref.nature if existing_pref else 3,
        "budget": existing_pref.budget if existing_pref else 3,
    }

    with st.expander(f"👤 {member.member_name}", expanded=True):
        input_mode = st.radio(
            f"Choose input method for {member.member_name}",
            ["Manual Sliders", "Natural Language"],
            horizontal=True,
            key=f"mode_{member.id}"
        )

        if input_mode == "Natural Language":
            st.caption("Describe this member's travel style in normal language.")

            nl_text = st.text_area(
                f"{member.member_name} - Describe preferences",
                placeholder="Example: I want mountains, peaceful places, cafés, nature, light trekking, and affordable options.",
                key=f"nl_text_{member.id}",
                height=120
            )

            if st.button(f"✨ Extract AI Preferences for {member.member_name}", key=f"extract_{member.id}"):
                if not nl_text.strip():
                    st.warning("Please enter some text first.")
                else:
                    try:
                        extracted_scores, model_used = extract_preferences_from_text(nl_text)
                        st.session_state[f"ai_pref_{member.id}"] = extracted_scores
                        if model_used in ("fallback", "error"):
                            st.warning("Gemini is unavailable right now, so neutral default scores were used. Adjust the sliders manually or try again shortly.")
                        else:
                            st.success(f"AI extracted preferences using {model_used}")
                        st.json(extracted_scores)
                    except Exception as e:
                        st.error(f"Error extracting preferences: {e}")

            if f"ai_pref_{member.id}" in st.session_state:
                default_values = st.session_state[f"ai_pref_{member.id}"]

        st.caption("Rate each category from 1 (not interested) to 5 (love it).")
        _icons = {"adventure": "🧗", "food": "🍜", "history": "🏛️", "nightlife": "🌙", "nature": "🌲", "budget": "💰"}
        _values = {}
        _row1 = st.columns(3)
        _row2 = st.columns(3)
        for _col, _key in zip(_row1 + _row2, PREFERENCE_KEYS):
            with _col:
                _values[_key] = st.slider(
                    f"{_icons[_key]} {_key.title()}",
                    1, 5,
                    default_values[_key],
                    key=f"{_key}_{member.id}",
                )
        adventure, food, history = _values["adventure"], _values["food"], _values["history"]
        nightlife, nature, budget = _values["nightlife"], _values["nature"], _values["budget"]

        if st.button(f"💾 Save Preferences for {member.member_name}", key=f"save_{member.id}", type="primary"):
            save_or_update_preference(
                selected_group.id,
                member.id,
                adventure,
                food,
                history,
                nightlife,
                nature,
                budget
            )
            st.success(f"Preferences saved for {member.member_name}!")

        st.divider()

# ---------------------------------------------------
# Summary view
# ---------------------------------------------------
st.subheader("📋 Current Preference Summary")

for member in members:
    pref = get_member_preference(selected_group.id, member.id)
    if pref:
        st.markdown(f"**{member.member_name}**")
        st.write(
            f"Adventure: {pref.adventure} | "
            f"Food: {pref.food} | "
            f"History: {pref.history} | "
            f"Nightlife: {pref.nightlife} | "
            f"Nature: {pref.nature} | "
            f"Budget: {pref.budget}"
        )
        st.divider()

render_persistent_chat(selected_group.id)

