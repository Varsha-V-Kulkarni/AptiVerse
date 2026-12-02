from database.database import (
    login_student,
    get_student_attempts
)

from question_bank.question_engine import (
    get_question,
    record_attempt,
    get_student_performance
)

from ml.adaptive_engine import get_adaptive_recommendation

from database.gamification import (
    award_xp,
    get_gamification_profile,
    unlock_achievement,
    get_achievements,
    get_leaderboard
)

from dashboard import display_student_dashboard
from ai_tutor import ask_ai_tutor

from datetime import datetime


def display_difficulty_progress(
    difficulty,
    easy_correct_streak,
    medium_correct_streak,
    consecutive_wrong
):
    """Display the student's current difficulty progression."""

    def make_bar(current, target):
        filled = min(current, target)
        empty = target - filled
        return "[" + "#" * filled + "-" * empty + "]"

    print("\n========== YOUR DIFFICULTY PROGRESS ==========")

    if difficulty == "Easy":
        print("Easy level:", make_bar(easy_correct_streak, 5))
        print(f"Correct answers in a row: {easy_correct_streak}/5")
        print(f"{5 - easy_correct_streak} more consecutive correct answer(s) to unlock Medium.")

    elif difficulty == "Medium":
        print("Medium level:", make_bar(medium_correct_streak, 7))
        print(f"Correct answers in a row: {medium_correct_streak}/7")
        print(f"{7 - medium_correct_streak} more consecutive correct answer(s) to unlock Hard.")
        print(f"Consecutive incorrect answers: {consecutive_wrong}/2")
        print("Two incorrect answers in a row will move you back to Easy.")

    elif difficulty == "Hard":
        print("Current level: HARD")
        print(f"Consecutive incorrect answers: {consecutive_wrong}/2")
        print("Two incorrect answers in a row will move you back to Medium.")
        print("Answer correctly to reset your incorrect-answer streak.")

    print("==============================================")


def display_leaderboard():

    leaderboard = get_leaderboard()

    print("\n==============================================")
    print("             APTIVERSE LEADERBOARD")
    print("==============================================")

    if not leaderboard:
        print("No students registered yet.")
        return

    print(
        f"{'Rank':<8}"
        f"{'Username':<18}"
        f"{'XP':<10}"
        f"{'Level':<10}"
        f"{'Best Streak':<12}"
    )

    print("-" * 58)

    for student in leaderboard:
        print(
            f"{student['rank']:<8}"
            f"{student['username']:<18}"
            f"{student['xp']:<10}"
            f"{student['level']:<10}"
            f"{student['best_streak']:<12}"
        )

    print("==============================================")


def start_adaptive_quiz():

    print("\n========== APTIVERSE ==========")
    print("Student Login")
    print("==============================")

    username = input("Username: ")
    password = input("Password: ")

    success, result = login_student(username, password)

    if not success:
        print("Login failed:", result)
        return

    user_id = result

    print("\nWelcome to AptiVerse!")
    print("Student ID:", user_id)

    view_dashboard = input(
        "\nWould you like to view your dashboard? (y/n): "
    )

    if view_dashboard.lower() == "y":
        display_student_dashboard(user_id, username)

    view_board = input(
        "\nWould you like to view the leaderboard? (y/n): "
    )

    if view_board.lower() == "y":
        display_leaderboard()

    # Display existing gamification profile
    profile = get_gamification_profile(user_id)

    print("\n========== YOUR GAMIFICATION PROFILE ==========")
    print("Total XP:", profile["xp"])
    print("Level:", profile["level"])
    print("Current Streak:", profile["current_streak"])
    print("Best Streak:", profile["best_streak"])

    topic = input(
        "\nChoose topic (Probability, Percentages, "
        "Time and Work, Logical Reasoning, "
        "Verbal Ability, Data Interpretation): "
    )

    # ==========================================
    # STREAK-BASED DIFFICULTY SYSTEM
    # ==========================================

    difficulty = "Easy"

    easy_correct_streak = 0
    medium_correct_streak = 0
    consecutive_wrong = 0

    # Maintain separate question history for each level
    attempted_ids_by_difficulty = {
        "Easy": [],
        "Medium": [],
        "Hard": []
    }

    print("\n========== DIFFICULTY PROGRESSION ==========")
    print("Easy: 5 consecutive correct answers -> Medium")
    print("Medium: 7 consecutive correct answers -> Hard")
    print("Medium: 2 consecutive incorrect answers -> Easy")
    print("Hard: 2 consecutive incorrect answers -> Medium")

    while True:

        print("\n======================================")
        print("CURRENT DIFFICULTY:", difficulty)
        print("======================================")

        # Display live difficulty progress
        display_difficulty_progress(
            difficulty,
            easy_correct_streak,
            medium_correct_streak,
            consecutive_wrong
        )

        question = get_question(
            topic,
            difficulty,
            attempted_ids_by_difficulty[difficulty]
        )

        # If all questions at this level have been attempted,
        # restart that level's question pool.
        if question is None:

            print(
                "\nYou have attempted all available "
                "questions at this level."
            )
            print("Restarting this level's question pool.")

            attempted_ids_by_difficulty[difficulty] = []

            question = get_question(
                topic,
                difficulty,
                attempted_ids_by_difficulty[difficulty]
            )

        if question is None:
            print(
                "\nNo questions are available for this topic "
                "at the current difficulty."
            )
            break

        attempted_ids_by_difficulty[difficulty].append(
            question["id"]
        )

        # Remember the difficulty of the current question
        question_level = difficulty

        print("\nQUESTION:")
        print(question["question"])

        for i, option in enumerate(question["options"], 1):
            print(f"{i}. {option}")

        start = datetime.now()

        choice = input("\nEnter option number (or q to quit): ")

        if choice.lower() == "q":
            break

        try:
            selected = int(choice)

            if not 1 <= selected <= len(question["options"]):
                print("Invalid option.")
                continue

        except ValueError:
            print("Enter a valid option number.")
            continue

        elapsed = (datetime.now() - start).total_seconds()

        answer = question["options"][selected - 1]

        # ==========================================
        # SAVE ANSWER TO DATABASE
        # ==========================================

        correct = record_attempt(
            user_id,
            question,
            answer,
            elapsed
        )

        print("\nCorrect!" if correct else "\nIncorrect!")
        print("Explanation:", question["explanation"])

        # ==========================================
        # APTIVERSE AI TUTOR
        # ==========================================

        while True:

            print("\n========== APTIVERSE AI TUTOR ==========")
            print("Would you like help understanding this question?")
            print("1. Explain Simply")
            print("2. Give Me a Hint")
            print("3. Explain Correct Answer")
            print("4. Show Another Method")
            print("5. Generate Similar Question")
            print("6. Continue to Next Question")

            tutor_choice = input(
                "\nChoose an option (1-6): "
            ).strip()

            if tutor_choice == "6":
                break

            if tutor_choice not in ["1", "2", "3", "4", "5"]:
                print("Invalid choice. Please try again.")
                continue

            print("\nAI Tutor is thinking...\n")

            # Do not provide the answer for hint requests
            if tutor_choice == "2":
                tutor_answer = None
                tutor_explanation = None
            else:
                tutor_answer = question["answer"]
                tutor_explanation = question["explanation"]

            tutor_response = ask_ai_tutor(
                tutor_choice,
                question["question"],
                question["options"],
                tutor_answer,
                tutor_explanation
            )

            print("\n========== AI TUTOR RESPONSE ==========")
            print(tutor_response)
            print("=======================================")

        # ==========================================
        # STREAK-BASED DIFFICULTY PROGRESSION
        # ==========================================

        if question_level == "Easy":

            if correct:
                easy_correct_streak += 1
            else:
                easy_correct_streak = 0

            print(
                "\nEasy correct streak:",
                easy_correct_streak,
                "/ 5"
            )

            if easy_correct_streak >= 5:

                difficulty = "Medium"

                medium_correct_streak = 0
                consecutive_wrong = 0

                print("\nCONGRATULATIONS!")
                print("You unlocked MEDIUM level!")
                print("You answered 5 Easy questions correctly in a row.")

        elif question_level == "Medium":

            if correct:
                medium_correct_streak += 1
                consecutive_wrong = 0
            else:
                medium_correct_streak = 0
                consecutive_wrong += 1

            print(
                "\nMedium correct streak:",
                medium_correct_streak,
                "/ 7"
            )

            print(
                "Consecutive incorrect answers:",
                consecutive_wrong,
                "/ 2"
            )

            if consecutive_wrong >= 2:

                difficulty = "Easy"

                easy_correct_streak = 0
                medium_correct_streak = 0
                consecutive_wrong = 0

                print("\nKEEP PRACTICING!")
                print("Moving back to EASY level.")
                print("You answered 2 Medium questions incorrectly in a row.")

            elif medium_correct_streak >= 7:

                difficulty = "Hard"

                consecutive_wrong = 0

                print("\nAMAZING PERFORMANCE!")
                print("You unlocked HARD level!")
                print("You answered 7 Medium questions correctly in a row.")

        elif question_level == "Hard":

            if correct:
                consecutive_wrong = 0
            else:
                consecutive_wrong += 1

            print(
                "\nConsecutive incorrect answers:",
                consecutive_wrong,
                "/ 2"
            )

            if consecutive_wrong >= 2:

                difficulty = "Medium"

                medium_correct_streak = 0
                consecutive_wrong = 0

                print("\nDON'T GIVE UP!")
                print("Moving back to MEDIUM level.")
                print("You answered 2 Hard questions incorrectly in a row.")

        print("\nNext question difficulty:", difficulty)

        # Display updated progress after answering
        display_difficulty_progress(
            difficulty,
            easy_correct_streak,
            medium_correct_streak,
            consecutive_wrong
        )

        # ==========================================
        # GAMIFICATION: XP, LEVELS AND STREAKS
        # ==========================================

        game_result = award_xp(user_id, correct)

        print("\n========== GAMIFICATION ==========")
        print("XP Earned:", f"+{game_result['xp_earned']}")
        print("Total XP:", game_result["total_xp"])
        print("Level:", game_result["level"])
        print("Current Streak:", game_result["current_streak"])
        print("Best Streak:", game_result["best_streak"])

        # Achievement: First Steps
        if game_result["total_xp"] >= 10:
            if unlock_achievement(user_id, "First Steps"):
                print("\n🏆 ACHIEVEMENT UNLOCKED: First Steps!")

        # Achievement: Consistency
        if game_result["best_streak"] >= 5:
            if unlock_achievement(user_id, "Consistency"):
                print("\n🏆 ACHIEVEMENT UNLOCKED: Consistency!")

        # Achievement: XP Collector
        if game_result["total_xp"] >= 100:
            if unlock_achievement(user_id, "XP Collector"):
                print("\n🏆 ACHIEVEMENT UNLOCKED: XP Collector!")

        print("\nYOUR ACHIEVEMENTS:")
        print(get_achievements(user_id))

        # ==========================================
        # PERFORMANCE TRACKING
        # ==========================================

        performance = get_student_performance(
            user_id,
            topic
        )

        print("\nYOUR PERFORMANCE")
        print(performance)

        # Get this student's topic-specific database history
        all_attempts = get_student_attempts(user_id)

        attempts = [
            a for a in all_attempts
            if a["topic"].lower() == topic.lower()
        ]

        total = len(attempts)

        correct_count = sum(
            a["correct"] for a in attempts
        )

        mistakes = total - correct_count

        accuracy = performance["accuracy"] / 100
        avg_time = performance["average_time"]

        # ==========================================
        # AI-BASED ADAPTIVE RECOMMENDATION
        # ==========================================

        # Placeholder mapping for ASSISTments-trained model.
        # This is not a validated AptiVerse skill mapping.
        skill_id = 5948

        recommendation = get_adaptive_recommendation(
            skill_id=skill_id,
            previous_attempts=total,
            previous_accuracy=accuracy,
            previous_avg_time=avg_time,
            previous_mistakes=mistakes
        )

        print("\nAPTIVERSE AI PERFORMANCE PREDICTION")
        print("-----------------------------------")
        print("Predicted result:", recommendation["prediction"])

        print(
            "Correct probability:",
            recommendation["correct_probability"],
            "%"
        )

        print(
            "ML suggested difficulty (informational only):",
            recommendation["recommended_difficulty"]
        )

        print(
            "Recommended action:",
            recommendation["recommended_action"]
        )

        print(
            "Actual next question difficulty:",
            difficulty
        )

    # ==========================================
    # FINAL STUDENT SUMMARY
    # ==========================================

    print("\n========== QUIZ SUMMARY ==========")

    final_profile = get_gamification_profile(user_id)

    print("Total XP:", final_profile["xp"])
    print("Level:", final_profile["level"])
    print("Best Streak:", final_profile["best_streak"])

    print("\nAchievements:")
    achievements = get_achievements(user_id)

    if achievements:
        for achievement in achievements:
            print("-", achievement)
    else:
        print("No achievements unlocked yet.")

    print("\nQuiz completed!")
    print("Thank you for using AptiVerse.")


if __name__ == "__main__":
    start_adaptive_quiz()