import os
import random
import pandas as pd

DESTINATIONS = [
    "Jaipur", "Rishikesh", "Manali", "Shimla",
    "Goa", "Kerala", "Bangkok", "Dubai"
]

ACCOMMODATION_TYPES = ["Budget", "Standard", "Luxury"]
TRANSPORT_MODES = ["Bus", "Train", "Car", "Flight"]
FOOD_LEVELS = ["Low", "Medium", "High"]
ACTIVITY_LEVELS = ["Low", "Medium", "High"]
SEASONS = ["Off-season", "Normal", "Peak"]

DESTINATION_MULTIPLIERS = {
    "Jaipur": 0.85,
    "Rishikesh": 0.90,
    "Manali": 1.00,
    "Shimla": 1.00,
    "Goa": 1.10,
    "Kerala": 1.15,
    "Bangkok": 1.35,
    "Dubai": 1.80
}

TRANSPORT_COSTS = {
    "Bus": 1200,
    "Train": 2500,
    "Car": 3500,
    "Flight": 8000
}

ACCOMMODATION_COSTS = {
    "Budget": 1000,
    "Standard": 2500,
    "Luxury": 5000
}

FOOD_COSTS = {
    "Low": 500,
    "Medium": 1000,
    "High": 1800
}

ACTIVITY_COSTS = {
    "Low": 400,
    "Medium": 1000,
    "High": 2200
}

SEASON_MULTIPLIERS = {
    "Off-season": 0.90,
    "Normal": 1.00,
    "Peak": 1.25
}

OUTPUT_DIR = "ml/artifacts"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "travel_expense_data.csv")


def generate_trip_row():
    destination = random.choice(DESTINATIONS)
    duration_days = random.randint(2, 10)
    travelers = random.randint(1, 8)
    accommodation_type = random.choice(ACCOMMODATION_TYPES)
    transport_mode = random.choice(TRANSPORT_MODES)
    food_level = random.choice(FOOD_LEVELS)
    activity_level = random.choice(ACTIVITY_LEVELS)
    season = random.choice(SEASONS)

    destination_multiplier = DESTINATION_MULTIPLIERS[destination]
    transport_cost = TRANSPORT_COSTS[transport_mode]
    accommodation_cost = ACCOMMODATION_COSTS[accommodation_type]
    food_cost = FOOD_COSTS[food_level]
    activity_cost = ACTIVITY_COSTS[activity_level]
    season_multiplier = SEASON_MULTIPLIERS[season]

    transport_total = transport_cost * travelers
    stay_total = accommodation_cost * duration_days * travelers * destination_multiplier
    food_total = food_cost * duration_days * travelers
    activity_total = activity_cost * duration_days * travelers

    subtotal = transport_total + stay_total + food_total + activity_total
    season_adjusted_total = subtotal * season_multiplier

    noise_factor = random.uniform(0.90, 1.10)
    total_expense = round(season_adjusted_total * noise_factor, 2)

    return {
        "destination": destination,
        "duration_days": duration_days,
        "travelers": travelers,
        "accommodation_type": accommodation_type,
        "transport_mode": transport_mode,
        "food_level": food_level,
        "activity_level": activity_level,
        "season": season,
        "total_expense": total_expense
    }


def generate_dataset(num_rows=1000):
    rows = []
    for _ in range(num_rows):
        rows.append(generate_trip_row())
    return pd.DataFrame(rows)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df = generate_dataset(1000)
    df.to_csv(OUTPUT_FILE, index=False)

    print(f"Dataset created successfully: {OUTPUT_FILE}")
    print(f"Total rows: {len(df)}")
    print(df.head())


if __name__ == "__main__":
    main()