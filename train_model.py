import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import GroupShuffleSplit
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report

# 1. Load dataset
df = pd.read_csv("data/assistments.csv", encoding="latin1")

# 2. Clean column names
df.columns = df.columns.str.strip().str.lower()

# 3. Select required columns
required = [
    "order_id",
    "user_id",
    "correct",
    "skill_id",
    "ms_first_response"
]

for col in required:
    if col not in df.columns:
        raise ValueError(f"Missing column: {col}")

# 4. Convert numeric columns
for col in ["correct", "ms_first_response", "order_id"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["user_id", "correct", "skill_id"])
df = df[df["correct"].isin([0, 1])].copy()

# Convert response time from milliseconds to seconds
df["response_time"] = df["ms_first_response"] / 1000

# Remove invalid response times
df.loc[
    (df["response_time"] <= 0) |
    (df["response_time"] > 600),
    "response_time"
] = np.nan

# 5. Sort student interactions
df = df.sort_values("order_id").reset_index(drop=True)

# 6. Create historical performance features
group = df.groupby(
    ["user_id", "skill_id"],
    sort=False
)

df["previous_attempts"] = group.cumcount()

df["previous_correct"] = group["correct"].transform(
    lambda x: x.shift().fillna(0).cumsum()
)

df["previous_accuracy"] = (
    df["previous_correct"] /
    df["previous_attempts"].replace(0, np.nan)
)

df["previous_accuracy"] = df["previous_accuracy"].fillna(0)

df["previous_avg_time"] = group["response_time"].transform(
    lambda x: x.shift().expanding().mean()
)

df["previous_avg_time"] = df["previous_avg_time"].fillna(0)

df["previous_mistakes"] = (
    df["previous_attempts"] - df["previous_correct"]
)

# 7. Prepare features and target
features = [
    "skill_id",
    "previous_attempts",
    "previous_accuracy",
    "previous_avg_time",
    "previous_mistakes"
]

X = df[features].copy()
y = df["correct"].astype(int)
groups = df["user_id"]

# Exclude first attempt because no history exists
valid = df["previous_attempts"] > 0

X = X.loc[valid]
y = y.loc[valid]
groups = groups.loc[valid]

# 8. Split by student
splitter = GroupShuffleSplit(
    n_splits=1,
    test_size=0.2,
    random_state=42
)

train_idx, test_idx = next(
    splitter.split(X, y, groups)
)

X_train = X.iloc[train_idx]
X_test = X.iloc[test_idx]

y_train = y.iloc[train_idx]
y_test = y.iloc[test_idx]

# 9. Encode skill ID
preprocessor = ColumnTransformer([
    (
        "skill_encoder",
        OneHotEncoder(handle_unknown="ignore"),
        ["skill_id"]
    )
], remainder="passthrough")

# 10. Random Forest
rf = RandomForestClassifier(
    n_estimators=150,
    max_depth=12,
    min_samples_split=5,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)

model = Pipeline([
    ("preprocessor", preprocessor),
    ("random_forest", rf)
])

# 11. Train
print("Training Random Forest model...")

model.fit(X_train, y_train)

# 12. Evaluate
predictions = model.predict(X_test)

print("\nAccuracy:",
      round(accuracy_score(y_test, predictions) * 100, 2), "%")

print("\nClassification Report:")
print(classification_report(y_test, predictions))

# 13. Save
joblib.dump(model, "random_forest_model.pkl")

print("\nModel saved successfully!")