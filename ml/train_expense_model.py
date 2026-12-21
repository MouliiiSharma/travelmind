import os
import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

DATA_FILE = "ml/artifacts/travel_expense_data.csv"
MODEL_DIR = "ml/artifacts"
MODEL_FILE = os.path.join(MODEL_DIR, "expense_model.pkl")

TARGET_COLUMN = "total_expense"

CATEGORICAL_COLUMNS = [
    "destination",
    "accommodation_type",
    "transport_mode",
    "food_level",
    "activity_level",
    "season"
]

NUMERICAL_COLUMNS = [
    "duration_days",
    "travelers"
]


def load_dataset():
    df = pd.read_csv(DATA_FILE)
    return df


def build_pipeline():
    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_COLUMNS),
            ("num", "passthrough", NUMERICAL_COLUMNS)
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

    return pipeline


def train_model():
    df = load_dataset()

    X = df[CATEGORICAL_COLUMNS + NUMERICAL_COLUMNS]
    y = df[TARGET_COLUMN]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    pipeline = build_pipeline()
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)

    mae = mean_absolute_error(y_test, y_pred)
    rmse = mean_squared_error(y_test, y_pred) ** 0.5
    r2 = r2_score(y_test, y_pred)

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(pipeline, MODEL_FILE)

    print("Model trained successfully.")
    print(f"Model saved to: {MODEL_FILE}")
    print(f"MAE: {mae:.2f}")
    print(f"RMSE: {rmse:.2f}")
    print(f"R2 Score: {r2:.4f}")


if __name__ == "__main__":
    train_model()