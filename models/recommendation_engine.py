from collections import defaultdict
from math import sqrt

from data.destinations import destinations


CATEGORIES = ["adventure", "food", "history", "nightlife", "nature", "budget"]

# Members rate each category 1-5 in the UI, while destination profiles are
# defined on a 1-10 scale. All member-derived values are converted to the
# 1-10 scale here so that every comparison happens on the same scale.
MEMBER_SCALE_FACTOR = 2


def calculate_group_average_preferences(preferences):
    if not preferences:
        return {}

    totals = defaultdict(float)
    count = len(preferences)

    for pref in preferences:
        for category in CATEGORIES:
            totals[category] += getattr(pref, category) * MEMBER_SCALE_FACTOR

    return {k: round(v / count, 1) for k, v in totals.items()}


def calculate_conflict_scores(preferences):
    if not preferences:
        return {}

    conflict_scores = {}

    for category in CATEGORIES:
        values = [getattr(pref, category) * MEMBER_SCALE_FACTOR for pref in preferences]
        conflict_scores[category] = max(values) - min(values)

    return conflict_scores


def build_member_profiles(members, preferences):
    member_profiles = {}

    for member in members:
        pref = next((p for p in preferences if p.member_id == member.id), None)
        if pref:
            member_profiles[member.member_name] = {
                category: getattr(pref, category) * MEMBER_SCALE_FACTOR
                for category in CATEGORIES
            }

    return member_profiles


def profile_to_vector(profile_dict):
    return [profile_dict[category] for category in CATEGORIES]


def cosine_similarity_score(vector_a, vector_b):
    dot_product = sum(a * b for a, b in zip(vector_a, vector_b))
    magnitude_a = sqrt(sum(a * a for a in vector_a))
    magnitude_b = sqrt(sum(b * b for b in vector_b))

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    similarity = dot_product / (magnitude_a * magnitude_b)
    return round(similarity, 4)


def calculate_fairness_score(avg_prefs, conflict_scores, member_profiles, destination_profile):
    average_match_score = 0
    fairness_penalty = 0

    for category in CATEGORIES:
        average_match_score += 10 - abs(avg_prefs[category] - destination_profile[category])

        worst_individual_gap = 0
        for member_name, profile in member_profiles.items():
            gap = abs(profile[category] - destination_profile[category])
            worst_individual_gap = max(worst_individual_gap, gap)

        fairness_penalty += worst_individual_gap * (conflict_scores[category] / 10)

    fairness_score = average_match_score - fairness_penalty
    return round(fairness_score, 2)


def normalize_fairness_score(fairness_score, min_score=-40, max_score=60):
    normalized = ((fairness_score - min_score) / (max_score - min_score)) * 100
    normalized = max(0, min(100, normalized))
    return round(normalized, 2)


def recommend_destinations(avg_prefs, conflict_scores, member_profiles):
    group_vector = profile_to_vector(avg_prefs)
    scored_destinations = []

    for destination_name, profile in destinations.items():
        destination_vector = profile_to_vector(profile)

        fairness_score = calculate_fairness_score(
            avg_prefs,
            conflict_scores,
            member_profiles,
            profile
        )

        fairness_score_normalized = normalize_fairness_score(fairness_score)

        cosine_score = cosine_similarity_score(group_vector, destination_vector)
        cosine_percent = round(cosine_score * 100, 2)

        hybrid_score = round(
            (0.6 * fairness_score_normalized) + (0.4 * cosine_percent),
            2
        )

        scored_destinations.append({
            "destination": destination_name,
            "fairness_score": fairness_score,
            "fairness_score_normalized": fairness_score_normalized,
            "cosine_similarity": cosine_score,
            "cosine_percent": cosine_percent,
            "hybrid_score": hybrid_score,
            "profile": profile
        })

    scored_destinations.sort(key=lambda x: x["hybrid_score"], reverse=True)
    return scored_destinations


def generate_explanation(avg_prefs, conflict_scores, best_result):
    strongest_interest = max(avg_prefs, key=avg_prefs.get)
    biggest_conflict = max(conflict_scores, key=conflict_scores.get)

    explanation = f"""
### Why this destination was recommended

**Recommended destination:** {best_result['destination']}  
**Hybrid score:** {best_result['hybrid_score']}  
**Fairness score:** {best_result['fairness_score']}  
**Cosine similarity:** {best_result['cosine_percent']}%

#### Group insight
- The group’s strongest shared interest is **{strongest_interest}**.
- The biggest conflict inside the group is in **{biggest_conflict}** preferences.
- This recommendation balances group fairness and profile similarity.

#### Decision logic
This destination was selected using a hybrid recommendation engine:
- **Fairness score** checks how well the destination fits the full group while avoiding bad mismatch for conflicting members.
- **Cosine similarity** checks how close the overall group preference vector is to the destination vector.
- **Hybrid score** combines both signals for the final ranking.
"""
    return explanation


def adapt_group_preferences(group_id, selected_destination_name):
    """
    Reinforcement learning style update. Adjusts group average preferences
    slightly towards the selected destination's profile when saved.
    """
    import json
    from database.db import SessionLocal, Group
    from data.destinations import destinations

    db = SessionLocal()
    try:
        group = db.query(Group).filter(Group.id == group_id).first()
        if not group:
            return False, "Group not found."
            
        dest_profile = destinations.get(selected_destination_name)
        if not dest_profile:
            return False, f"Destination profile for {selected_destination_name} not found."
            
        # Calculate base average preferences
        from models.recommendation_engine import calculate_group_average_preferences
        base_prefs = calculate_group_average_preferences(group.preferences)
        
        # If group has adapted preferences, start from there, otherwise base_prefs
        if group.adapted_preferences_json:
            try:
                current_prefs = json.loads(group.adapted_preferences_json)
            except Exception:
                current_prefs = base_prefs
        else:
            current_prefs = base_prefs
            
        if not current_prefs:
            return False, "No group preferences found to adapt."
            
        # Adaptation formula: P_new = P_old + alpha * (D_selected - P_old)
        alpha = 0.15
        adapted = {}
        changes = []
        
        for cat in ["adventure", "food", "history", "nightlife", "nature", "budget"]:
            old_val = float(current_prefs.get(cat, 5.0))
            dest_val = float(dest_profile.get(cat, 5.0))
            diff = dest_val - old_val
            new_val = round(old_val + alpha * diff, 2)
            adapted[cat] = new_val
            
            if abs(new_val - old_val) >= 0.05:
                direction = "increased" if diff > 0 else "decreased"
                changes.append(f"{cat} {direction} ({old_val:.1f} -> {new_val:.1f})")
                
        # Save to database
        group.adapted_preferences_json = json.dumps(adapted)
        if changes:
            feedback_msg = f"Adaptive Learning: adjusted preferences toward {selected_destination_name}: " + ", ".join(changes)
        else:
            feedback_msg = f"Preferences already aligned with {selected_destination_name}."
        group.learning_feedback = feedback_msg
        
        db.commit()
        return True, feedback_msg
    except Exception as e:
        db.rollback()
        return False, f"Adaptation failed: {e}"
    finally:
        db.close()