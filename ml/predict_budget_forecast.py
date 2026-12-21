import joblib
import pandas as pd

MODEL_PATH = "ml/artifacts/budget_forecast_model.pkl"


def predict_final_spend(
    destination,
    total_trip_days,
    days_left,
    travelers,
    accommodation_type,
    transport_mode,
    food_level,
    activity_level,
    season,
    current_spend
):
    model = joblib.load(MODEL_PATH)

    input_df = pd.DataFrame([{
        "destination": destination,
        "total_trip_days": total_trip_days,
        "days_left": days_left,
        "travelers": travelers,
        "accommodation_type": accommodation_type,
        "transport_mode": transport_mode,
        "food_level": food_level,
        "activity_level": activity_level,
        "season": season,
        "current_spend": current_spend
    }])

    predicted_final = float(model.predict(input_df)[0])
    predicted_final = round(predicted_final, 2)

    remaining_expected = round(max(0, predicted_final - current_spend), 2)
    per_person_final = round(predicted_final / max(1, travelers), 2)

    return {
        "predicted_final_spend": predicted_final,
        "remaining_expected_spend": remaining_expected,
        "predicted_per_person": per_person_final
    }