import streamlit as st
import pandas as pd
import json
from collections import defaultdict
from utils.style_helper import (
    page_header, empty_state, active_index, remember_group, section_title,
)
from utils.chat_helper import render_persistent_chat

from agents.budget_agent import (
    parse_split_between,
    calculate_pairwise_settlements as agent_pairwise_settlements,
)
from database.db import SessionLocal, Group, Member, Preference, Expense, GroupPin
from models.recommendation_engine import (
    calculate_group_average_preferences,
    calculate_conflict_scores,
    build_member_profiles,
    recommend_destinations,
)


PREFERENCE_FIELDS = ["adventure", "food", "history", "nightlife", "nature", "budget"]


def format_inr(value):
    return f"₹{value:,.0f}"


def get_groups(db):
    return db.query(Group).order_by(Group.id.desc()).all()


def get_members(db, group_id):
    return db.query(Member).filter(Member.group_id == group_id).all()


def get_preferences(db, group_id):
    return db.query(Preference).filter(Preference.group_id == group_id).all()


def get_expenses(db, group_id):
    return db.query(Expense).filter(Expense.group_id == group_id).order_by(Expense.id.desc()).all()


def get_ranked_destinations(members, preferences, adapted_json=None):
    if not members or not preferences:
        return [], {}, {}

    avg_prefs = None
    if adapted_json:
        try:
            avg_prefs = json.loads(adapted_json)
        except Exception:
            avg_prefs = None
    if not avg_prefs:
        avg_prefs = calculate_group_average_preferences(preferences)
    conflict_scores = calculate_conflict_scores(preferences)
    member_profiles = build_member_profiles(members, preferences)
    ranked_results = recommend_destinations(avg_prefs, conflict_scores, member_profiles)

    return ranked_results, avg_prefs, conflict_scores


def calculate_expense_summary(members, expenses):
    paid = defaultdict(float)
    owed = defaultdict(float)
    involved_members = set()
    total_expense = 0
    expense_rows = []

    member_map = {m.id: m.member_name for m in members}

    for exp in expenses:
        amount = float(exp.amount or 0)
        total_expense += amount

        payer_id = exp.paid_by_member_id
        participants = parse_split_between(exp.split_between)

        if not participants:
            participants = [m.id for m in members]

        share = amount / len(participants) if participants else 0

        paid[payer_id] += amount
        involved_members.add(payer_id)

        for pid in participants:
            owed[pid] += share
            involved_members.add(pid)

        expense_rows.append(
            {
                "Title": exp.title,
                "Category": exp.category,
                "Amount": format_inr(amount),
                "Paid By": member_map.get(payer_id, f"Member {payer_id}"),
                "Split Members": len(participants),
            }
        )

    balances = []
    net_balances = {}

    for member in members:
        net = round(paid[member.id] - owed[member.id], 2)
        net_balances[member.id] = net

        if net > 0:
            net_display = f"+{format_inr(net)}"
        elif net < 0:
            net_display = f"-{format_inr(abs(net))}"
        else:
            net_display = "₹0"

        balances.append(
            {
                "Member": member.member_name,
                "Paid": format_inr(round(paid[member.id], 2)),
                "Owes": format_inr(round(owed[member.id], 2)),
                "Net": net_display,
            }
        )

    return {
        "total_expense": round(total_expense, 2),
        "balances": balances,
        "net_balances": net_balances,
        "expense_rows": expense_rows,
        "involved_members": involved_members,
    }


def calculate_pairwise_settlements(members, net_balances):
    return [
        f"{t['from']} pays {t['to']} {format_inr(t['amount'])}"
        for t in agent_pairwise_settlements(members, net_balances)
    ]


def get_group_health(members, preferences, expense_summary):
    member_ids = {m.id for m in members}
    pref_member_ids = {p.member_id for p in preferences}

    missing_pref_ids = member_ids - pref_member_ids
    missing_pref_members = [m.member_name for m in members if m.id in missing_pref_ids]

    destination_ready = len(members) > 0 and len(pref_member_ids) == len(member_ids)

    pref_completion_pct = round((len(pref_member_ids) / len(members)) * 100, 1) if members else 0
    expense_participation_pct = round((len(expense_summary["involved_members"]) / len(members)) * 100, 1) if members else 0

    return {
        "missing_pref_members": missing_pref_members,
        "pref_completion_pct": pref_completion_pct,
        "expense_participation_pct": expense_participation_pct,
        "destination_ready": destination_ready,
    }


page_header('🧭', 'Trip dashboard', 'Readiness, destination, spending and settlement at a glance.')

db = SessionLocal()

try:
    groups = get_groups(db)

    if not groups:
        empty_state("👥", "No groups yet", "Create a group first, then come back here.")
        st.page_link("pages/2_Create_Group.py", label="Create a group", icon="👥")
        st.stop()

    group_options = {f"{group.group_name} (ID: {group.id})": group.id for group in groups}
    selected_group_label = st.selectbox(
        "Select Group", list(group_options.keys()), index=active_index(list(group_options.values()))
    )
    selected_group_id = group_options[selected_group_label]
    remember_group(selected_group_id)

    selected_group = db.query(Group).filter(Group.id == selected_group_id).first()
    members = get_members(db, selected_group_id)
    preferences = get_preferences(db, selected_group_id)
    expenses = get_expenses(db, selected_group_id)

    ranked_results, avg_prefs, conflict_scores = get_ranked_destinations(
        members, preferences, selected_group.adapted_preferences_json
    )
    top_three = ranked_results[:3]

    expense_summary = calculate_expense_summary(members, expenses)
    settlements = calculate_pairwise_settlements(members, expense_summary["net_balances"])
    group_health = get_group_health(members, preferences, expense_summary)

    shown_destination = selected_group.selected_destination if selected_group.selected_destination else (
        top_three[0]["destination"] if top_three else "Not ready"
    )

    # 1. Quick Navigation (2x4 grid including Shared Pinboard)
    st.markdown("### 🗺️ Trip Control Board")
    nav1, nav2, nav3, nav4 = st.columns(4)
    with nav1:
        st.page_link("pages/2_Create_Group.py", label="Manage Group", icon="👥")
        st.page_link("pages/6_Expense_Tracker.py", label="Expense Tracker", icon="💸")
    with nav2:
        st.page_link("pages/3_Group_Preferences.py", label="Preferences", icon="🎯")
        st.page_link("pages/7_AI_Chat.py", label="AI Co-Pilot", icon="💬")
    with nav3:
        st.page_link("pages/4_Group_Decision_AI.py", label="Decision AI", icon="🌍")
        st.page_link("pages/9_Trip_Documents.py", label="Trip Documents", icon="📎")
    with nav4:
        st.page_link("pages/5_Trip_Planner.py", label="Trip Planner", icon="🗺️")
        st.page_link("pages/10_Shared_Pinboard.py", label="Shared Pinboard", icon="📌")

    st.divider()

    # 2. Key Metrics Row
    num_pins = db.query(GroupPin).filter(GroupPin.group_id == selected_group_id).count()
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Destination", shown_destination)
    m2.metric("Group Members", len(members))
    m3.metric("Total Spent", format_inr(expense_summary["total_expense"]))
    m4.metric("Shared Board Pins", num_pins)
    m5.metric("Trip Duration", f"{selected_group.trip_days} days" if selected_group.trip_days else "Not set")

    st.divider()

    # 3. Middle Columns: Group Readiness vs Destination comparison
    left, right = st.columns(2)

    with left:
        st.markdown("### 🏥 Group Readiness & Preferences")
        with st.container(border=True):
            st.markdown("#### Readiness Status")
            h1, h2, h3 = st.columns(3)
            h1.metric("Prefs Submitted", f"{group_health['pref_completion_pct']}%")
            h2.metric("Expense Participants", f"{group_health['expense_participation_pct']}%")
            h3.metric("Ready for AI Planner", "Yes" if group_health["destination_ready"] else "No")

            if group_health["missing_pref_members"]:
                st.warning("⏳ Missing preferences: " + ", ".join(group_health["missing_pref_members"]))
            else:
                st.success("✅ All members have submitted preferences.")

            non_participants = [m.member_name for m in members if m.id not in expense_summary["involved_members"]]
            if expenses:
                if non_participants:
                    st.info("💡 No expense participation yet from: " + ", ".join(non_participants))
                else:
                    st.success("✅ All members are included in expense tracking.")
            else:
                st.info("💡 No expenses added yet.")

        st.write("")
        with st.container(border=True):
            st.markdown("#### Group Preference Snapshot")
            if preferences:
                snapshot_df = pd.DataFrame(
                    {
                        "Category": [field.title() for field in PREFERENCE_FIELDS],
                        "Group Avg": [avg_prefs[field] for field in PREFERENCE_FIELDS],
                        "Conflict": [conflict_scores[field] for field in PREFERENCE_FIELDS],
                    }
                )
                st.dataframe(snapshot_df, use_container_width=True, hide_index=True)
            else:
                st.info("No preferences saved yet.")

    with right:
        st.markdown("### 🌍 Top 3 Destination Comparison")

        if top_three:
            for i, result in enumerate(top_three, start=1):
                with st.container(border=True):
                    c1, c2, c3 = st.columns(3)
                    c1.markdown(f"**#{i} {result['destination']}**")
                    c2.metric("Hybrid Score", result["hybrid_score"])
                    c3.metric("Cosine Similarity", f"{result['cosine_percent']}%")

                    if "fairness_score" in result:
                        st.caption(f"Fairness Score: {result['fairness_score']}")

                    if selected_group.selected_destination == result["destination"]:
                        st.success("This is the currently saved final destination.")
        else:
            st.info("Destination ranking will appear after preferences are available.")

    st.divider()

    # 4. Lower Columns: Pinboard Preview vs Saved Itinerary
    col_pins, col_itin = st.columns(2)

    with col_pins:
        st.markdown("### 📌 Shared Scrapbook Preview")
        recent_pins = db.query(GroupPin).filter(GroupPin.group_id == selected_group_id).order_by(GroupPin.created_at.desc()).limit(3).all()
        if recent_pins:
            for pin in recent_pins:
                with st.container(border=True):
                    st.markdown(f"**{pin.title}**")
                    st.caption(f"Pinned by {pin.member_name} • {pin.item_type.title()}")
                    if pin.content:
                        st.write(pin.content[:120] + ("..." if len(pin.content) > 120 else ""))
        else:
            st.info("No pins on the shared board yet. Drop location pins, scrapbook notes, or links on the Shared Pinboard page!")

    with col_itin:
        st.markdown("### 🗺️ Saved Itinerary")
        if selected_group.saved_itinerary:
            with st.container(border=True):
                # Show first 400 characters, then offer a button link
                itin_preview = selected_group.saved_itinerary
                st.markdown(itin_preview[:550] + ("..." if len(itin_preview) > 550 else ""))
                st.write("")
                st.page_link("pages/5_Trip_Planner.py", label="Open Trip Planner to view full daily schedule", icon="🗺️")
        else:
            st.info("No itinerary saved yet. Open the Trip Planner to generate a custom itinerary using constraint-based routing!")

    st.divider()

    # 5. Financial Overview: Net Balances Chart vs Members & Recent Expenses
    col_m_bal, col_m_exp = st.columns(2)

    with col_m_bal:
        st.markdown("### 📊 Expense Net Balances")
        member_id_to_name = {m.id: m.member_name for m in members}
        if expense_summary["net_balances"]:
            chart_data = pd.DataFrame([
                {"Member": member_id_to_name.get(mid, f"Member {mid}"), "Net Balance (INR)": net}
                for mid, net in expense_summary["net_balances"].items()
            ])
            st.bar_chart(chart_data, x="Member", y="Net Balance (INR)", color="#c2410c")

            if settlements:
                st.markdown("**Settlement Plan:**")
                for line in settlements:
                    st.success(line)
            elif expenses:
                st.success("All balances are already settled.")
        else:
            st.info("No expenses tracked yet.")

    with col_m_exp:
        st.markdown("### 👥 Members & Recent Expenses")
        with st.container(border=True):
            st.markdown("#### Group Members Overview")
            if members:
                pref_member_ids = {p.member_id for p in preferences}
                rows = []
                for member in members:
                    member_expense_count = sum(
                        1 for e in expenses
                        if e.paid_by_member_id == member.id or member.id in parse_split_between(e.split_between)
                    )
                    rows.append({
                        "Member": member.member_name,
                        "Preferences Saved": "Yes" if member.id in pref_member_ids else "No",
                        "Expense Entries": member_expense_count,
                    })
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            else:
                st.info("No members found in this group.")

        st.write("")
        with st.container(border=True):
            st.markdown("#### Recent Expenses")
            if expense_summary["expense_rows"]:
                st.dataframe(pd.DataFrame(expense_summary["expense_rows"][:5]), use_container_width=True, hide_index=True)
            else:
                st.info("No expenses added yet.")

    st.divider()

    # 6. Recommended Next Actions
    st.markdown("### ⚡ Recommended Next Actions")
    actions = []
    if len(members) == 0:
        actions.append("Add members from the Travel Groups page.")
    if len(preferences) < len(members):
        actions.append("Complete all member preferences.")
    if group_health["destination_ready"] and not selected_group.selected_destination:
        actions.append("Open Decision AI and save a final destination.")
    if selected_group.selected_destination and not selected_group.saved_itinerary:
        actions.append("Open Trip Planner and save an itinerary.")
    if len(expenses) == 0:
        actions.append("Start adding shared expenses on the Expense Tracker page.")
    if len(expenses) > 0 and settlements:
        actions.append("Review settlement plan and settle up pending balances.")

    with st.container(border=True):
        if actions:
            for action in actions:
                st.markdown(f"- {action}")
        else:
            st.success("🎉 This group is fully prepared and on track!")

    # 7. Persistent AI Chat Assistant
    render_persistent_chat(selected_group_id)

finally:
    db.close()

