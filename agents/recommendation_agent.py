# =============================================================
# Agent 2: Recommendation Agent
# Responsibility: Load group data, run hybrid recommendation
# engine (cosine similarity + fairness score + clustering),
# and return a structured result dict for the UI page to render.
# =============================================================

from database.db import SessionLocal, Group, Member, Preference
from models.recommendation_engine import (
    calculate_group_average_preferences,
    calculate_conflict_scores,
    build_member_profiles,
    recommend_destinations,
    generate_explanation,
    adapt_group_preferences,
)
from models.destination_clustering import (
    train_destination_clusters,
    predict_group_cluster,
    get_destination_cluster_details,
)


# ------------------------------------------------------------------
# DB helpers — used internally by this agent only
# ------------------------------------------------------------------

def get_groups():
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


def save_selected_destination(group_id, destination_name):
    """Persist the group's chosen destination to the database and run adaptation learning."""
    db = SessionLocal()
    try:
        group = db.query(Group).filter(Group.id == group_id).first()
        if group:
            group.selected_destination = destination_name
            db.commit()
            
            # Trigger preference adaptation learning
            success, msg = adapt_group_preferences(group_id, destination_name)
            return True
        return False
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()


# ------------------------------------------------------------------
# Agent runner — called by orchestrator and by page 4 directly
# ------------------------------------------------------------------

def run_recommendation_agent(group_id):
    """
    Run the full destination recommendation pipeline for a group.

    Returns a dict with:
        success         bool
        error           str  (only if success=False)
        group           Group ORM object
        members         list[Member]
        preferences     list[Preference]
        avg_prefs       dict  — 6-dimension group average
        conflict_scores dict  — per-dimension disagreement score
        member_profiles dict  — per-member preference vectors
        ranked_results  list[dict] — scored + ranked destinations
        best_result     dict  — top destination result
        group_cluster   dict  — KMeans cluster for the group
        best_destination_cluster dict — cluster of the best destination
        explanation_markdown str — human-readable explanation
    """
    import json
    group = get_group_by_id(group_id)
    members = get_group_members(group_id)
    preferences = get_group_preferences(group_id)

    if not group:
        return {"success": False, "error": "Group not found."}
    if not members:
        return {"success": False, "error": "No members found in this group."}
    if not preferences:
        return {"success": False, "error": "No preferences found. Please complete Group Preferences first."}

    # Core recommendation logic
    # Load adapted weights if they exist (Adaptive Learning)
    if group.adapted_preferences_json:
        try:
            avg_prefs = json.loads(group.adapted_preferences_json)
        except Exception:
            avg_prefs = calculate_group_average_preferences(preferences)
    else:
        avg_prefs = calculate_group_average_preferences(preferences)
        
    conflict_scores = calculate_conflict_scores(preferences)
    member_profiles = build_member_profiles(members, preferences)
    ranked_results = recommend_destinations(avg_prefs, conflict_scores, member_profiles)

    if not ranked_results:
        return {"success": False, "error": "No destination recommendations could be generated."}

    best_result = ranked_results[0]

    # Clustering — traveler persona + destination cluster alignment
    clustering_model = train_destination_clusters(n_clusters=3)
    group_cluster = predict_group_cluster(avg_prefs, clustering_model)
    best_destination_cluster = get_destination_cluster_details(
        best_result["destination"], clustering_model
    )

    return {
        "success": True,
        "group": group,
        "members": members,
        "preferences": preferences,
        "avg_prefs": avg_prefs,
        "conflict_scores": conflict_scores,
        "member_profiles": member_profiles,
        "ranked_results": ranked_results,
        "best_result": best_result,
        "group_cluster": group_cluster,
        "best_destination_cluster": best_destination_cluster,
        "explanation_markdown": generate_explanation(avg_prefs, conflict_scores, best_result),
    }