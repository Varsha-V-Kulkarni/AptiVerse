from ml.predict import predict_student_performance


def get_adaptive_recommendation(
    skill_id,
    previous_attempts,
    previous_accuracy,
    previous_avg_time,
    previous_mistakes
):

    # Get prediction from Random Forest
    result = predict_student_performance(
        skill_id=skill_id,
        previous_attempts=previous_attempts,
        previous_accuracy=previous_accuracy,
        previous_avg_time=previous_avg_time,
        previous_mistakes=previous_mistakes
    )

    probability = result["correct_probability"]

    # Adaptive decision logic
    if probability < 45:
        difficulty = "Easy"
        action = "Revise the concept"
        message = "You need more practice. Let's strengthen your basics."

    elif probability < 75:
        difficulty = "Medium"
        action = "Continue practicing"
        message = "You're improving. Keep practicing!"

    else:
        difficulty = "Hard"
        action = "Attempt a challenge"
        message = "Great performance! Try a harder question."

    return {
        "prediction": result["predicted_result"],
        "correct_probability": probability,
        "recommended_difficulty": difficulty,
        "recommended_action": action,
        "message": message
    }


# Test the adaptive engine
if __name__ == "__main__":

    recommendation = get_adaptive_recommendation(
        skill_id=5948,
        previous_attempts=10,
        previous_accuracy=0.40,
        previous_avg_time=35,
        previous_mistakes=6
    )

    print("\nAPTIVERSE ADAPTIVE ENGINE")
    print("-----------------------------")

    for key, value in recommendation.items():
        print(f"{key}: {value}")