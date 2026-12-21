import joblib
import pandas as pd
from pathlib import Path

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

DATA_PATH = "ml/artifacts/trip_progress_expense_data.csv"
MODEL_PATH = "ml/artifacts/budget_forecast_model.pkl"

df = pd.read_csv(DATA_PATH)

X = df[
    [
        "destination",
        "total_trip_days",
        "days_left",
        "travelers",
        "accommodation_type",
        "transport_mode",
        "food_level",
        "activity_level",
        "season",
        "current_spend"
    ]
]

y = df["final_total_expense"]

categorical_cols = [
    "destination",
    "accommodation_type",
    "transport_mode",
    "food_level",
    "activity_level",
    "season"
]

numeric_cols = [
    "total_trip_days",
    "days_left",
    "travelers",
    "current_spend"
]

preprocessor = ColumnTransformer(
    transformers=[
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_cols),
        ("num", "passthrough", numeric_cols)
    ]
)

model = RandomForestRegressor(
    n_estimators=200,
    random_state=42,
    max_depth=12
)

pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        ("model", model)
    ]
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

pipeline.fit(X_train, y_train)

preds = pipeline.predict(X_test)

mae = mean_absolute_error(y_test, preds)
r2 = r2_score(y_test, preds)

Path("ml/artifacts").mkdir(parents=True, exist_ok=True)
joblib.dump(pipeline, MODEL_PATH)

print(f"Model saved to {MODEL_PATH}")
print(f"MAE: {mae:.2f}")
print(f"R2 Score: {r2:.4f}")