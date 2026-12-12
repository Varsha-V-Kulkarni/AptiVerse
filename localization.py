"""Small, local interface catalog for AptiVerse's supported display languages.

Question content can opt into the same format by storing ``question_<code>``,
``options_<code>``, ``answer_<code>`` and ``explanation_<code>`` in the bank.
English remains the source of truth for scoring and saved attempts.
"""

import copy
import streamlit as _streamlit


LANGUAGES = {
    "English": "en",
    "ಕನ್ನಡ": "kn",
    "हिन्दी": "hi",
}

# Keep this catalog local so changing the app language never depends on a
# translation API or network availability.
CATALOG = {
    "kn": {
        "Dashboard": "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", "AptiVerse Arena": "ಆಪ್ಟಿವರ್ಸ್ ಅರೆನಾ",
        "Adaptive Quiz": "ಅನುಗುಣ ಹೊಂದಾಣಿಕೆಯ ರಸಪ್ರಶ್ನೆ", "Placement Test": "ಉದ್ಯೋಗ ಪರೀಕ್ಷೆ",
        "AI Tutor": "AI ಶಿಕ್ಷಕ", "Leaderboard": "ಮುಂಚೂಣಿ ಪಟ್ಟಿ", "My Profile": "ನನ್ನ ಪ್ರೊಫೈಲ್",
        "YOUR SPACE": "ನಿಮ್ಮ ವಿಭಾಗ", "Language": "ಭಾಷೆ", "English": "ಇಂಗ್ಲಿಷ್",
        "ಕನ್ನಡ": "ಕನ್ನಡ", "हिन्दी": "ಹಿಂದಿ", "Kannada": "ಕನ್ನಡ", "Hindi": "ಹಿಂದಿ", "Tamil": "ತಮಿಳು", "Sign out": "ಸೈನ್ ಔಟ್",
        "Welcome to AptiVerse": "ಆಪ್ಟಿವರ್ಸ್‌ಗೆ ಸ್ವಾಗತ", "Sign in to continue your learning journey.": "ನಿಮ್ಮ ಕಲಿಕೆಯ ಪ್ರಯಾಣವನ್ನು ಮುಂದುವರಿಸಲು ಸೈನ್ ಇನ್ ಮಾಡಿ.",
        "Welcome back": "ಮತ್ತೆ ಸ್ವಾಗತ",
        "Login": "ಲಾಗಿನ್", "Create Account": "ಖಾತೆ ರಚಿಸಿ", "Welcome Back!": "ಮತ್ತೆ ಸ್ವಾಗತ!",
        "Username": "ಬಳಕೆದಾರ ಹೆಸರು", "Password": "ಪಾಸ್‌ವರ್ಡ್", "Please enter both username and password.": "ಬಳಕೆದಾರ ಹೆಸರು ಮತ್ತು ಪಾಸ್‌ವರ್ಡ್ ಎರಡನ್ನೂ ನಮೂದಿಸಿ.",
        "Login successful!": "ಲಾಗಿನ್ ಯಶಸ್ವಿಯಾಗಿದೆ!", "Create Your AptiVerse Account": "ನಿಮ್ಮ ಆಪ್ಟಿವರ್ಸ್ ಖಾತೆ ರಚಿಸಿ",
        "Choose Username": "ಬಳಕೆದಾರ ಹೆಸರನ್ನು ಆಯ್ಕೆಮಾಡಿ", "Create Password": "ಪಾಸ್‌ವರ್ಡ್ ರಚಿಸಿ",
        "Confirm Password": "ಪಾಸ್‌ವರ್ಡ್ ದೃಢೀಕರಿಸಿ", "Please fill in all fields.": "ಎಲ್ಲಾ ವಿವರಗಳನ್ನು ಭರ್ತಿ ಮಾಡಿ.",
        "Passwords do not match.": "ಪಾಸ್‌ವರ್ಡ್‌ಗಳು ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ.", "Placement Test Result": "ಉದ್ಯೋಗ ಪರೀಕ್ಷೆಯ ಫಲಿತಾಂಶ",
        "Start Test": "ಪರೀಕ್ಷೆ ಪ್ರಾರಂಭಿಸಿ", "Submit Test": "ಪರೀಕ್ಷೆ ಸಲ್ಲಿಸಿ", "Questions": "ಪ್ರಶ್ನೆಗಳು",
        "Question": "ಪ್ರಶ್ನೆ", "QUESTION": "ಪ್ರಶ್ನೆ",
        "Correct": "ಸರಿಯಾಗಿದೆ", "Incorrect": "ತಪ್ಪಾಗಿದೆ", "Unanswered": "ಉತ್ತರಿಸಿಲ್ಲ",
        "Choose one answer": "ಒಂದು ಉತ್ತರವನ್ನು ಆಯ್ಕೆಮಾಡಿ", "Previous": "ಹಿಂದಿನದು", "Next": "ಮುಂದೆ",
        "Probability": "ಸಂಭವನೀಯತೆ", "Percentages": "ಶೇಕಡಾವಾರು", "Time and Work": "ಸಮಯ ಮತ್ತು ಕೆಲಸ",
        "Logical Reasoning": "ತಾರ್ಕಿಕ ಚಿಂತನೆ", "Verbal Ability": "ಭಾಷಾ ಸಾಮರ್ಥ್ಯ",
        "Data Interpretation": "ದತ್ತಾಂಶ ವಿಶ್ಲೇಷಣೆ", "Technical Aptitude": "ತಾಂತ್ರಿಕ ಸಾಮರ್ಥ್ಯ",
        "Operating Systems": "ಆಪರೇಟಿಂಗ್ ಸಿಸ್ಟಮ್ಸ್", "DBMS": "ಡೇಟಾಬೇಸ್ ನಿರ್ವಹಣಾ ವ್ಯವಸ್ಥೆ",
        "Computer Networks": "ಕಂಪ್ಯೂಟರ್ ನೆಟ್‌ವರ್ಕ್‌ಗಳು",
        "Easy": "ಸುಲಭ", "Medium": "ಮಧ್ಯಮ", "Hard": "ಕಠಿಣ",
        "TOTAL XP": "ಒಟ್ಟು XP", "APTICOINS": "ಆಪ್ಟಿಕಾಯಿನ್ಸ್", "LEVEL": "ಹಂತ", "STREAK": "ಸತತ ದಿನಗಳು",
        "Daily Challenges": "ದೈನಂದಿನ ಸವಾಲುಗಳು", "Boss Battles": "ಬಾಸ್ ಯುದ್ಧಗಳು",
        "Quest Board": "ಕ್ವೆಸ್ಟ್ ಫಲಕ", "Weekly Tournament": "ವಾರದ ಪಂದ್ಯಾವಳಿ", "Reward Shop": "ಬಹುಮಾನ ಅಂಗಡಿ",
        "Today's run": "ಇಂದಿನ ಸವಾಲು", "Choose your answer": "ನಿಮ್ಮ ಉತ್ತರವನ್ನು ಆಯ್ಕೆಮಾಡಿ",
        "Lock in answer": "ಉತ್ತರವನ್ನು ದೃಢಪಡಿಸಿ", "Submit Challenge": "ಸವಾಲು ಸಲ್ಲಿಸಿ",
        "Claim reward": "ಬಹುಮಾನ ಪಡೆಯಿರಿ", "Daily Missions": "ದೈನಂದಿನ ಕಾರ್ಯಗಳು", "Weekly Missions": "ವಾರದ ಕಾರ್ಯಗಳು",
        "Choose your boss": "ಬಾಸ್ ಆಯ್ಕೆಮಾಡಿ", "Choose difficulty": "ಕಠಿಣತೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ",
        "Start Boss Battle": "ಬಾಸ್ ಯುದ್ಧ ಪ್ರಾರಂಭಿಸಿ", "Prepare for battle": "ಯುದ್ಧಕ್ಕೆ ಸಿದ್ಧರಾಗಿ",
        "Choose Your Topic": "ವಿಷಯವನ್ನು ಆಯ್ಕೆಮಾಡಿ", "Select your topic": "ನಿಮ್ಮ ವಿಷಯ ಆಯ್ಕೆಮಾಡಿ",
        "Submit My Answer": "ನನ್ನ ಉತ್ತರ ಸಲ್ಲಿಸಿ", "Explanation": "ವಿವರಣೆ", "Your Progress": "ನಿಮ್ಮ ಪ್ರಗತಿ",
        "Start adaptive practice  →": "ಹೊಂದಾಣಿಕೆಯ ಅಭ್ಯಾಸ ಪ್ರಾರಂಭಿಸಿ  →",
        "Questions practiced": "ಅಭ್ಯಾಸ ಮಾಡಿದ ಪ್ರಶ್ನೆಗಳು", "Accuracy": "ನಿಖರತೆ", "Current streak": "ಪ್ರಸ್ತುತ ಸತತ ದಿನಗಳು",
        "How can I help you?": "ನಾನು ಹೇಗೆ ಸಹಾಯ ಮಾಡಬಹುದು?", "Response language": "ಉತ್ತರದ ಭಾಷೆ",
        "Student Login": "ವಿದ್ಯಾರ್ಥಿ ಲಾಗಿನ್", "Admin Login": "ನಿರ್ವಾಹಕ ಲಾಗಿನ್",
        "Student Registration": "ವಿದ್ಯಾರ್ಥಿ ನೋಂದಣಿ", "Administrator Login": "ನಿರ್ವಾಹಕರ ಲಾಗಿನ್",
        "Student Name": "ವಿದ್ಯಾರ್ಥಿಯ ಹೆಸರು", "Department": "ವಿಭಾಗ", "USN": "USN",
        "Admin Username": "ನಿರ್ವಾಹಕರ ಬಳಕೆದಾರ ಹೆಸರು", "Admin Password": "ನಿರ್ವಾಹಕರ ಪಾಸ್‌ವರ್ಡ್",
        "Create Your AptiVerse Student Account": "ನಿಮ್ಮ ಆಪ್ಟಿವರ್ಸ್ ವಿದ್ಯಾರ್ಥಿ ಖಾತೆ ರಚಿಸಿ",
        "Create Student Account": "ವಿದ್ಯಾರ್ಥಿ ಖಾತೆ ರಚಿಸಿ", "Admin Student Search": "ವಿದ್ಯಾರ್ಥಿ ಹುಡುಕಾಟ",
        "Department or USN": "ವಿಭಾಗ ಅಥವಾ USN", "Search Students": "ವಿದ್ಯಾರ್ಥಿಗಳನ್ನು ಹುಡುಕಿ",
        "Select student": "ವಿದ್ಯಾರ್ಥಿಯನ್ನು ಆಯ್ಕೆಮಾಡಿ", "View Complete Profile": "ಪೂರ್ಣ ಪ್ರೊಫೈಲ್ ವೀಕ್ಷಿಸಿ",
        "Student Profile": "ವಿದ್ಯಾರ್ಥಿ ಪ್ರೊಫೈಲ್", "Student Information": "ವಿದ್ಯಾರ್ಥಿ ಮಾಹಿತಿ",
        "Ask AI Tutor": "AI ಶಿಕ್ಷಕರನ್ನು ಕೇಳಿ", "AI Tutor is thinking...": "AI ಶಿಕ್ಷಕರು ಯೋಚಿಸುತ್ತಿದ್ದಾರೆ...",
        "Start adaptive practice  →": "ಹೊಂದಾಣಿಕೆಯ ಅಭ್ಯಾಸ ಪ್ರಾರಂಭಿಸಿ  →", "Your progress": "ನಿಮ್ಮ ಪ್ರಗತಿ",
        "Topic mastery": "ವಿಷಯದ ಪರಿಣತಿ", "Your insight": "ನಿಮ್ಮ ಒಳನೋಟ", "Your activity": "ನಿಮ್ಮ ಚಟುವಟಿಕೆ",
        "Recent practice": "ಇತ್ತೀಚಿನ ಅಭ್ಯಾಸ", "Leaderboard": "ಮುಂಚೂಣಿ ಪಟ್ಟಿ", "Milestones": "ಸಾಧನೆಯ ಹಂತಗಳು",
        "Make this hour count.": "ಈ ಒಂದು ಗಂಟೆಯನ್ನು ಸದುಪಯೋಗಪಡಿಸಿಕೊಳ್ಳಿ.",
        "Time limit": "ಸಮಯ ಮಿತಿ", "Format": "ಮಾದರಿ", "Time remaining": "ಉಳಿದಿರುವ ಸಮಯ",
        "Answer review": "ಉತ್ತರಗಳ ಪರಿಶೀಲನೆ", "Start another test": "ಮತ್ತೊಂದು ಪರೀಕ್ಷೆ ಪ್ರಾರಂಭಿಸಿ",
        "Your answer:": "ನಿಮ್ಮ ಉತ್ತರ:", "Correct answer:": "ಸರಿಯಾದ ಉತ್ತರ:", "No answer selected": "ಯಾವುದೇ ಉತ್ತರ ಆಯ್ಕೆಮಾಡಿಲ್ಲ",
        "Prepare for battle": "ಯುದ್ಧಕ್ಕೆ ಸಿದ್ಧರಾಗಿ", "Battle in progress:": "ಯುದ್ಧ ನಡೆಯುತ್ತಿದೆ:",
        "Choose or change your answer": "ಉತ್ತರ ಆಯ್ಕೆಮಾಡಿ ಅಥವಾ ಬದಲಾಯಿಸಿ", "All ten questions are answered.": "ಹತ್ತು ಪ್ರಶ್ನೆಗಳಿಗೂ ಉತ್ತರಿಸಲಾಗಿದೆ.",
        "Claim +": "+ ಬಹುಮಾನ ಪಡೆಯಿರಿ", "Active on your profile": "ನಿಮ್ಮ ಪ್ರೊಫೈಲ್‌ನಲ್ಲಿ ಸಕ್ರಿಯವಾಗಿದೆ",
        "Apply to profile": "ಪ್ರೊಫೈಲ್‌ಗೆ ಅನ್ವಯಿಸಿ", "Your Inventory": "ನಿಮ್ಮ ಸಂಗ್ರಹ", "Recent AptiCoin activity": "ಇತ್ತೀಚಿನ AptiCoin ಚಟುವಟಿಕೆ",
        "Redeem for": "ಇದಕ್ಕೆ ರಿಡೀಮ್ ಮಾಡಿ", "Owned": "ನಿಮ್ಮದಾಗಿದೆ", "Choose a number to jump": "ಪ್ರಶ್ನೆಗೆ ಹೋಗಲು ಸಂಖ್ಯೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ",
        "APTIVERSE · LEARN WITH MOMENTUM": "ಆಪ್ಟಿವರ್ಸ್ · ಉತ್ಸಾಹದಿಂದ ಕಲಿಯಿರಿ",
        "Your next opportunity starts with one question.": "ನಿಮ್ಮ ಮುಂದಿನ ಅವಕಾಶವು ಒಂದು ಪ್ರಶ್ನೆಯಿಂದ ಆರಂಭವಾಗುತ್ತದೆ.",
        "Build confidence for placement aptitude tests with focused practice that adapts as you improve.": "ನಿಮ್ಮ ಪ್ರಗತಿಗೆ ತಕ್ಕಂತೆ ಬದಲಾಗುವ ಅಭ್ಯಾಸದಿಂದ ಉದ್ಯೋಗ ಸಾಮರ್ಥ್ಯ ಪರೀಕ್ಷೆಗಳಿಗೆ ಆತ್ಮವಿಶ್ವಾಸ ಬೆಳೆಸಿಕೊಳ್ಳಿ.",
        "Practice that adjusts to your level": "ನಿಮ್ಮ ಮಟ್ಟಕ್ಕೆ ತಕ್ಕ ಅಭ್ಯಾಸ", "Clear progress, streaks, and milestones": "ಸ್ಪಷ್ಟ ಪ್ರಗತಿ, ಸತತ ದಿನಗಳು ಮತ್ತು ಸಾಧನೆಗಳು",
        "Hints and explanations when you need them": "ಅಗತ್ಯವಿದ್ದಾಗ ಸುಳಿವುಗಳು ಮತ್ತು ವಿವರಣೆಗಳು",
        "A little focused practice today moves you closer to your placement goal.": "ಇಂದಿನ ಸ್ವಲ್ಪ ಏಕಾಗ್ರ ಅಭ್ಯಾಸವು ನಿಮ್ಮ ಉದ್ಯೋಗ ಗುರಿಗೆ ಹತ್ತಿರವಾಗಿಸುತ್ತದೆ.",
        "YOUR NEXT MOVE": "ನಿಮ್ಮ ಮುಂದಿನ ಹೆಜ್ಜೆ", "Build momentum, one question at a time.": "ಪ್ರತಿ ಪ್ರಶ್ನೆಯೊಂದಿಗೆ ಪ್ರಗತಿ ಸಾಧಿಸಿ.",
        "Jump into an adaptive session and let AptiVerse tune the challenge to your progress.": "ಹೊಂದಾಣಿಕೆಯ ಅಭ್ಯಾಸ ಆರಂಭಿಸಿ; ನಿಮ್ಮ ಪ್ರಗತಿಗೆ ತಕ್ಕಂತೆ ಆಪ್ಟಿವರ್ಸ್ ಸವಾಲನ್ನು ಹೊಂದಿಸುತ್ತದೆ.",
        "Your learning map starts here.": "ನಿಮ್ಮ ಕಲಿಕೆಯ ನಕ್ಷೆ ಇಲ್ಲಿಂದ ಆರಂಭವಾಗುತ್ತದೆ.",
        "Ready when you are.": "ನೀವು ಸಿದ್ಧರಾದಾಗ ಆರಂಭಿಸಿ.",
        "PLACEMENT READINESS · FULL-LENGTH MOCK TEST": "ಉದ್ಯೋಗ ಸಿದ್ಧತೆ · ಪೂರ್ಣಾವಧಿ ಮಾದರಿ ಪರೀಕ್ಷೆ",
        "Answer all 40 questions across aptitude and technical topics.": "ಸಾಮರ್ಥ್ಯ ಮತ್ತು ತಾಂತ್ರಿಕ ವಿಷಯಗಳ 40 ಪ್ರಶ್ನೆಗಳಿಗೆ ಉತ್ತರಿಸಿ.",
        "The timer begins only after you select Start Test.": "ನೀವು ಪರೀಕ್ಷೆ ಪ್ರಾರಂಭಿಸಿದ ನಂತರವೇ ಸಮಯ ಪ್ರಾರಂಭವಾಗುತ್ತದೆ.",
        "APTIVERSE · PRACTICE · COMPETE · EARN": "ಆಪ್ಟಿವರ್ಸ್ · ಅಭ್ಯಾಸ · ಸ್ಪರ್ಧೆ · ಗಳಿಕೆ",
        "Turn focused practice into daily wins, boss clears, quests, and tournament rank.": "ಏಕಾಗ್ರ ಅಭ್ಯಾಸದಿಂದ ದೈನಂದಿನ ಗೆಲುವು, ಬಾಸ್ ಜಯ, ಕ್ವೆಸ್ಟ್ ಮತ್ತು ಪಂದ್ಯಾವಳಿ ಸ್ಥಾನ ಗಳಿಸಿ.",
    },
    "hi": {
        "Dashboard": "डैशबोर्ड", "AptiVerse Arena": "AptiVerse एरीना",
        "Adaptive Quiz": "अनुकूली क्विज़", "Placement Test": "प्लेसमेंट परीक्षा",
        "AI Tutor": "AI ट्यूटर", "Leaderboard": "लीडरबोर्ड", "My Profile": "मेरी प्रोफ़ाइल",
        "YOUR SPACE": "आपका क्षेत्र", "Language": "भाषा", "English": "अंग्रेज़ी",
        "ಕನ್ನಡ": "कन्नड़", "हिन्दी": "हिन्दी", "Kannada": "कन्नड़", "Hindi": "हिन्दी", "Tamil": "तमिल", "Sign out": "साइन आउट",
        "Welcome to AptiVerse": "AptiVerse में आपका स्वागत है", "Sign in to continue your learning journey.": "अपनी सीखने की यात्रा जारी रखने के लिए साइन इन करें।",
        "Welcome back": "वापसी पर स्वागत है",
        "Login": "लॉगिन", "Create Account": "खाता बनाएँ", "Welcome Back!": "वापसी पर स्वागत है!",
        "Username": "उपयोगकर्ता नाम", "Password": "पासवर्ड", "Please enter both username and password.": "कृपया उपयोगकर्ता नाम और पासवर्ड दोनों दर्ज करें।",
        "Login successful!": "लॉगिन सफल रहा!", "Create Your AptiVerse Account": "अपना AptiVerse खाता बनाएँ",
        "Choose Username": "उपयोगकर्ता नाम चुनें", "Create Password": "पासवर्ड बनाएँ",
        "Confirm Password": "पासवर्ड की पुष्टि करें", "Please fill in all fields.": "कृपया सभी फ़ील्ड भरें।",
        "Passwords do not match.": "पासवर्ड मेल नहीं खाते।", "Placement Test Result": "प्लेसमेंट परीक्षा का परिणाम",
        "Start Test": "परीक्षा शुरू करें", "Submit Test": "परीक्षा जमा करें", "Questions": "प्रश्न",
        "Question": "प्रश्न", "QUESTION": "प्रश्न",
        "Correct": "सही", "Incorrect": "गलत", "Unanswered": "अनुत्तरित",
        "Choose one answer": "एक उत्तर चुनें", "Previous": "पिछला", "Next": "अगला",
        "Probability": "प्रायिकता", "Percentages": "प्रतिशत", "Time and Work": "समय और कार्य",
        "Logical Reasoning": "तार्किक तर्क", "Verbal Ability": "मौखिक क्षमता",
        "Data Interpretation": "डेटा विश्लेषण", "Technical Aptitude": "तकनीकी योग्यता",
        "Operating Systems": "ऑपरेटिंग सिस्टम", "DBMS": "डेटाबेस प्रबंधन प्रणाली",
        "Computer Networks": "कंप्यूटर नेटवर्क",
        "Easy": "आसान", "Medium": "मध्यम", "Hard": "कठिन",
        "TOTAL XP": "कुल XP", "APTICOINS": "AptiCoins", "LEVEL": "स्तर", "STREAK": "लगातार दिन",
        "Daily Challenges": "दैनिक चुनौतियाँ", "Boss Battles": "बॉस बैटल",
        "Quest Board": "क्वेस्ट बोर्ड", "Weekly Tournament": "साप्ताहिक टूर्नामेंट", "Reward Shop": "रिवॉर्ड शॉप",
        "Today's run": "आज की चुनौती", "Choose your answer": "अपना उत्तर चुनें",
        "Lock in answer": "उत्तर पक्का करें", "Submit Challenge": "चुनौती जमा करें",
        "Claim reward": "इनाम लें", "Daily Missions": "दैनिक मिशन", "Weekly Missions": "साप्ताहिक मिशन",
        "Choose your boss": "अपना बॉस चुनें", "Choose difficulty": "कठिनाई चुनें",
        "Start Boss Battle": "बॉस बैटल शुरू करें", "Prepare for battle": "लड़ाई के लिए तैयार हों",
        "Choose Your Topic": "अपना विषय चुनें", "Select your topic": "अपना विषय चुनें",
        "Submit My Answer": "मेरा उत्तर जमा करें", "Explanation": "व्याख्या", "Your Progress": "आपकी प्रगति",
        "Start adaptive practice  →": "अनुकूली अभ्यास शुरू करें  →",
        "Questions practiced": "अभ्यास किए गए प्रश्न", "Accuracy": "सटीकता", "Current streak": "वर्तमान लगातार दिन",
        "How can I help you?": "मैं आपकी कैसे मदद करूँ?", "Response language": "उत्तर की भाषा",
        "Student Login": "छात्र लॉगिन", "Admin Login": "एडमिन लॉगिन",
        "Student Registration": "छात्र पंजीकरण", "Administrator Login": "एडमिन लॉगिन",
        "Student Name": "छात्र का नाम", "Department": "विभाग", "USN": "USN",
        "Admin Username": "एडमिन उपयोगकर्ता नाम", "Admin Password": "एडमिन पासवर्ड",
        "Create Your AptiVerse Student Account": "अपना AptiVerse छात्र खाता बनाएँ",
        "Create Student Account": "छात्र खाता बनाएँ", "Admin Student Search": "छात्र खोज",
        "Department or USN": "विभाग या USN", "Search Students": "छात्र खोजें",
        "Select student": "छात्र चुनें", "View Complete Profile": "पूरी प्रोफ़ाइल देखें",
        "Student Profile": "छात्र प्रोफ़ाइल", "Student Information": "छात्र जानकारी",
        "Ask AI Tutor": "AI ट्यूटर से पूछें", "AI Tutor is thinking...": "AI ट्यूटर सोच रहा है...",
        "Your progress": "आपकी प्रगति", "Topic mastery": "विषय पर पकड़", "Your insight": "आपकी जानकारी",
        "Your activity": "आपकी गतिविधि", "Recent practice": "हाल का अभ्यास", "Milestones": "उपलब्धियाँ",
        "Make this hour count.": "इस एक घंटे का पूरा उपयोग करें।", "Time limit": "समय सीमा",
        "Format": "प्रारूप", "Time remaining": "शेष समय", "Answer review": "उत्तर की समीक्षा",
        "Start another test": "एक और परीक्षा शुरू करें", "Your answer:": "आपका उत्तर:",
        "Correct answer:": "सही उत्तर:", "No answer selected": "कोई उत्तर नहीं चुना गया",
        "Battle in progress:": "लड़ाई जारी है:", "Choose or change your answer": "उत्तर चुनें या बदलें",
        "Your Inventory": "आपकी सूची", "Recent AptiCoin activity": "हाल की AptiCoin गतिविधि",
        "Redeem for": "के लिए रिडीम करें", "Owned": "आपके पास है", "Choose a number to jump": "प्रश्न पर जाने के लिए संख्या चुनें",
        "APTIVERSE · LEARN WITH MOMENTUM": "AptiVerse · गति के साथ सीखें",
        "Your next opportunity starts with one question.": "आपका अगला अवसर एक प्रश्न से शुरू होता है।",
        "Build confidence for placement aptitude tests with focused practice that adapts as you improve.": "अपने प्रदर्शन के अनुसार ढलने वाले अभ्यास से प्लेसमेंट परीक्षा के लिए आत्मविश्वास बढ़ाएँ।",
        "Practice that adjusts to your level": "आपके स्तर के अनुसार अभ्यास", "Clear progress, streaks, and milestones": "स्पष्ट प्रगति, लगातार अभ्यास और उपलब्धियाँ",
        "Hints and explanations when you need them": "ज़रूरत पड़ने पर संकेत और व्याख्याएँ",
        "A little focused practice today moves you closer to your placement goal.": "आज का थोड़ा एकाग्र अभ्यास आपको प्लेसमेंट लक्ष्य के करीब ले जाता है।",
        "YOUR NEXT MOVE": "आपका अगला कदम", "Build momentum, one question at a time.": "हर प्रश्न के साथ आगे बढ़ें।",
        "Jump into an adaptive session and let AptiVerse tune the challenge to your progress.": "अनुकूली अभ्यास शुरू करें; AptiVerse आपकी प्रगति के अनुसार चुनौती चुनेगा।",
        "Your learning map starts here.": "आपका सीखने का सफ़र यहाँ से शुरू होता है।", "Ready when you are.": "जब आप तैयार हों, शुरू करें।",
        "PLACEMENT READINESS · FULL-LENGTH MOCK TEST": "प्लेसमेंट तैयारी · पूर्ण अवधि का मॉक टेस्ट",
        "Answer all 40 questions across aptitude and technical topics.": "एप्टीट्यूड और तकनीकी विषयों के सभी 40 प्रश्नों के उत्तर दें।",
        "The timer begins only after you select Start Test.": "परीक्षा शुरू करने पर ही टाइमर चलेगा।",
        "APTIVERSE · PRACTICE · COMPETE · EARN": "AptiVerse · अभ्यास · मुकाबला · कमाई",
        "Turn focused practice into daily wins, boss clears, quests, and tournament rank.": "एकाग्र अभ्यास से दैनिक जीत, बॉस बैटल, क्वेस्ट और टूर्नामेंट रैंक पाएँ।",
    },
}

CATALOG["kn"]["Company-Wise Preparation"] = "ಕಂಪನಿ-ವಾರು ತಯಾರಿ"
CATALOG["hi"]["Company-Wise Preparation"] = "कंपनी-वार तैयारी"


def current_language():
    return _streamlit.session_state.get("app_language", "English")


def tr(text):
    """Translate a catalogued interface string, leaving unknown content intact."""
    if not isinstance(text, str):
        return text
    code = LANGUAGES.get(current_language(), "en")
    return CATALOG.get(code, {}).get(text, text)


def localize_ui(text):
    """Translate known labels inside short markdown and status messages too."""
    if not isinstance(text, str):
        return text
    code = LANGUAGES.get(current_language(), "en")
    catalog = CATALOG.get(code, {})
    if text in catalog:
        return catalog[text]
    for source in sorted(catalog, key=len, reverse=True):
        if source and source in text:
            text = text.replace(source, catalog[source])
    return text


def localize_question(question):
    """Return a display copy of a question, preserving English scoring values."""
    code = LANGUAGES.get(current_language(), "en")
    if code == "en":
        return copy.deepcopy(question)
    display = copy.deepcopy(question)
    for field in ("question", "explanation", "topic", "difficulty", "subtopic"):
        localized = question.get(f"{field}_{code}")
        if localized:
            display[field] = localized
    localized_options = question.get(f"options_{code}")
    if localized_options and len(localized_options) == len(question.get("options", [])):
        display["_option_labels"] = dict(zip(question["options"], localized_options))
    localized_answer = question.get(
        f"answer_{code}", question.get(f"correct_answer_{code}")
    )
    if not localized_answer:
        source_options = question.get("options", [])
        source_answer = question.get("answer", question.get("correct_answer"))
        localized_options = display.get("_option_labels", {})
        if source_answer in localized_options:
            localized_answer = localized_options[source_answer]
        else:
            localized_answer = source_answer
    display["_display_answer"] = localized_answer
    return display


class _LocalizedStreamlit:
    """Translate Streamlit's visible copy while keeping widget values stable."""
    _value_widgets = {"radio", "selectbox", "multiselect"}

    def __getattr__(self, name):
        target = getattr(_streamlit, name)
        if not callable(target) or name.startswith("_"):
            return target

        def localized_call(*args, **kwargs):
            if name in self._value_widgets:
                args = list(args)
                if args:
                    args[0] = localize_ui(args[0])
                elif "label" in kwargs:
                    kwargs["label"] = localize_ui(kwargs["label"])
                # Keep the source values returned by widgets (used by scoring
                # and database keys) while presenting translated labels.
                kwargs.setdefault("format_func", localize_ui)
                return target(*args, **kwargs)

            def translate(value):
                if isinstance(value, str):
                    return localize_ui(value)
                if isinstance(value, tuple):
                    return tuple(translate(item) for item in value)
                if isinstance(value, list):
                    return [translate(item) for item in value]
                return value

            return target(
                *(translate(value) for value in args),
                **{key: translate(value) for key, value in kwargs.items()},
            )

        return localized_call


st = _LocalizedStreamlit()
