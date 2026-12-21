import streamlit as st
import pandas as pd
from utils.style_helper import (
    page_header, empty_state, active_index, remember_group, section_title, chips,
)
from utils.chat_helper import render_persistent_chat

from agents.budget_agent import (
    get_all_groups,
    get_group_by_id,
    get_group_members,
    get_group_expenses,
    add_expense,
    delete_expense,
    parse_split_between,
    calculate_member_balances,
    calculate_pairwise_settlements,
    format_inr,
    run_budget_prediction,
    run_budget_forecast,
)

page_header('💸', 'Expenses & budget', 'Split costs fairly, settle up in the fewest transfers and forecast the final bill.', step='Step 5 of 7')

# ---------------------------------------------------
# Load groups
# ---------------------------------------------------
groups = get_all_groups()

if len(groups) == 0:
    empty_state("👥", "No groups yet", "Create a group first, then come back here.")
    st.page_link("pages/2_Create_Group.py", label="Create a group", icon="👥")
    st.stop()

group_names         = [group.group_name for group in groups]
selected_group_name = st.selectbox("Select Group", group_names, index=active_index([g.id for g in groups]))

selected_group = next(group for group in groups if group.group_name == selected_group_name)
remember_group(selected_group.id)
members        = get_group_members(selected_group.id)

if len(members) == 0:
    st.warning("This group has no members yet. Please add members first.")
    st.stop()

member_name_to_id = {member.member_name: member.id for member in members}
member_id_to_name = {member.id: member.member_name for member in members}

_bits = [f"👥 {len(members)} members"]
if selected_group.selected_destination:
    _bits.append(f"📍 {selected_group.selected_destination}")
if selected_group.trip_days:
    _bits.append(f"🗓️ {selected_group.trip_days} days")
st.markdown(chips(_bits), unsafe_allow_html=True)

expenses      = get_group_expenses(selected_group.id)
current_spend = sum(float(exp.amount) for exp in expenses) if expenses else 0.0

st.divider()

# ---------------------------------------------------
# ML Budget Prediction — delegates to Budget Agent
# ---------------------------------------------------
st.subheader("🤖 Trip Budget Prediction")

default_destination       = selected_group.selected_destination if selected_group.selected_destination else "Goa"
available_destinations    = ["Jaipur", "Rishikesh", "Manali", "Shimla", "Goa", "Kerala", "Bangkok", "Dubai"]
default_destination_index = available_destinations.index(default_destination) if default_destination in available_destinations else 0
default_days              = selected_group.trip_days if selected_group.trip_days else 4

col1, col2 = st.columns(2)

with col1:
    destination = st.selectbox(
        "Destination", available_destinations,
        index=default_destination_index, key="budget_destination"
    )
    duration_days = st.number_input(
        "Trip Duration (Days)", min_value=2, max_value=10,
        value=default_days, step=1, key="budget_duration_days"
    )
    travelers = st.number_input(
        "Number of Travelers", min_value=1, max_value=20,
        value=len(members), step=1, key="budget_travelers"
    )
    accommodation_type = st.selectbox(
        "Accommodation Type", ["Budget", "Standard", "Luxury"], key="budget_accommodation"
    )

with col2:
    transport_mode = st.selectbox(
        "Transport Mode", ["Bus", "Train", "Car", "Flight"], key="budget_transport"
    )
    food_level = st.selectbox(
        "Food Preference Level", ["Low", "Medium", "High"], key="budget_food"
    )
    activity_level = st.selectbox(
        "Activity Level", ["Low", "Medium", "High"], key="budget_activity"
    )
    season = st.selectbox(
        "Season", ["Off-season", "Normal", "Peak"], key="budget_season"
    )

if st.button("📊 Predict Trip Budget", type="primary", use_container_width=True, key="predict_budget_btn"):
    try:
        # → delegate to Budget Agent
        result = run_budget_prediction(
            destination        = destination,
            duration_days      = duration_days,
            travelers          = travelers,
            accommodation_type = accommodation_type,
            transport_mode     = transport_mode,
            food_level         = food_level,
            activity_level     = activity_level,
            season             = season,
        )
        st.success("Budget prediction generated successfully!")
        m1, m2 = st.columns(2)
        with m1:
            st.metric("Estimated Total Expense",       format_inr(result["estimated_total_expense"]))
        with m2:
            st.metric("Estimated Expense Per Person",  format_inr(result["expense_per_person"]))
    except Exception as e:
        st.error(f"Could not generate budget prediction: {e}")

st.divider()

# ---------------------------------------------------
# Add Expense Form
# ---------------------------------------------------
st.subheader("➕ Add New Expense")

col1, col2 = st.columns(2)

with col1:
    expense_title = st.text_input("Expense Title", placeholder="e.g. Hotel Booking")
    amount        = st.number_input("Amount", min_value=1.0, step=1.0)

with col2:
    paid_by_name = st.selectbox("Paid By", list(member_name_to_id.keys()))
    category     = st.selectbox(
        "Category", ["Stay", "Food", "Travel", "Shopping", "Activities", "Other"]
    )

split_member_names = st.multiselect(
    "Split Between Members",
    options=list(member_name_to_id.keys()),
    default=list(member_name_to_id.keys())
)

if st.button("💾 Save Expense", type="primary", use_container_width=True):
    if expense_title.strip() == "":
        st.warning("Please enter expense title.")
    elif len(split_member_names) == 0:
        st.warning("Please select at least one member to split the expense.")
    else:
        split_member_ids = [str(member_name_to_id[name]) for name in split_member_names]
        split_between    = ",".join(split_member_ids)

        # → delegate to Budget Agent
        success = add_expense(
            group_id          = selected_group.id,
            paid_by_member_id = member_name_to_id[paid_by_name],
            title             = expense_title.strip(),
            amount            = float(amount),
            category          = category,
            split_between     = split_between,
        )

        if success:
            st.success("Expense added successfully!")
            st.rerun()
        else:
            st.error("Failed to add expense.")

st.divider()

# ---------------------------------------------------
# Show Expenses
# ---------------------------------------------------
st.subheader("📋 All Expenses")

if len(expenses) == 0:
    st.info("No expenses added yet.")
else:
    total_amount = sum(float(exp.amount) for exp in expenses)
    st.metric("Total Group Expense", format_inr(total_amount))

    st.markdown("### Expense List")

    for exp in expenses:
        split_ids   = parse_split_between(exp.split_between)
        split_names = [member_id_to_name.get(mid, "Unknown") for mid in split_ids]

        col1, col2, col3, col4, col5, col6 = st.columns([3, 2, 2, 2, 3, 1])

        with col1: st.write(f"**{exp.title}**")
        with col2: st.write(format_inr(float(exp.amount)))
        with col3: st.write(exp.category)
        with col4: st.write(member_id_to_name.get(exp.paid_by_member_id, "Unknown"))
        with col5: st.write(", ".join(split_names))
        with col6:
            if st.button("🗑️", key=f"delete_exp_{exp.id}"):
                # → delegate to Budget Agent
                deleted = delete_expense(exp.id)
                if deleted:
                    st.success("Expense deleted.")
                    st.rerun()
                else:
                    st.error("Failed to delete expense.")

st.divider()

# ---------------------------------------------------
# Settlement Summary
# ---------------------------------------------------
if len(expenses) > 0:
    st.subheader("🧾 Settlement Summary")

    balances, net_balances = calculate_member_balances(members, expenses)

    col_bal_text, col_bal_chart = st.columns([1, 1])
    with col_bal_text:
        st.markdown("#### Member Balance Status")
        for row in balances:
            with st.container(border=True):
                st.markdown(f"**👤 {row['member_name']}**")
                st.caption(f"Paid: {format_inr(row['paid'])}  |  Owes: {format_inr(row['owes'])}")
                if row["net"] > 0:
                    st.success(f"Should receive **{format_inr(row['net'])}**")
                elif row["net"] < 0:
                    st.error(f"Should pay **{format_inr(abs(row['net']))}**")
                else:
                    st.info("Settled up ⚖️")
    
    with col_bal_chart:
        st.markdown("#### Net Balance Breakdown (INR)")
        chart_data = pd.DataFrame([
            {"Member": row["member_name"], "Net Balance": row["net"]}
            for row in balances
        ])
        st.bar_chart(chart_data, x="Member", y="Net Balance", color="#c2410c")

    st.divider()
    st.subheader("🔁 Pairwise Settlement Plan")

    settlements = calculate_pairwise_settlements(members, net_balances)

    if settlements:
        for s in settlements:
            with st.container(border=True):
                sc1, sc2 = st.columns([1, 10])
                with sc1:
                    st.markdown("💸")
                with sc2:
                    st.markdown(f"**{s['from']}** pays **{s['to']}** -> **{format_inr(s['amount'])}**")
    else:
        st.success("All balances are already settled.")

st.divider()

# ---------------------------------------------------
# Budget Forecast AI — delegates to Budget Agent
# ---------------------------------------------------
st.subheader("🔮 Budget Forecast AI")
st.info(f"Current recorded spend: **{format_inr(current_spend)}**")

forecast_default_destination  = selected_group.selected_destination if selected_group.selected_destination else "Goa"
forecast_default_days         = selected_group.trip_days if selected_group.trip_days else 5
forecast_default_days_left    = max(0, forecast_default_days - 1)

f1, f2, f3 = st.columns(3)
with f1:
    forecast_total_trip_days = st.number_input(
        "Total Trip Days", min_value=1, max_value=30,
        value=forecast_default_days, key="forecast_total_trip_days"
    )
with f2:
    forecast_days_left = st.number_input(
        "Trip Days Left", min_value=0, max_value=30,
        value=forecast_default_days_left, key="forecast_days_left"
    )
with f3:
    forecast_travelers = st.number_input(
        "Number of Travelers", min_value=1, max_value=20,
        value=len(members), key="forecast_travelers"
    )

f4, f5, f6 = st.columns(3)
with f4:
    forecast_destination = st.selectbox(
        "Destination",
        ["Jaipur", "Rishikesh", "Manali", "Shimla", "Goa", "Kerala", "Bangkok", "Dubai"],
        index=available_destinations.index(forecast_default_destination)
        if forecast_default_destination in available_destinations else 0,
        key="forecast_destination"
    )
with f5:
    forecast_accommodation_type = st.selectbox(
        "Accommodation Type", ["budget", "standard", "luxury"], key="forecast_accommodation"
    )
with f6:
    forecast_transport_mode = st.selectbox(
        "Transport Mode", ["bus", "train", "flight"], key="forecast_transport"
    )

f7, f8, f9 = st.columns(3)
with f7:
    forecast_food_level = st.selectbox(
        "Food Level", ["low", "medium", "high"], key="forecast_food"
    )
with f8:
    forecast_activity_level = st.selectbox(
        "Activity Level", ["low", "medium", "high"], key="forecast_activity"
    )
with f9:
    forecast_season = st.selectbox(
        "Season", ["off-season", "normal", "peak"], key="forecast_season"
    )

if st.button("🔮 Predict Final Spend", type="primary", use_container_width=True, key="predict_final_spend_btn"):
    try:
        # → delegate to Budget Agent
        result = run_budget_forecast(
            destination        = forecast_destination,
            total_trip_days    = forecast_total_trip_days,
            days_left          = forecast_days_left,
            travelers          = forecast_travelers,
            accommodation_type = forecast_accommodation_type,
            transport_mode     = forecast_transport_mode,
            food_level         = forecast_food_level,
            activity_level     = forecast_activity_level,
            season             = forecast_season,
            current_spend      = current_spend,
        )
        a, b, c = st.columns(3)
        a.metric("Expected Final Spend",     format_inr(result["predicted_final_spend"]))
        b.metric("Expected Remaining Spend", format_inr(result["remaining_expected_spend"]))
        c.metric("Expected Per Person",      format_inr(result["predicted_per_person"]))
    except Exception as e:
        st.error(f"Prediction error: {e}")

render_persistent_chat(selected_group.id)