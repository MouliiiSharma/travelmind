# =============================================================
# Agent 5: Conflict Resolver Agent
# Responsibility: Analyse inter-member preference conflicts
# using Gemini and return a human-friendly analysis dict.
# No Streamlit code — returns pure data.
# =============================================================

import json
from utils.genai_helper import generate_with_fallback


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def get_top_conflict_dimensions(conflict_scores, top_n=3):
    """Return the top-N most conflicted preference dimensions."""
    sorted_items = sorted(conflict_scores.items(), key=lambda x: x[1], reverse=True)
    return sorted_items[:top_n]


def build_member_preference_summary(members, preferences):
    """Build a serialisable list of per-member preference dicts."""
    pref_map = {p.member_id: p for p in preferences}
    summary = []

    for member in members:
        pref = pref_map.get(member.id)
        if pref:
            summary.append({
                "member_name": member.member_name,
                "adventure":   pref.adventure,
                "food":        pref.food,
                "history":     pref.history,
                "nightlife":   pref.nightlife,
                "nature":      pref.nature,
                "budget":      pref.budget,
            })

    return summary


# ------------------------------------------------------------------
# Agent runner
# ------------------------------------------------------------------

def generate_conflict_analysis(members, preferences, avg_prefs, conflict_scores, ranked_results):
    """
    Use Gemini to produce a human-friendly conflict analysis for the group.

    Returns a dict with:
        analysis_text  str  — markdown-formatted AI response
        model_used     str  — which Gemini model was used
        top_conflicts  list — [(dimension, score), ...] top 3 conflicts
    """
    member_summary  = build_member_preference_summary(members, preferences)
    top_conflicts   = get_top_conflict_dimensions(conflict_scores, top_n=3)
    top_destinations = [r["destination"] for r in ranked_results[:3]]

    prompt = f"""
You are an explainable AI travel analyst.

Your job is to explain group travel preference conflicts in very simple, human-friendly language.

You are given:
1. Group average preferences
2. Conflict scores by category
3. Individual member preferences
4. Top recommended destinations

Write a short analysis with exactly these sections:

1. Group Alignment
2. Main Conflicts
3. Best Compromise Travel Style
4. Why the Recommendation Makes Sense

Keep it practical and easy to understand.
Do not use technical jargon.
Do not mention cosine similarity or algorithm internals.
Make it feel like a travel assistant explaining group dynamics.

Group average preferences:
{json.dumps(avg_prefs, indent=2)}

Conflict scores:
{json.dumps(conflict_scores, indent=2)}

Member preferences:
{json.dumps(member_summary, indent=2)}

Top recommended destinations:
{json.dumps(top_destinations, indent=2)}
"""

    top_conflict_names = ", ".join([name for name, score in top_conflicts])

    fallback_text = (
        "### Group Alignment\n"
        "The group shares some common travel interests, but not everyone wants the same trip style.\n\n"
        "### Main Conflicts\n"
        f"The strongest disagreement areas are: {top_conflict_names}.\n\n"
        "### Best Compromise Travel Style\n"
        "A balanced trip with moderate adventure, flexible comfort, and mixed activity options "
        "is likely to satisfy most members.\n\n"
        "### Why the Recommendation Makes Sense\n"
        "The top destinations balance multiple group interests instead of strongly favouring "
        "only one travel style."
    )

    analysis_text, model_used = generate_with_fallback(prompt, fallback_text)

    return {
        "analysis_text": analysis_text,
        "model_used":    model_used,
        "top_conflicts": top_conflicts,
    }