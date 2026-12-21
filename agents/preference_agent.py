import json
from database.db import SessionLocal, Group, Member, Preference
from utils.genai_helper import generate_with_fallback

PREFERENCE_KEYS = ["adventure", "food", "history", "nightlife", "nature", "budget"]


def clean_preference_scores(data):
    cleaned = {}
    for key in PREFERENCE_KEYS:
        value = data.get(key, 3)
        try:
            value = int(round(float(value)))
        except Exception:
            value = 3
        value = max(1, min(5, value))
        cleaned[key] = value
    return cleaned


def extract_preferences_from_text(user_text):
    prompt = f"""
You are a travel preference extraction system.

Convert the user's natural language travel preference into a valid JSON object
with exactly these keys:
adventure, food, history, nightlife, nature, budget

Rules:
- Return scores only from 1 to 5.
- Higher score means stronger preference for that category.
- budget = higher score means stronger preference for budget-friendly affordable travel.
- If something is not clearly mentioned, keep it moderate.
- Return ONLY pure JSON.
- Do not add markdown.
- Do not add explanation.

Example output:
{{
  "adventure": 4,
  "food": 3,
  "history": 2,
  "nightlife": 1,
  "nature": 5,
  "budget": 4
}}

User text:
{user_text}
"""
    fallback_json = json.dumps({
        "adventure": 3,
        "food": 3,
        "history": 3,
        "nightlife": 3,
        "nature": 3,
        "budget": 3
    })

    response_text, model_used = generate_with_fallback(prompt, fallback_json)
    raw_text = response_text.strip()

    if raw_text.startswith("```"):
        raw_text = raw_text.replace("```json", "").replace("```", "").strip()

    parsed = json.loads(raw_text)
    parsed = clean_preference_scores(parsed)
    return parsed, model_used


def get_all_groups():
    db = SessionLocal()
    try:
        return db.query(Group).all()
    finally:
        db.close()


def get_group_members(group_id):
    db = SessionLocal()
    try:
        return db.query(Member).filter(Member.group_id == group_id).all()
    finally:
        db.close()


def get_member_preference(group_id, member_id):
    db = SessionLocal()
    try:
        return (
            db.query(Preference)
            .filter(Preference.group_id == group_id, Preference.member_id == member_id)
            .first()
        )
    finally:
        db.close()


def get_group_preferences(group_id):
    db = SessionLocal()
    try:
        return db.query(Preference).filter(Preference.group_id == group_id).all()
    finally:
        db.close()


def save_or_update_preference(group_id, member_id, adventure, food, history, nightlife, nature, budget):
    db = SessionLocal()
    try:
        pref = (
            db.query(Preference)
            .filter(Preference.group_id == group_id, Preference.member_id == member_id)
            .first()
        )

        if pref:
            pref.adventure = adventure
            pref.food = food
            pref.history = history
            pref.nightlife = nightlife
            pref.nature = nature
            pref.budget = budget
        else:
            pref = Preference(
                group_id=group_id,
                member_id=member_id,
                adventure=adventure,
                food=food,
                history=history,
                nightlife=nightlife,
                nature=nature,
                budget=budget
            )
            db.add(pref)

        db.commit()
        return True
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()


def get_group_preference_summary(group_id):
    members = get_group_members(group_id)
    preferences = get_group_preferences(group_id)

    preference_map = {p.member_id: p for p in preferences}
    summary = []

    for member in members:
        pref = preference_map.get(member.id)
        summary.append({
            "member_id": member.id,
            "member_name": member.member_name,
            "has_preferences": pref is not None,
            "preferences": {
                "adventure": pref.adventure if pref else None,
                "food": pref.food if pref else None,
                "history": pref.history if pref else None,
                "nightlife": pref.nightlife if pref else None,
                "nature": pref.nature if pref else None,
                "budget": pref.budget if pref else None,
            } if pref else None
        })

    return {
        "group_id": group_id,
        "members_count": len(members),
        "preferences_count": len(preferences),
        "members": summary
    }