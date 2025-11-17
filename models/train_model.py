# ================================================================
# FINAL TRAINING SCRIPT FOR CARBON FOOTPRINT PREDICTION MODEL
# ================================================================

import pandas as pd
import numpy as np
import os, joblib, json

from sklearn.model_selection import train_test_split, RandomizedSearchCV
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# --------------------------------------------------------------
# LOAD DATA
# --------------------------------------------------------------
df = pd.read_csv(r"C:\Users\rohan\OneDrive\Document\carbon_footprint_estimator\data\cleaned_carbon.csv")
df.columns = df.columns.str.strip()

print("Dataset loaded with shape:", df.shape)
print("Columns:", list(df.columns))

# --------------------------------------------------------------
# HELPER: convert list-like columns → Python lists
# --------------------------------------------------------------
def parse_list_like(s):
    if pd.isna(s):
        return []
    txt = str(s).replace("[", "").replace("]", "").replace("'", "")
    return [t.strip().lower() for t in txt.split(",") if t.strip()]

# --------------------------------------------------------------
# PROCESS LIST-LIKE FIELDS
# --------------------------------------------------------------
if "Cooking_With" in df.columns:
    df["Cooking_List"] = df["Cooking_With"].apply(parse_list_like)
    df["cooking_count"] = df["Cooking_List"].apply(len)

if "Recycling" in df.columns:
    df["Recycling_List"] = df["Recycling"].apply(parse_list_like)
    df["recycle_count"] = df["Recycling_List"].apply(len)

# --------------------------------------------------------------
# ORDINAL FIELDS (Clean + Convert)
# --------------------------------------------------------------
shower_map = {
    "less frequently": 1, "daily": 2,
    "more frequently": 3, "twice a day": 4,
    "rarely": 0
}
if "How Often Shower" in df.columns:
    df["How Often Shower"] = (
        df["How Often Shower"].astype(str).str.lower().map(shower_map).fillna(2)
    )

air_map = {"never":0, "rarely":1, "sometimes":2, "frequently":3}
if "Frequency of Traveling by Air" in df.columns:
    df["Frequency of Traveling by Air"] = (
        df["Frequency of Traveling by Air"].astype(str).str.lower().map(air_map).fillna(0)
    )

size_map = {"small":1, "medium":2, "large":3}
if "Waste Bag Size" in df.columns:
    df["Waste Bag Size"] = (
        df["Waste Bag Size"].astype(str).str.lower().map(size_map).fillna(2)
    )

eff_map = {"yes":2, "sometimes":1, "no":0}
if "Energy efficiency" in df.columns:
    df["Energy efficiency"] = (
        df["Energy efficiency"].astype(str).str.lower().map(eff_map).fillna(1)
    )

# --------------------------------------------------------------
# NUMERIC CLEANING
# --------------------------------------------------------------
numeric_columns = [
    "Vehicle Monthly Distance Km",
    "Monthly Grocery Bill",
    "Waste Bag Weekly Count",
    "Electricity Bill Monthly",
    "LPG Used Monthly",
    "How Long TV PC Daily Hour",
    "How Long Internet Daily Hour",
    "How Many New Clothes Monthly",
    "Air Conditioner Usage Daily Hour",
    "Heater Usage Daily Hour"
]

for col in numeric_columns:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

# --------------------------------------------------------------
# TARGET COLUMN
# --------------------------------------------------------------
target = "CarbonEmission"
if target not in df.columns:
    raise ValueError("❌ ERROR: Target column CarbonEmission not found.")

# --------------------------------------------------------------
# FEATURES USED FOR TRAINING
# --------------------------------------------------------------
features = [
    "Body Type", "Sex", "Diet", "How Often Shower",
    "Heating Energy Source", "Transport", "Vehicle Type",
    "Social Activity",

    "Electricity Bill Monthly", "Monthly Grocery Bill",
    "LPG Used Monthly", "Vehicle Monthly Distance Km",

    "Waste Bag Size", "Waste Bag Weekly Count",

    "How Long TV PC Daily Hour", "How Long Internet Daily Hour",
    "How Many New Clothes Monthly",

    "Air Conditioner Usage Daily Hour",
    "Heater Usage Daily Hour",

    "Frequency of Traveling by Air",
    "Energy efficiency",

    "cooking_count", "recycle_count"
]

# Keep only existing columns
features = [f for f in features if f in df.columns]

print("Using these features:", features)

X = df[features]
y = df[target]

# --------------------------------------------------------------
# DETECT NUMERIC & CATEGORICAL
# --------------------------------------------------------------
numeric_features = [col for col in features if X[col].dtype in [np.int64, np.float64]]
categorical_features = [col for col in features if col not in numeric_features]

print("Numeric:", numeric_features)
print("Categorical:", categorical_features)

# --------------------------------------------------------------
# COLUMN TRANSFORMER
# --------------------------------------------------------------
numeric_transformer = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler())
])

categorical_transformer = OneHotEncoder(handle_unknown="ignore", sparse_output=False)

preprocessor = ColumnTransformer([
    ("num", numeric_transformer, numeric_features),
    ("cat", categorical_transformer, categorical_features)
])

# --------------------------------------------------------------
# MODEL PIPELINE
# --------------------------------------------------------------
pipeline = Pipeline([
    ("pre", preprocessor),
    ("model", RandomForestRegressor(random_state=42, n_jobs=-1))
])

# --------------------------------------------------------------
# TRAIN/TEST SPLIT
# --------------------------------------------------------------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# --------------------------------------------------------------
# HYPERPARAMETER SEARCH
# --------------------------------------------------------------
param_grid = {
    "model__n_estimators": [100, 150, 200],
    "model__max_depth": [None, 10, 20, 30]
}

search = RandomizedSearchCV(
    pipeline,
    param_grid,
    n_iter=5,
    scoring="neg_mean_absolute_error",
    cv=3,
    random_state=42,
    n_jobs=-1
)

print("\nTraining model... please wait...\n")
search.fit(X_train, y_train)

best_model = search.best_estimator_

# --------------------------------------------------------------
# METRICS
# --------------------------------------------------------------
y_pred = best_model.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)
rmse = (mean_squared_error(y_test, y_pred))**0.5
r2 = r2_score(y_test, y_pred)

print("\n=== MODEL PERFORMANCE ===")
print("MAE :", mae)
print("RMSE:", rmse)
print("R² :", r2)

# --------------------------------------------------------------
# SAVE MODEL
# --------------------------------------------------------------
os.makedirs("models", exist_ok=True)
joblib.dump(best_model, "models/carbon_model.pkl")

print("\nModel saved to models/carbon_model.pkl")

# Save metrics
with open("models/metrics.json", "w") as f:
    json.dump({"mae": mae, "rmse": rmse, "r2": r2}, f)

# Save sample predictions
sample = X_test.copy()
sample["actual"] = y_test
sample["predicted"] = y_pred
sample.to_csv("models/test_predictions_sample.csv", index=False)

print("\nSample predictions saved to models/test_predictions_sample.csv")
print("\nTraining completed successfully!")
