# =============================================================
# Agent 3: Budget Planner Agent
# Responsibility: Manage group expenses — add/delete expenses,
# calculate member balances, compute pairwise settlement plan,
# and run ML budget predictions. Returns pure data dicts.
# No Streamlit code — all UI lives in pages/6_Expense_Tracker.py
# =============================================================

from collections import defaultdict

from database.db import SessionLocal, Group, Member, Expense
from ml.predict_expense import predict_trip_expense
from ml.predict_budget_forecast import predict_final_spend


# ------------------------------------------------------------------
# Formatting helper
# ------------------------------------------------------------------

def format_inr(value):
    return f"₹{value:,.2f}"


# ------------------------------------------------------------------
# DB helpers — used internally by this agent
# ------------------------------------------------------------------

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


def get_group_expenses(group_id):
    db = SessionLocal()
    try:
        return db.query(Expense).filter(Expense.group_id == group_id).all()
    finally:
        db.close()


def add_expense(group_id, paid_by_member_id, title, amount, category, split_between):
    """Insert a new expense record. Returns True on success."""
    db = SessionLocal()
    try:
        new_expense = Expense(
            group_id           = group_id,
            paid_by_member_id  = paid_by_member_id,
            title              = title,
            amount             = amount,
            category           = category,
            split_between      = split_between,
        )
        db.add(new_expense)
        db.commit()
        return True
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()


def delete_expense(expense_id):
    """Delete an expense by ID. Returns True on success."""
    db = SessionLocal()
    try:
        expense = db.query(Expense).filter(Expense.id == expense_id).first()
        if expense:
            db.delete(expense)
            db.commit()
            return True
        return False
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()


# ------------------------------------------------------------------
# Financial calculation logic
# ------------------------------------------------------------------

def parse_split_between(split_between):
    """Convert '1,2,3' string to [1, 2, 3] int list."""
    if not split_between:
        return []
    return [int(x.strip()) for x in str(split_between).split(",") if x.strip().isdigit()]


def calculate_member_balances(members, expenses):
    """
    Compute how much each member has paid vs. how much they owe.

    Returns:
        balances     list[dict]  — per-member paid/owes/net rows
        net_balances dict        — {member_id: net_amount}
    """
    paid_map = {member.id: 0.0 for member in members}
    owe_map  = {member.id: 0.0 for member in members}

    for exp in expenses:
        payer_id  = exp.paid_by_member_id
        split_ids = parse_split_between(exp.split_between)

        if payer_id in paid_map:
            paid_map[payer_id] += float(exp.amount)

        if split_ids:
            share = float(exp.amount) / len(split_ids)
            for member_id in split_ids:
                if member_id in owe_map:
                    owe_map[member_id] += share

    balances     = []
    net_balances = {}

    for member in members:
        paid = round(paid_map.get(member.id, 0), 2)
        owes = round(owe_map.get(member.id, 0), 2)
        net  = round(paid - owes, 2)

        balances.append({
            "member_id":   member.id,
            "member_name": member.member_name,
            "paid":        paid,
            "owes":        owes,
            "net":         net,
        })
        net_balances[member.id] = net

    return balances, net_balances


def calculate_pairwise_settlements(members, net_balances):
    """
    Greedy algorithm: produce the minimum set of transfers to
    settle all debts in the group.

    Returns:
        list[dict]  — [{"from": name, "to": name, "amount": float}, ...]
    """
    member_id_to_name = {member.id: member.member_name for member in members}

    creditors = []
    debtors   = []

    for member_id, balance in net_balances.items():
        if balance > 0.01:
            creditors.append([member_id, round(balance, 2)])
        elif balance < -0.01:
            debtors.append([member_id, round(abs(balance), 2)])

    settlements = []
    i, j = 0, 0

    while i < len(debtors) and j < len(creditors):
        debtor_id,   debt_amount   = debtors[i]
        creditor_id, credit_amount = creditors[j]

        settle_amount = round(min(debt_amount, credit_amount), 2)

        if settle_amount > 0:
            settlements.append({
                "from":   member_id_to_name.get(debtor_id,   f"Member {debtor_id}"),
                "to":     member_id_to_name.get(creditor_id, f"Member {creditor_id}"),
                "amount": settle_amount,
            })

        debtors[i][1]   = round(debt_amount   - settle_amount, 2)
        creditors[j][1] = round(credit_amount - settle_amount, 2)

        if debtors[i][1]   <= 0.01: i += 1
        if creditors[j][1] <= 0.01: j += 1

    return settlements


# ------------------------------------------------------------------
# ML prediction wrappers
# ------------------------------------------------------------------

def run_budget_prediction(destination, duration_days, travelers,
                           accommodation_type, transport_mode,
                           food_level, activity_level, season):
    """
    Use the trained scikit-learn model to predict the total trip budget.

    Returns:
        dict with estimated_total_expense and expense_per_person
    """
    return predict_trip_expense(
        destination       = destination,
        duration_days     = duration_days,
        travelers         = travelers,
        accommodation_type= accommodation_type,
        transport_mode    = transport_mode,
        food_level        = food_level,
        activity_level    = activity_level,
        season            = season,
    )


def run_budget_forecast(destination, total_trip_days, days_left,
                         travelers, accommodation_type, transport_mode,
                         food_level, activity_level, season, current_spend):
    """
    Use the trained scikit-learn model to forecast remaining spend mid-trip.

    Returns:
        dict with predicted_final_spend, remaining_expected_spend, predicted_per_person
    """
    return predict_final_spend(
        destination        = destination,
        total_trip_days    = total_trip_days,
        days_left          = days_left,
        travelers          = travelers,
        accommodation_type = accommodation_type,
        transport_mode     = transport_mode,
        food_level         = food_level,
        activity_level     = activity_level,
        season             = season,
        current_spend      = current_spend,
    )


# ------------------------------------------------------------------
# Agent runner — called by orchestrator and by page 6 directly
# ------------------------------------------------------------------

def run_budget_agent(group_id):
    """
    Load all expense data for a group and compute balances + settlements.

    Returns a dict with:
        success      bool
        error        str            (only if success=False)
        group        Group ORM object
        members      list[Member]
        expenses     list[Expense]
        current_spend float
        balances     list[dict]
        net_balances dict
        settlements  list[dict]
        member_name_to_id dict
        member_id_to_name dict
    """
    group    = get_group_by_id(group_id)
    members  = get_group_members(group_id)
    expenses = get_group_expenses(group_id)

    if not group:
        return {"success": False, "error": "Group not found."}
    if not members:
        return {"success": False, "error": "No members found in this group."}

    current_spend = sum(float(exp.amount) for exp in expenses) if expenses else 0.0

    balances, net_balances = calculate_member_balances(members, expenses)
    settlements = calculate_pairwise_settlements(members, net_balances)

    return {
        "success":          True,
        "group":            group,
        "members":          members,
        "expenses":         expenses,
        "current_spend":    current_spend,
        "balances":         balances,
        "net_balances":     net_balances,
        "settlements":      settlements,
        "member_name_to_id": {m.member_name: m.id for m in members},
        "member_id_to_name": {m.id: m.member_name for m in members},
    }