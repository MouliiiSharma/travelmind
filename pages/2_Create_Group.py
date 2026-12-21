import streamlit as st
from database.db import SessionLocal, Group, Member
from utils.style_helper import (
    page_header, empty_state, active_index, remember_group, section_title,
)
from utils.chat_helper import render_persistent_chat

page_header('👥', 'Create your group', 'Add the people who are travelling together.', step='Step 1 of 7')

# ---------------------------------------------------
# Database helpers
# ---------------------------------------------------
def get_all_groups():
    db = SessionLocal()
    try:
        return db.query(Group).all()
    finally:
        db.close()

def create_group(group_name):
    db = SessionLocal()
    try:
        existing = db.query(Group).filter(Group.group_name == group_name).first()
        if existing:
            return False, "Group already exists."

        new_group = Group(group_name=group_name)
        db.add(new_group)
        db.commit()
        return True, f"Group '{group_name}' created successfully!"
    finally:
        db.close()

def get_group_members(group_id):
    db = SessionLocal()
    try:
        return db.query(Member).filter(Member.group_id == group_id).all()
    finally:
        db.close()

def add_member_to_group(group_id, member_name):
    db = SessionLocal()
    try:
        existing = (
            db.query(Member)
            .filter(Member.group_id == group_id, Member.member_name == member_name)
            .first()
        )

        if existing:
            return False, f"{member_name} is already in this group."

        new_member = Member(member_name=member_name, group_id=group_id)
        db.add(new_member)
        db.commit()
        return True, f"{member_name} added successfully!"
    finally:
        db.close()

def delete_member(member_id):
    db = SessionLocal()
    try:
        member = db.query(Member).filter(Member.id == member_id).first()
        if member:
            db.delete(member)
            db.commit()
            return True
        return False
    finally:
        db.close()

# ---------------------------------------------------
# Create New Group
# ---------------------------------------------------
st.subheader("Create a New Group")

col1, col2 = st.columns([3, 1])
with col1:
    group_name = st.text_input(
        "Group Name",
        placeholder="e.g. Goa Trip 2025",
        label_visibility="collapsed"
    )
with col2:
    create_clicked = st.button("➕ Create", type="primary", use_container_width=True)

if create_clicked:
    if group_name.strip() == "":
        st.warning("Please enter a group name.")
    else:
        success, message = create_group(group_name.strip())
        if success:
            st.success(message)
            st.rerun()
        else:
            st.warning(message)

st.divider()

# ---------------------------------------------------
# Fetch groups from DB
# ---------------------------------------------------
groups = get_all_groups()

if len(groups) == 0:
    st.info("No groups yet. Create one above to get started!")
    st.stop()

# ---------------------------------------------------
# Select Group
# ---------------------------------------------------
st.subheader("Select a Group")

group_labels = []
for group in groups:
    members = get_group_members(group.id)
    count = len(members)
    group_labels.append(
        f"{group.group_name} ({count} member{'s' if count != 1 else ''})"
    )

selected_label = st.selectbox("Choose a group", group_labels, index=active_index([g.id for g in groups]), label_visibility="collapsed")
selected_index = group_labels.index(selected_label)
selected_group = groups[selected_index]
remember_group(selected_group.id)

st.divider()

# ---------------------------------------------------
# Add Member
# ---------------------------------------------------
st.subheader(f"👥 Manage: {selected_group.group_name}")

col1, col2 = st.columns([3, 1])
with col1:
    member_name = st.text_input(
        "Member name",
        placeholder="Enter member name",
        label_visibility="collapsed"
    )
with col2:
    add_clicked = st.button("➕ Add", type="primary", use_container_width=True)

if add_clicked:
    name = member_name.strip()
    if name == "":
        st.warning("Please enter a member name.")
    else:
        success, message = add_member_to_group(selected_group.id, name)
        if success:
            st.success(message)
            st.rerun()
        else:
            st.warning(message)

# ---------------------------------------------------
# Show Members
# ---------------------------------------------------
members = get_group_members(selected_group.id)

if len(members) == 0:
    st.info("No members yet. Add one above!")
else:
    st.markdown(f"**{len(members)} member{'s' if len(members) != 1 else ''}:**")
    for member in members:
        col1, col2 = st.columns([5, 1])
        with col1:
            st.write(f"• {member.member_name}")
        with col2:
            if st.button("🗑️", key=f"del_{member.id}", help=f"Remove {member.member_name}"):
                deleted = delete_member(member.id)
                if deleted:
                    st.success(f"{member.member_name} removed successfully!")
                    st.rerun()

st.divider()

# ---------------------------------------------------
# All Groups Overview
# ---------------------------------------------------
with st.expander("📋 All Groups Overview"):
    all_groups = get_all_groups()
    for group in all_groups:
        members = get_group_members(group.id)
        count = len(members)
        st.markdown(f"**{group.group_name}** — {count} member{'s' if count != 1 else ''}")
        if members:
            for member in members:
                st.write(f"• {member.member_name}")

render_persistent_chat(selected_group.id)

