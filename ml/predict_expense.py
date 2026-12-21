import joblib
import pandas as pd

MODEL_FILE = "ml/artifacts/expense_model.pkl"


def load_model():
    model = joblib.load(MODEL_FILE)
    return model


def predict_trip_expense(
    destination,
    duration_days,
    travelers,
    accommodation_type,
    transport_mode,
    food_level,
    activity_level,
    season
):
    model = load_model()

    input_data = pd.DataFrame([{
        "destination": destination,
        "duration_days": duration_days,
        "travelers": travelers,
        "accommodation_type": accommodation_type,
        "transport_mode": transport_mode,
        "food_level": food_level,
        "activity_level": activity_level,
        "season": season
    }])

    predicted_total = model.predict(input_data)[0]
    predicted_total = round(float(predicted_total), 2)

    if travelers > 0:
        expense_per_person = round(predicted_total / travelers, 2)
    else:
        expense_per_person = 0.0

    return {
        "estimated_total_expense": predicted_total,
        "expense_per_person": expense_per_person
    }