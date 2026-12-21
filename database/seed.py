"""Demo data so a fresh deployment (empty database) is never blank."""
from database.db import SessionLocal, Group, Member, Preference, Expense, GroupPin

DEMO_GROUP = "Goa Squad (demo)"

# 1-5 ratings: adventure, food, history, nightlife, nature, budget
_MEMBERS = {
    "Aarav": (4, 5, 2, 5, 3, 3),
    "Diya": (3, 5, 4, 3, 4, 4),
    "Kabir": (5, 4, 2, 5, 3, 2),
    "Meera": (2, 5, 5, 2, 4, 5),
}


def seed_demo_data_if_empty():
    db = SessionLocal()
    try:
        if db.query(Group).count() > 0:
            return False

        group = Group(group_name=DEMO_GROUP)
        db.add(group)
        db.flush()

        members = {}
        for name, scores in _MEMBERS.items():
            m = Member(member_name=name, group_id=group.id)
            db.add(m)
            db.flush()
            members[name] = m
            a, f, h, n, na, b = scores
            db.add(Preference(group_id=group.id, member_id=m.id, adventure=a, food=f,
                              history=h, nightlife=n, nature=na, budget=b))

        everyone = ",".join(str(m.id) for m in members.values())
        for payer, title, amount, category, split in [
            ("Aarav", "Train tickets", 6400.0, "Transport", everyone),
            ("Diya", "Beach resort (2 nights)", 14000.0, "Stay", everyone),
            ("Kabir", "Water sports", 3200.0, "Activities", f"{members['Aarav'].id},{members['Kabir'].id},{members['Meera'].id}"),
            ("Meera", "Seafood dinner", 4100.0, "Food", everyone),
        ]:
            db.add(Expense(group_id=group.id, paid_by_member_id=members[payer].id,
                           title=title, amount=amount, category=category, split_between=split))

        db.add(GroupPin(group_id=group.id, member_name="Aarav", title="Baga Beach Water Sports",
                        item_type="location", content="Must do on day 1!", coords="15.5522,73.7516"))
        db.commit()
        return True
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()
