# =============================================================
# Orchestrator — TravelMind Multi-Agent Pipeline
# Responsibility: Coordinate all 5 agents in sequence and return
# a unified result dict. This is the central coordination layer.
#
# Pipeline:
#   User Request
#       ↓
#   Preference Agent   — load + summarise member preferences
#       ↓
#   Recommendation Agent — rank destinations via hybrid AI engine
#       ↓
#   Conflict Agent     — AI-driven conflict & compromise analysis
#       ↓
#   Budget Agent       — load expenses, compute balances & settlements
#       ↓
#   Itinerary Agent    — RAG + Gemini day-wise itinerary generation
#       ↓
#   Final Response (returned to UI / dashboard page)
# =============================================================

from agents.preference_agent    import get_group_preference_summary
from agents.recommendation_agent import run_recommendation_agent
from agents.conflict_agent       import generate_conflict_analysis
from agents.budget_agent         import run_budget_agent
from agents.itinerary_agent      import run_itinerary_agent


def run_full_pipeline(group_id, generate_itinerary=False,
                       destination_name=None, trip_days=None):
    """
    Run the complete TravelMind multi-agent pipeline for a group.

    Args:
        group_id:           int   — target group
        generate_itinerary: bool  — set True to also call the Itinerary Agent
        destination_name:   str   — required if generate_itinerary=True
        trip_days:          int   — required if generate_itinerary=True

    Returns a dict with:
        success             bool
        error               str    (only on failure)
        group_id            int
        preference_summary  dict   — Agent 1 output
        recommendation      dict   — Agent 2 output (includes ranked destinations)
        conflict_analysis   dict   — Agent 5 output
        budget              dict   — Agent 3 output (balances + settlements)
        itinerary           dict   — Agent 4 output (None if not requested)
        agent_trace         list   — which agents ran and whether they succeeded
    """
    agent_trace = []

    # ------------------------------------------------------------------
    # Agent 1 — Preference Analyzer
    # ------------------------------------------------------------------
    preference_summary = get_group_preference_summary(group_id)
    agent_trace.append({
        "agent":   "PreferenceAgent",
        "status":  "ok",
        "members": preference_summary["members_count"],
        "prefs":   preference_summary["preferences_count"],
    })

    # ------------------------------------------------------------------
    # Agent 2 — Destination Recommender
    # ------------------------------------------------------------------
    recommendation = run_recommendation_agent(group_id)
    agent_trace.append({
        "agent":   "RecommendationAgent",
        "status":  "ok" if recommendation["success"] else "failed",
        "error":   recommendation.get("error"),
    })

    if not recommendation["success"]:
        return {
            "success":          False,
            "error":            recommendation["error"],
            "group_id":         group_id,
            "preference_summary": preference_summary,
            "recommendation":   recommendation,
            "conflict_analysis": None,
            "budget":           None,
            "itinerary":        None,
            "agent_trace":      agent_trace,
        }

    # ------------------------------------------------------------------
    # Agent 5 — Conflict Resolver
    # ------------------------------------------------------------------
    conflict_analysis = generate_conflict_analysis(
        members         = recommendation["members"],
        preferences     = recommendation["preferences"],
        avg_prefs       = recommendation["avg_prefs"],
        conflict_scores = recommendation["conflict_scores"],
        ranked_results  = recommendation["ranked_results"],
    )
    agent_trace.append({
        "agent":  "ConflictAgent",
        "status": "ok",
        "model":  conflict_analysis["model_used"],
    })

    # ------------------------------------------------------------------
    # Agent 3 — Budget Planner
    # ------------------------------------------------------------------
    budget = run_budget_agent(group_id)
    agent_trace.append({
        "agent":   "BudgetAgent",
        "status":  "ok" if budget["success"] else "failed",
        "error":   budget.get("error"),
        "total":   budget.get("current_spend", 0),
    })

    # ------------------------------------------------------------------
    # Agent 4 — Itinerary Planner (optional — only if requested)
    # ------------------------------------------------------------------
    itinerary = None
    if generate_itinerary and destination_name and trip_days:
        itinerary = run_itinerary_agent(group_id, destination_name, trip_days)
        agent_trace.append({
            "agent":  "ItineraryAgent",
            "status": "ok" if itinerary["success"] else "failed",
            "error":  itinerary.get("error"),
        })
    else:
        agent_trace.append({
            "agent":  "ItineraryAgent",
            "status": "skipped",
        })

    return {
        "success":            True,
        "group_id":           group_id,
        "preference_summary": preference_summary,
        "recommendation":     recommendation,
        "conflict_analysis":  conflict_analysis,
        "budget":             budget,
        "itinerary":          itinerary,
        "agent_trace":        agent_trace,
    }