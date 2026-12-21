import streamlit as st
import base64
from database.db import SessionLocal, Group, GroupPin
from utils.style_helper import (
    page_header, empty_state, active_index, remember_group, section_title,
)
from utils.chat_helper import render_persistent_chat


page_header('📌', 'Shared pinboard', 'Drop places, links and notes your group wants to visit.')

# ------------------------------------------------------------------
# DB helper functions
# ------------------------------------------------------------------

def get_all_groups():
    db = SessionLocal()
    try:
        return db.query(Group).all()
    finally:
        db.close()


def get_group_pins(group_id):
    db = SessionLocal()
    try:
        return db.query(GroupPin).filter(GroupPin.group_id == group_id).order_by(GroupPin.created_at.desc()).all()
    finally:
        db.close()


def add_group_pin(group_id, member_name, title, item_type, content, coords=None):
    db = SessionLocal()
    try:
        pin = GroupPin(
            group_id=group_id,
            member_name=member_name,
            title=title,
            item_type=item_type,
            content=content,
            coords=coords
        )
        db.add(pin)
        db.commit()
        return True
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()


def delete_group_pin(pin_id):
    db = SessionLocal()
    try:
        pin = db.query(GroupPin).filter(GroupPin.id == pin_id).first()
        if pin:
            db.delete(pin)
            db.commit()
            return True
        return False
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()

# ------------------------------------------------------------------
# Group Selection
# ------------------------------------------------------------------
groups = get_all_groups()

if not groups:
    empty_state("👥", "No groups yet", "Create a group first, then come back here.")
    st.page_link("pages/2_Create_Group.py", label="Create a group", icon="👥")
    st.stop()

group_options = {g.group_name: g.id for g in groups}
selected_group_name = st.selectbox("Select Group", list(group_options.keys()), index=active_index(list(group_options.values())))
selected_group_id   = group_options[selected_group_name]
remember_group(selected_group_id)

# Fetch pins
pins = get_group_pins(selected_group_id)

st.divider()

# ------------------------------------------------------------------
# Form to Drop a Pin
# ------------------------------------------------------------------
st.subheader("📍 Drop a New Pin")

with st.expander("➕ Add an attraction, note, or link to the board"):
    with st.form("add_pin_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            member_name = st.text_input("Your Name", placeholder="e.g. Alice")
            title = st.text_input("Spot / Item Name", placeholder="e.g. Curries Shack or Amber Fort Sunset")
            item_type = st.selectbox("Type", ["location", "link", "note"])
        
        with col2:
            content = st.text_area("Description / Link URL", placeholder="Pasted links, description, or tips here.")
            
            # Lat/Long coords if it's a location
            coords = None
            if item_type == "location":
                coords = st.text_input("Coordinates (Optional lat,lon)", placeholder="e.g. 15.5420, 73.7550", help="Adding lat,lon lets the itinerary route optimizer prioritize this spot geographically!")

        submit = st.form_submit_button("📌 Pin to Board", type="primary")
        if submit:
            if not member_name.strip() or not title.strip():
                st.error("Please provide both your name and a title for the pin.")
            else:
                success = add_group_pin(
                    group_id=selected_group_id,
                    member_name=member_name.strip(),
                    title=title.strip(),
                    item_type=item_type,
                    content=content.strip() if content else "",
                    coords=coords.strip() if coords else None
                )
                if success:
                    st.success(f"Pinned '{title}' successfully!")
                    st.rerun()
                else:
                    st.error("Failed to save pin to database.")

st.divider()

# ------------------------------------------------------------------
# Pinterest-Style Grid Display
# ------------------------------------------------------------------
st.subheader("🖼️ Shared Scrapbook Board")

if not pins:
    st.info("No pins on the board yet. Alice, Bob, and friends can start pinning locations, links, or notes above!")
else:
    # Render pins in columns
    num_cols = 3
    cols = st.columns(num_cols)
    
    # Simple color indicator badges
    type_badges = {
        "location": "📍 Location",
        "link": "🔗 Link",
        "note": "📝 Note"
    }
    
    for idx, pin in enumerate(pins):
        col_idx = idx % num_cols
        with cols[col_idx]:
            with st.container(border=True):
                # Header with delete button
                c_title, c_del = st.columns([4, 1])
                with c_title:
                    st.markdown(f"**{pin.title}**")
                with c_del:
                    if st.button("🗑️", key=f"del_pin_{pin.id}"):
                        if delete_group_pin(pin.id):
                            st.success("Deleted!")
                            st.rerun()
                            
                # Badge type
                st.caption(f"{type_badges.get(pin.item_type, '📌')} • Pinned by {pin.member_name}")
                
                # Content
                if pin.item_type == "link" and pin.content.startswith("http"):
                    st.markdown(f"[Visit Link]({pin.content})")
                else:
                    st.write(pin.content)
                    
                if pin.coords:
                    st.caption(f"Coordinates: {pin.coords}")

# ------------------------------------------------------------------
# Persistent Chat Copilot
# ------------------------------------------------------------------
render_persistent_chat(selected_group_id)
