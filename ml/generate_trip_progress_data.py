import random
import pandas as pd
from pathlib import Path

DESTINATIONS = {
    "Jaipur": 0.85,
    "Rishikesh": 0.90,
    "Manali": 1.00,
    "Shimla": 1.00,
    "Goa": 1.10,
    "Kerala": 1.15,
    "Bangkok": 1.35,
    "Dubai": 1.80
}

ACCOMMODATION_COST = {
    "budget": 1200,
    "standard": 2500,
    "luxury": 5000
}

TRANSPORT_COST = {
    "bus": 800,
    "train": 1500,
    "flight": 6000
}

FOOD_COST = {
    "low": 500,
    "medium": 1000,
    "high": 1800
}

ACTIVITY_COST = {
    "low": 600,
    "medium": 1400,
    "high": 2800
}

SEASON_MULTIPLIER = {
    "off-season": 0.90,
    "normal": 1.00,
    "peak": 1.25
}


def generate_one_row():
    destination = random.choice(list(DESTINATIONS.keys()))
    destination_multiplier = DESTINATIONS[destination]

    total_trip_days = random.randint(3, 10)
    days_completed = random.randint(1, total_trip_days)
    days_left = total_trip_days - days_completed
    travelers = random.randint(2, 8)

    accommodation_type = random.choice(list(ACCOMMODATION_COST.keys()))
    transport_mode = random.choice(list(TRANSPORT_COST.keys()))
    food_level = random.choice(list(FOOD_COST.keys()))
    activity_level = random.choice(list(ACTIVITY_COST.keys()))
    season = random.choice(list(SEASON_MULTIPLIER.keys()))

    transport_total = TRANSPORT_COST[transport_mode] * travelers
    stay_total = ACCOMMODATION_COST[accommodation_type] * total_trip_days * max(1, travelers // 2)
    food_total = FOOD_COST[food_level] * total_trip_days * travelers
    activity_total = ACTIVITY_COST[activity_level] * total_trip_days * travelers

    total_expense = (transport_total + stay_total + food_total + activity_total)
    total_expense = total_expense * destination_multiplier * SEASON_MULTIPLIER[season]

    noise = random.uniform(0.92, 1.08)
    total_expense *= noise
    total_expense = round(total_expense, 2)

    progress_ratio = days_completed / total_trip_days
    current_spend_ratio = random.uniform(max(0.20, progress_ratio - 0.15), min(0.95, progress_ratio + 0.15))
    current_spend = round(total_expense * current_spend_ratio, 2)

    return {
        "destination": destination,
        "total_trip_days": total_trip_days,
        "days_left": days_left,
        "travelers": travelers,
        "accommodation_type": accommodation_type,
        "transport_mode": transport_mode,
        "food_level": food_level,
        "activity_level": activity_level,
        "season": season,
        "current_spend": current_spend,
        "final_total_expense": total_expense
    }


def generate_dataset(n_rows=2000):
    rows = [generate_one_row() for _ in range(n_rows)]
    return pd.DataFrame(rows)


if __name__ == "__main__":
    output_dir = Path("ml/artifacts")
    output_dir.mkdir(parents=True, exist_ok=True)

    df = generate_dataset(2000)
    output_path = output_dir / "trip_progress_expense_data.csv"
    df.to_csv(output_path, index=False)

    print(f"Saved dataset to {output_path}")
    print(df.head())