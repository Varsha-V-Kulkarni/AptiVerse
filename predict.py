import joblib
import numpy as np
from pathlib import Path

MODEL_PATH = Path(__file__).parent / "random_forest_model.pkl"

# Load the trained pipeline
model = joblib.load(MODEL_PATH)

# Extract the already-trained components
preprocessor = model.named_steps["preprocessor"]
encoder = preprocessor.named_transformers_["skill_encoder"]
rf = model.named_steps["random_forest"]

print("Random Forest model loaded successfully!")


def predict_student_performance(
    skill_id,
    previous_attempts,
    previous_accuracy,
    previous_avg_time,
    previous_mistakes
):
    # Encode skill_id using the original trained encoder
    encoded_skill = encoder.transform([[skill_id]])

    if hasattr(encoded_skill, "toarray"):
        encoded_skill = encoded_skill.toarray()

    # Prepare the remaining four features
    other_features = np.array([[
        previous_attempts,
        previous_accuracy,
        previous_avg_time,
        previous_mistakes
    ]], dtype=float)

    # Combine features in the same order used during training
    student_data = np.concatenate(
        [encoded_skill, other_features],
        axis=1
    )

    # Make prediction using the trained Random Forest
    probabilities = rf.predict_proba(student_data)[0]

    correct_index = list(rf.classes_).index(1)
    correct_probability = probabilities[correct_index]

    prediction = rf.predict(student_data)[0]

    return {
        "predicted_result": "Correct" if prediction == 1 else "Incorrect",
        "correct_probability": round(correct_probability * 100, 2)
    }


if __name__ == "__main__":

    result = predict_student_performance(
        skill_id=5948,
        previous_attempts=10,
        previous_accuracy=0.40,
        previous_avg_time=35,
        previous_mistakes=6
    )

    print("\nStudent Prediction")
    print("----------------------")
    print("Predicted result:", result["predicted_result"])
    print(
        "Probability of correct answer:",
        result["correct_probability"],
        "%"
    )