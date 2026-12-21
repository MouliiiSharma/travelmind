# =============================================================
# Agent 4: Itinerary Planner Agent
# Responsibility: Generate and save a day-wise trip itinerary
# using Gemini + RAG + Route Optimization Heuristics.
# Returns pure data dicts.
# No Streamlit code — all UI lives in pages/5_Trip_Planner.py
# =============================================================

import json
from database.db import SessionLocal, Group, Member, Preference
from data.destinations import destinations
from models.recommendation_engine import calculate_group_average_preferences
from models.itinerary_optimizer import optimize_itinerary
from rag.rag_utils import retrieve_context
from utils.genai_helper import generate_with_fallback


# ------------------------------------------------------------------
# DB helpers — used internally by this agent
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


def save_trip_plan(group_id, destination_name, days, itinerary_text):
    """Persist the generated itinerary and trip meta to the group record."""
    db = SessionLocal()
    try:
        group = db.query(Group).filter(Group.id == group_id).first()
        if not group:
            return False
        group.selected_destination = destination_name
        group.trip_days            = days
        group.saved_itinerary      = itinerary_text
        db.commit()
        return True
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()


# ------------------------------------------------------------------
# Core LLM generation logic
# ------------------------------------------------------------------

def generate_llm_itinerary(destination_name, days, member_names, avg_prefs,
                            destination_profile, rag_context_text, optimized_route_text):
    """
    Build a Gemini prompt with RAG context and optimized route, and generate a formatted itinerary.
    Returns the itinerary as a markdown string.
    """
    prompt = f"""
You are an expert AI travel planner for Indian group trips.

We have mathematically optimized the route, budget, and scheduling for this trip.
You MUST format, explain, and expand on this optimized plan. Do not change the sequence of activities or remove any scheduled spots.

GROUP MEMBERS:
{", ".join(member_names)}

GROUP AVERAGE PREFERENCES (scale 1-10):
- Adventure:         {avg_prefs.get('adventure', 0)}
- Food:              {avg_prefs.get('food', 0)}
- History:           {avg_prefs.get('history', 0)}
- Nightlife:         {avg_prefs.get('nightlife', 0)}
- Nature:            {avg_prefs.get('nature', 0)}
- Budget sensitivity:{avg_prefs.get('budget', 0)}

OPTIMIZED DAILY ROUTE:
{optimized_route_text}

RETRIEVED TRAVEL KNOWLEDGE:
{rag_context_text}

INSTRUCTIONS:
- Generate a beautifully detailed day-wise itinerary matching the optimized daily route EXACTLY.
- For each day, show the slots: Morning, Afternoon, and Evening. Explain what the group will see and do there.
- Suggest local food specialties and recommended nearby dining spots for lunch/dinner (in line with the coordinates and style).
- Keep activities balanced according to the optimized slots.
- Do not modify the spots, times, or costs in the optimized daily route.
- Add a short section called "Travel Tips" containing local transit advice.
- Add a short section called "Why this itinerary fits the group" explaining how it matches their budget limit and average preferences.
- Format the output clearly in markdown.
"""
    fallback_text = "Could not generate itinerary right now. Please try again in a few seconds."
    response_text, used_model = generate_with_fallback(prompt=prompt, fallback_text=fallback_text)
    return response_text


# ------------------------------------------------------------------
# Agent runner — called by orchestrator and by page 5 directly
# ------------------------------------------------------------------

def run_itinerary_agent(group_id, destination_name, days, max_budget=10000.0, blacklist=None):
    """
    Run the full itinerary generation pipeline for a group.

    Args:
        group_id:         int
        destination_name: str  — must be a key in data/destinations.py
        days:             int  — number of trip days
        max_budget:       float — maximum total budget in INR
        blacklist:        list of str — activities to skip

    Returns a dict with:
        success           bool
        error             str   (only if success=False)
        group             Group ORM object
        members           list[Member]
        avg_prefs         dict
        destination_profile dict
        rag_result        dict  — raw RAG retrieval result
        itinerary_text    str   — generated markdown itinerary
        optimized_data    dict  — raw optimization results (days, slots, distance, cost)
        model_used        str   — which Gemini model generated it
    """
    group       = get_group_by_id(group_id)
    members     = get_group_members(group_id)
    preferences = get_group_preferences(group_id)

    if not group:
        return {"success": False, "error": "Group not found."}
    if not members:
        return {"success": False, "error": "No members found in this group."}

    destination_profile = destinations.get(destination_name, {})
    member_names = [m.member_name for m in members]
    
    # Load adapted preferences if they exist (Adaptive Learning)
    if group.adapted_preferences_json:
        try:
            avg_prefs = json.loads(group.adapted_preferences_json)
        except Exception:
            avg_prefs = calculate_group_average_preferences(preferences) if preferences else {}
    else:
        avg_prefs = calculate_group_average_preferences(preferences) if preferences else {}

    # Run route optimizer
    opt_res = optimize_itinerary(destination_name, days, avg_prefs, max_budget=max_budget, blacklist=blacklist, group_id=group_id)
    if not opt_res["success"]:
        return {"success": False, "error": f"Optimization failed: {opt_res['error']}"}

    # Format optimized route for LLM
    optimized_route_text = ""
    for d in opt_res["days"]:
        optimized_route_text += f"Day {d['day']}:\n"
        for s in d["slots"]:
            optimized_route_text += f"  - {s['slot']}: {s['name']} (Category: {s['category']}, Cost: INR {s['cost']}, Est. Crowd Level: {s['crowd_level']}/10, Distance from previous: {s['distance_from_prev']} km)\n"

    # RAG retrieval
    rag_query   = f"{destination_name} {days} day itinerary food places activities travel tips"
    rag_result  = retrieve_context(rag_query, top_k=5)

    # LLM generation
    itinerary_text = generate_llm_itinerary(
        destination_name    = destination_name,
        days                = days,
        member_names        = member_names,
        avg_prefs           = avg_prefs,
        destination_profile = destination_profile,
        rag_context_text    = rag_result["context_text"],
        optimized_route_text= optimized_route_text
    )

    return {
        "success":            True,
        "group":              group,
        "members":            members,
        "avg_prefs":          avg_prefs,
        "destination_profile": destination_profile,
        "rag_result":         rag_result,
        "itinerary_text":     itinerary_text,
        "optimized_data":     opt_res,
        "model_used":         "gemini-2.5-flash",
    }
