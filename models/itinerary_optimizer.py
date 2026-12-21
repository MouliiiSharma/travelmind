import math
import numpy as np
from sklearn.cluster import KMeans
from data.activities import activities

def haversine_distance(coord1, coord2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    Returns distance in kilometers.
    """
    lat1, lon1 = coord1
    lat2, lon2 = coord2
    
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(math.radians, [lon1, lat1, lon2, lat2])

    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a)) 
    r = 6371 # Radius of earth in kilometers
    return round(c * r, 2)


def get_crowd_factor(activity, slot_name):
    """
    Get the crowd level (1-10) for the given slot.
    Morning: 10 AM (idx 1 in 9am-9pm window)
    Afternoon: 2 PM (idx 5 in 9am-9pm window)
    Evening: 7 PM (idx 10 in 9am-9pm window)
    """
    crowd_profile = activity.get("crowd_by_hour", [5]*12)
    if slot_name == "Morning":
        return crowd_profile[1]
    elif slot_name == "Afternoon":
        return crowd_profile[5]
    else: # Evening
        return crowd_profile[10]


def is_open_at_slot(activity, slot_name):
    """
    Check if the activity is open during the slot time.
    Morning: 9:00 - 13:00 (midpoint 11.0)
    Afternoon: 13:00 - 17:00 (midpoint 15.0)
    Evening: 17:00 - 21:00 (midpoint 19.0)
    """
    open_hr, close_hr = activity.get("opening_hours", (0.0, 24.0))
    slot_midpoints = {
        "Morning": 11.0,
        "Afternoon": 15.0,
        "Evening": 19.0
    }
    midpoint = slot_midpoints[slot_name]
    return open_hr <= midpoint <= close_hr


def optimize_itinerary(destination, days, group_prefs, max_budget=10000.0, blacklist=None, group_id=None):
    """
    Perform constraint-based route and time-slot optimization.
    
    Args:
        destination: str (e.g. "Goa")
        days: int (duration of trip, 1-10)
        group_prefs: dict (preferences, e.g. {"adventure": 8.0, ...})
        max_budget: float (in INR)
        blacklist: list of str (activities to exclude)
        group_id: int (optional, to fetch pinned spots)
        
    Returns:
        dict containing:
            success: bool
            error: str (if failed)
            days: list of dicts (each day containing slots)
            total_distance: float
            total_cost: float
            avg_crowd: float
    """
    if blacklist is None:
        blacklist = []
        
    # Fetch group pinned locations to boost their selection utility
    pinned_spot_names = []
    if group_id:
        from database.db import SessionLocal, GroupPin
        db = SessionLocal()
        try:
            db_pins = db.query(GroupPin).filter(GroupPin.group_id == group_id, GroupPin.item_type == "location").all()
            pinned_spot_names = [p.title.lower() for p in db_pins]
        except Exception:
            pass
        finally:
            db.close()
        
    # 1. Fetch available activities for destination
    dest_activities = activities.get(destination, [])
    if not dest_activities:
        return {"success": False, "error": f"No activities found for destination: {destination}"}
        
    # Filter out blacklisted items
    available = [a for a in dest_activities if a["name"] not in blacklist]
    if not available:
        return {"success": False, "error": "No activities left after filtering blacklisted items."}
        
    # 2. Score activities based on group preferences
    scored_pool = []
    for act in available:
        category = act["category"]
        pref_val = group_prefs.get(category, 5.0) # default to neutral 5.0
        
        # Calculate utility score
        # Highly matching categories get higher score.
        # We also factor in cost dynamically (budget sensitivity)
        budget_sensitivity = group_prefs.get("budget", 5.0)
        cost_penalty = (act["cost"] / 500.0) * (budget_sensitivity / 10.0)
        utility = (pref_val * 10) - cost_penalty
        
        # Boost utility significantly if this spot was pinned by the group
        if act["name"].lower() in pinned_spot_names:
            utility += 500.0
        
        scored_pool.append({
            "activity": act,
            "utility": utility,
            "cost": act["cost"]
        })
        
    # Sort by utility descending
    scored_pool.sort(key=lambda x: x["utility"], reverse=True)
    
    # 3. Select up to 3 * days activities greedy-knapsack style
    # We want to select 3 activities per day.
    target_count = min(days * 3, len(scored_pool))
    
    selected_items = []
    current_cost = 0.0
    
    # First pass: try to fit within budget
    for item in scored_pool:
        if len(selected_items) >= target_count:
            break
        if current_cost + item["cost"] <= max_budget:
            selected_items.append(item)
            current_cost += item["cost"]
            
    # If we couldn't fill target_count because of budget constraints,
    # fill the rest with cheaper items regardless of budget if necessary, or return what we have
    if len(selected_items) < target_count:
        for item in scored_pool:
            if len(selected_items) >= target_count:
                break
            if item not in selected_items:
                selected_items.append(item)
                current_cost += item["cost"]
                
    if not selected_items:
        return {"success": False, "error": "Could not select any activities matching budget limits."}
        
    # 4. Group activities geographically into days using K-Means if days > 1
    coords = np.array([item["activity"]["coords"] for item in selected_items])
    num_days = min(days, len(selected_items))
    
    day_assignments = {}
    if num_days > 1:
        kmeans = KMeans(n_clusters=num_days, random_state=42, n_init=10)
        labels = kmeans.fit_predict(coords)
        for idx, label in enumerate(labels):
            if label not in day_assignments:
                day_assignments[label] = []
            day_assignments[label].append(selected_items[idx])
    else:
        day_assignments[0] = selected_items

    # 5. For each day, sequence the spots to minimize travel distance, avoid crowd, and fit opening hours
    final_days = []
    total_optimized_distance = 0.0
    total_optimized_cost = 0.0
    total_crowd_score = 0.0
    total_slots_count = 0
    
    # We'll map cluster IDs to a sequential day index
    for d_idx, cluster_id in enumerate(sorted(day_assignments.keys()), start=1):
        day_items = day_assignments[cluster_id]
        
        # We need to fill up to 3 slots: Morning, Afternoon, Evening
        slots = ["Morning", "Afternoon", "Evening"]
        
        # If we have less than 3 activities for this day, we pad with None
        while len(day_items) < 3:
            day_items.append(None)
            
        # If we have more than 3, we trim
        day_items = day_items[:3]
        
        # Find the best slot assignment permutation (out of 6 possibilities)
        import itertools
        best_perm = None
        best_penalty = float("inf")
        
        # permutations of [0, 1, 2]
        for p in itertools.permutations(range(3)):
            # p specifies which item index is assigned to Morning, Afternoon, Evening respectively
            current_slots = {
                "Morning": day_items[p[0]],
                "Afternoon": day_items[p[1]],
                "Evening": day_items[p[2]]
            }
            
            penalty = 0.0
            
            # Distance penalty
            coords_seq = []
            for slot in slots:
                item = current_slots[slot]
                if item:
                    coords_seq.append(item["activity"]["coords"])
                    
            dist = 0.0
            for i in range(len(coords_seq) - 1):
                dist += haversine_distance(coords_seq[i], coords_seq[i+1])
            penalty += dist * 3.0 # distance weight
            
            # Opening hours & crowd penalty
            for slot in slots:
                item = current_slots[slot]
                if item:
                    act = item["activity"]
                    # Opening hours check
                    if not is_open_at_slot(act, slot):
                        penalty += 1000.0 # heavy penalty for being closed
                    # Crowd factor check
                    penalty += get_crowd_factor(act, slot)
                    
            if penalty < best_penalty:
                best_penalty = penalty
                best_perm = p
                
        # Apply the best permutation
        optimized_slots = {
            "Morning": day_items[best_perm[0]],
            "Afternoon": day_items[best_perm[1]],
            "Evening": day_items[best_perm[2]]
        }
        
        # Calculate final metrics for this day
        day_cost = 0.0
        day_slots = []
        coords_seq = []
        
        for slot in slots:
            item = optimized_slots[slot]
            if item:
                act = item["activity"]
                day_cost += act["cost"]
                coords_seq.append(act["coords"])
                crowd = get_crowd_factor(act, slot)
                total_crowd_score += crowd
                total_slots_count += 1
                
                day_slots.append({
                    "slot": slot,
                    "name": act["name"],
                    "category": act["category"],
                    "cost": act["cost"],
                    "duration": act["duration"],
                    "coords": act["coords"],
                    "crowd_level": crowd,
                    "description": act["description"],
                    "distance_from_prev": 0.0
                })
            else:
                day_slots.append({
                    "slot": slot,
                    "name": "Relax / Free Time",
                    "category": "budget",
                    "cost": 0.0,
                    "duration": 2.0,
                    "coords": None,
                    "crowd_level": 1,
                    "description": "Spend some leisure time exploring nearby local spots or relaxing at the hotel.",
                    "distance_from_prev": 0.0
                })
                
        # Compute sequential distances
        day_dist = 0.0
        prev_coords = None
        for s in day_slots:
            if s["coords"]:
                if prev_coords:
                    d = haversine_distance(prev_coords, s["coords"])
                    s["distance_from_prev"] = d
                    day_dist += d
                prev_coords = s["coords"]
                
        total_optimized_distance += day_dist
        total_optimized_cost += day_cost
        
        final_days.append({
            "day": d_idx,
            "slots": day_slots,
            "day_distance": round(day_dist, 2),
            "day_cost": round(day_cost, 2)
        })
        
    avg_crowd = round(total_crowd_score / max(1, total_slots_count), 1)
    
    return {
        "success": True,
        "days": final_days,
        "total_distance": round(total_optimized_distance, 2),
        "total_cost": round(total_optimized_cost, 2),
        "avg_crowd": avg_crowd
    }
