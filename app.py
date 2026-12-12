from localization import st, LANGUAGES, tr, localize_question
import time
import json
import os
import secrets
from datetime import datetime
from html import escape
from dotenv import load_dotenv

from database.database import (
    initialize_database,
    login_student,
    register_student,
    get_student_attempts,
    get_student_profile,
    search_students,
)

from database.gamification import (
    award_xp,
    get_gamification_profile,
    unlock_achievement,
    get_achievements,
    get_leaderboard
)

from question_bank.question_engine import (
    load_questions,
    get_question,
    record_attempt,
    get_student_performance
)

from dashboard import display_student_dashboard
from ai_tutor import ask_ai_tutor, RESPONSE_LANGUAGES
from ml.adaptive_engine import get_adaptive_recommendation
from database.arena import initialize_arena_tables
from database.arena import get_active_profile_theme, get_arena_coin_balance
from database.placement import initialize_placement_tables
from database.placement import get_latest_placement_attempt
from arena_page import display_arena
from placement_test import display_placement_test
from company_preparation.company_database import initialize_company_tables
from company_preparation.company_quiz import display_company_preparation


# Read optional administrator credentials and initialize the database once per
# Streamlit server process. Streamlit reruns this file after user interactions.
load_dotenv()


@st.cache_resource(show_spinner=False)
def initialize_app_database():
    initialize_database()
    initialize_arena_tables()
    initialize_placement_tables()
    initialize_company_tables()


initialize_app_database()


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AptiVerse",
    page_icon="🎯",
    layout="wide"
)


# ==========================================
# SESSION STATE INITIALIZATION
# ==========================================

defaults = {
    "logged_in": False,
    "auth_role": None,
    "user_id": None,
    "username": None,
    "page": "Login",

    "quiz_active": False,
    "quiz_topic": None,
    "quiz_difficulty": "Easy",
    "quiz_question": None,
    "quiz_feedback": None,

    "easy_correct_streak": 0,
    "medium_correct_streak": 0,
    "consecutive_wrong": 0,

    "attempted_ids_by_difficulty": {
        "Easy": [],
        "Medium": [],
        "Hard": []
    },

    "question_started_at": None,
    "last_answered_question": None,
    "last_tutor_response": None,
    "last_tutor_response_language": None,
    "placement_current_index": 0,
    "app_language": "English",
    "admin_search_results": [],
    "admin_view_student_id": None,
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


def sync_tutor_response_language():
    selected = {
        "ಕನ್ನಡ": "Kannada",
        "हिन्दी": "Hindi",
    }.get(st.session_state.get("app_language"), "English")
    st.session_state["tutor_language_before"] = selected
    st.session_state["tutor_language_after"] = selected


# ==========================================
# CUSTOM CSS - APTIVERSE PREMIUM UI
# ==========================================

st.markdown("""
<style>

/* ---------- GLOBAL ---------- */

.stApp {
    background: #0B1020;
    color: #F1F3FA;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1250px;
}

h1, h2, h3 {
    color: #F5F6FF !important;
    font-weight: 700 !important;
    letter-spacing: -0.5px;
}

p, label, li {
    color: #C4C9DA;
}

/* ---------- SIDEBAR ---------- */

section[data-testid="stSidebar"] {
    background: #0A0F1D;
    border-right: 1px solid #252D43;
}

section[data-testid="stSidebar"] > div {
    padding-top: 2rem;
}

section[data-testid="stSidebar"] h2 {
    color: #A99AFF !important;
    font-size: 27px !important;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    background: transparent;
    padding: 10px 14px;
    border-radius: 10px;
    transition: 0.2s ease;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: #202945;
}

/* ---------- BUTTONS ---------- */

.stButton > button,
.stFormSubmitButton > button {
    background: linear-gradient(135deg, #A78BFA, #C4B5FD);
    color: #17152F !important;
    border: none;
    border-radius: 12px;
    padding: 12px 20px;
    font-weight: 800;
    min-height: 46px;
    box-shadow: 0 4px 15px rgba(167, 139, 250, 0.30);
    transition: all 0.25s ease;
}

.stButton > button p,
.stFormSubmitButton > button p {
    color: #17152F !important;
    font-weight: 800 !important;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: linear-gradient(135deg, #C4B5FD, #DDD6FE);
    color: #17152F !important;
    box-shadow: 0 6px 22px rgba(196, 181, 253, 0.45);
    transform: translateY(-2px);
}

/* ---------- METRIC CARDS ---------- */

div[data-testid="stMetric"] {
    background: linear-gradient(145deg, #1A2340, #171D32);
    border: 1px solid #303B5B;
    border-radius: 16px;
    padding: 20px;
    box-shadow: 0 5px 18px rgba(0,0,0,0.15);
}

div[data-testid="stMetricLabel"] {
    color: #AEB9D5 !important;
}

div[data-testid="stMetricValue"] {
    color: #FFFFFF !important;
    font-weight: 750;
}

/* ---------- INPUTS ---------- */

.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background: #151E33 !important;
    color: white !important;
    border: 1px solid #35415F !important;
    border-radius: 10px !important;
}

div[data-baseweb="select"] > div {
    background: #151E33 !important;
    border-color: #35415F !important;
    border-radius: 10px !important;
    color: white !important;
}

/* ---------- RADIO OPTIONS ---------- */

div[data-testid="stRadio"] label {
    background: #171F35;
    border: 1px solid #303B5B;
    border-radius: 10px;
    padding: 12px 15px;
    margin-bottom: 8px;
    transition: 0.2s ease;
}

div[data-testid="stRadio"] label:hover {
    border-color: #8874FF;
    background: #202A47;
}

/* ---------- EXPANDERS ---------- */

div[data-testid="stExpander"] {
    background: #151E33;
    border: 1px solid #303B5B;
    border-radius: 13px;
    overflow: hidden;
}

div[data-testid="stExpander"] summary {
    color: #F1F3FA;
    font-weight: 600;
}

/* ---------- TABS ---------- */

button[data-baseweb="tab"] {
    color: #AEB9D5;
    font-weight: 600;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #A99AFF;
}

/* ---------- PROGRESS ---------- */

div[data-testid="stProgressBar"] > div > div {
    background: linear-gradient(90deg, #7457F5, #48A4FF);
    border-radius: 20px;
}

div[data-testid="stProgressBar"] {
    background: #29334C;
    border-radius: 20px;
}

/* ---------- DIVIDERS ---------- */

hr {
    border-color: #2B3550 !important;
}

/* ---------- ALERTS ---------- */

div[data-testid="stAlert"] {
    border-radius: 12px;
}

/* ---------- LOGIN BRANDING ---------- */

.app-title {
    font-size: 48px;
    font-weight: 850;
    letter-spacing: -2px;
    background: linear-gradient(90deg, #A995FF, #5EABFF);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.app-subtitle {
    font-size: 17px;
    color: #AAB4CE;
    margin-top: 5px;
}

/* ---------- HIDE STREAMLIT DEFAULT ELEMENTS ---------- */

#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

/* ---------- RESPONSIVE ---------- */

@media (max-width: 768px) {
    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }

    .app-title {
        font-size: 36px;
    }
}

/* ---------- PAGE AND CARD STRUCTURE ---------- */

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(145deg, rgba(24, 34, 59, .84), rgba(17, 25, 44, .94)) !important;
    border: 1px solid #303D5B !important;
    border-radius: 18px !important;
    padding: 18px !important;
    box-shadow: 0 10px 28px rgba(0, 0, 0, .18) !important;
}

.stApp {
    background:
      radial-gradient(ellipse at 12% 0%, rgba(96, 72, 180, .12), transparent 34%),
      radial-gradient(ellipse at 94% 13%, rgba(43, 119, 174, .08), transparent 28%),
      #0B1020;
}

.block-container {
    max-width: 1420px;
    padding: 2.1rem 2.4rem 3.5rem;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0A0F1D 0%, #10172B 100%);
    border-right: 1px solid rgba(140, 154, 194, .13);
}

section[data-testid="stSidebar"] > div {
    padding: 1.4rem 1rem 1.5rem;
}

.sidebar-brand {
    padding: 10px 10px 20px;
}

.sidebar-brand-name {
    color: #F4F2FF;
    font-size: 24px;
    line-height: 1.1;
    font-weight: 850;
    letter-spacing: -.8px;
}

.sidebar-brand-tag {
    color: #8793B0;
    font-size: 10px;
    font-weight: 750;
    letter-spacing: 2px;
    margin-top: 7px;
}

.sidebar-user {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 13px 12px;
    margin: 0 0 18px;
    border-radius: 16px;
    background: linear-gradient(135deg, rgba(147, 126, 255, .15), rgba(77, 139, 206, .08));
    border: 1px solid rgba(164, 151, 226, .18);
}

.sidebar-avatar {
    width: 38px;
    height: 38px;
    flex: 0 0 38px;
    display: grid;
    place-items: center;
    border-radius: 13px;
    color: #211D3E;
    background: linear-gradient(145deg, #D1C5FF, #9BC5FF);
    font-weight: 850;
}

.sidebar-user-name { color: #F1F3FA; font-weight: 750; font-size: 13px; }
.sidebar-user-meta { color: #A5B0CA; font-size: 11px; margin-top: 3px; }

.st-key-page_nav [data-testid="stRadio"] > label {
    color: #9DA9C4;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1.4px;
    text-transform: uppercase;
    padding-left: 10px;
}

.st-key-page_nav [role="radiogroup"] { gap: 5px; }

.st-key-page_nav [role="radiogroup"] label {
    min-height: 44px;
    padding: 9px 12px !important;
    margin: 0 !important;
    border: 1px solid transparent !important;
    border-radius: 12px !important;
    background: transparent !important;
    transition: background .18s ease, border-color .18s ease;
}

.st-key-page_nav [role="radiogroup"] label:hover {
    background: rgba(144, 132, 206, .10) !important;
    border-color: rgba(155, 143, 218, .12) !important;
}

.st-key-page_nav [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(100deg, rgba(134, 111, 232, .22), rgba(67, 121, 177, .10)) !important;
    border-color: rgba(166, 151, 255, .28) !important;
}

.st-key-page_nav [role="radiogroup"] label:has(input:checked) p {
    color: #F5F2FF !important;
    font-weight: 750;
}

div[data-testid="stMetric"] {
    min-height: 112px;
    background: linear-gradient(145deg, #19233B, #131C31);
    border: 1px solid #303D5B;
    border-radius: 17px;
    padding: 18px 19px;
    box-shadow: 0 9px 24px rgba(0, 0, 0, .16);
}

div[data-testid="stMetricLabel"] p {
    color: #AAB5CE !important;
    font-size: 12px;
    font-weight: 650;
}

div[data-testid="stMetricValue"] {
    color: #F8F8FF !important;
    font-weight: 800;
    letter-spacing: -.6px;
}

.stButton > button, .stFormSubmitButton > button {
    border-radius: 12px;
    min-height: 44px;
    font-weight: 750;
}

.stTabs [data-baseweb="tab-list"] { gap: 7px; }
.stTabs [data-baseweb="tab"] {
    height: 43px;
    padding: 0 15px;
    border-radius: 11px 11px 0 0;
    color: #AEB9D5;
    font-weight: 650;
}

.dashboard-eyebrow {
    color: #A99AFF;
    font-size: 10px;
    font-weight: 850;
    letter-spacing: 2px;
    margin-bottom: 7px;
}
.dashboard-title { margin: 0 !important; letter-spacing: -1.2px !important; }
.dashboard-subtitle { color: #AAB4CE; margin: 5px 0 22px; font-size: 14px; }

.st-key-dashboard_hero {
    padding: 26px 28px;
    margin-bottom: 20px;
    border: 1px solid rgba(173, 158, 255, .26);
    border-radius: 23px;
    background:
      radial-gradient(circle at 82% 8%, rgba(131, 103, 246, .20), transparent 28%),
      linear-gradient(120deg, #171E36 0%, #1C2141 52%, #162C45 100%);
    box-shadow: 0 18px 42px rgba(3, 6, 18, .24);
}

.hero-kicker, .insight-label {
    color: #B7A8FF;
    font-size: 10px;
    font-weight: 850;
    letter-spacing: 1.7px;
}
.hero-title { color: #F6F4FF; font-size: 25px; font-weight: 800; line-height: 1.2; margin-top: 8px; max-width: 540px; }
.hero-copy { color: #B8C1D7; font-size: 13px; line-height: 1.6; margin: 9px 0 17px; max-width: 540px; }
.st-key-dashboard_hero .stButton > button { box-shadow: 0 6px 20px rgba(129, 104, 243, .22); }

.level-panel {
    padding: 18px;
    border-radius: 17px;
    background: rgba(8, 13, 29, .34);
    border: 1px solid rgba(211, 205, 255, .16);
}
.level-panel-top { display: flex; justify-content: space-between; color: #C6BEFF; font-size: 10px; font-weight: 850; letter-spacing: 1px; }
.level-panel-title { color: #F7F6FF; font-size: 18px; font-weight: 750; margin: 12px 0; }
.level-track { height: 8px; overflow: hidden; background: rgba(221, 225, 245, .14); border-radius: 99px; }
.level-track span { display: block; height: 100%; border-radius: inherit; background: linear-gradient(90deg, #A78BFA, #63B7F2); }
.level-panel-hint { color: #B4BED5; font-size: 11px; margin-top: 9px; }

.section-heading { color: #F1F3FA; font-size: 20px; font-weight: 800; letter-spacing: -.4px; margin: 28px 0 13px; }
.section-subheading { color: #EFF1FA; font-size: 15px; font-weight: 750; margin: 1px 0 15px; }
.topic-name, .activity-title { color: #F2F3FC; font-size: 13px; font-weight: 700; }
.topic-detail, .activity-meta { color: #98A5C1; font-size: 11px; margin: 3px 0 8px; }
.topic-score { text-align: right; color: #D8D0FF; font-size: 19px; font-weight: 800; }
.insight-title { color: #F4F2FF; font-size: 19px; font-weight: 780; margin: 4px 0; }
.insight-copy { color: #AEB9D0; font-size: 12px; line-height: 1.55; }
.empty-state { color: #AEB9D0; line-height: 1.7; padding: 12px 0; }
.empty-state strong { color: #F3F2FF; }
.activity-status { text-align: right; font-size: 11px; font-weight: 750; }
.activity-good { color: #7DE0B4; }
.activity-review { color: #F3C784; }
.rank-callout { display: flex; justify-content: space-between; align-items: center; padding: 10px 12px; margin-bottom: 9px; border-radius: 12px; background: rgba(147, 126, 255, .11); }
.rank-callout span { color: #AEB9D0; font-size: 10px; font-weight: 800; letter-spacing: 1.2px; }
.rank-callout strong { color: #E7DFFF; font-size: 22px; }
.leader-row { display: flex; justify-content: space-between; gap: 10px; padding: 9px 2px; color: #B7C1D7; font-size: 12px; border-bottom: 1px solid rgba(141, 153, 184, .12); }
.leader-row:last-child { border-bottom: 0; }
.leader-row span:last-child { white-space: nowrap; color: #A99AFF; font-weight: 700; }
.leader-current { color: #F6F3FF; }
.achievement-chip { display: flex; align-items: center; gap: 10px; min-height: 50px; padding: 11px 13px; border: 1px solid rgba(174, 160, 255, .18); background: rgba(129, 104, 243, .08); border-radius: 13px; color: #E5E1FF; font-size: 12px; font-weight: 700; }
.achievement-mark { color: #D8B76A; font-size: 18px; }

.login-intro {
    min-height: 530px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    padding: 42px 38px;
    border: 1px solid rgba(173, 158, 255, .22);
    border-radius: 25px;
    background:
      radial-gradient(circle at 82% 16%, rgba(131, 103, 246, .24), transparent 29%),
      linear-gradient(145deg, #171E36, #11192C 72%);
    box-shadow: 0 18px 48px rgba(0, 0, 0, .24);
}
.login-intro-kicker { color: #B7A8FF; font-size: 10px; font-weight: 850; letter-spacing: 2px; }
.login-intro-title { color: #F7F5FF; font-size: clamp(32px, 4vw, 48px); font-weight: 850; letter-spacing: -1.7px; line-height: 1.07; margin: 14px 0; }
.login-intro-copy { color: #AEB9D0; max-width: 450px; font-size: 14px; line-height: 1.7; }
.login-feature-list { display: grid; gap: 11px; margin-top: 32px; }
.login-feature { display: flex; gap: 11px; align-items: center; color: #D4D9EA; font-size: 13px; }
.login-feature-mark { color: #B9A9FF; font-size: 17px; }
.login-panel-title { color: #F5F4FF; font-size: 23px; font-weight: 800; letter-spacing: -.5px; margin-bottom: 5px; }
.login-panel-copy { color: #AAB4CE; font-size: 13px; margin-bottom: 18px; }

@media (max-width: 900px) {
    .block-container { padding: 1.4rem 1.1rem 2.5rem; }
    .st-key-dashboard_hero { padding: 20px; }
}

@media (max-width: 650px) {
    .login-intro { min-height: auto; padding: 28px 24px; }
    .login-intro-title { font-size: 34px; }
    .hero-title { font-size: 21px; }
}

/* Question text */
.question-text {
    font-size: 21px;
    font-weight: 650;
    line-height: 1.7;
    color: #F4F5FF;
    padding: 12px 0;
}

/* Small section labels */
.card-label {
    color: #A99AFF;
    font-size: 12px;
    font-weight: 750;
    letter-spacing: 1.5px;
    text-transform: uppercase;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# LOGIN PAGE
# ==========================================

def login_page():

    language_col, _ = st.columns([0.35, 0.65])
    with language_col:
        st.selectbox(
            tr("Language"),
            list(LANGUAGES),
            key="app_language",
            on_change=sync_tutor_response_language,
        )

    brand_col, auth_col = st.columns([1.15, 0.85], gap="large", vertical_alignment="center")

    with brand_col:
        st.markdown(
            """
            <section class="login-intro">
              <div class="login-intro-kicker">APTIVERSE · LEARN WITH MOMENTUM</div>
              <div class="login-intro-title">Your next opportunity starts with one question.</div>
              <div class="login-intro-copy">Build confidence for placement aptitude tests with focused practice that adapts as you improve.</div>
              <div class="login-feature-list">
                <div class="login-feature"><span class="login-feature-mark">✦</span><span>Practice that adjusts to your level</span></div>
                <div class="login-feature"><span class="login-feature-mark">✦</span><span>Clear progress, streaks, and milestones</span></div>
                <div class="login-feature"><span class="login-feature-mark">✦</span><span>Hints and explanations when you need them</span></div>
              </div>
            </section>
            """,
            unsafe_allow_html=True,
        )

    with auth_col:
        st.markdown('<div class="login-panel-title">Welcome to AptiVerse</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-panel-copy">Sign in to continue your learning journey.</div>', unsafe_allow_html=True)

        student_tab, admin_tab, register_tab = st.tabs(
            ["Student Login", "Admin Login", "Student Registration"]
        )

        with student_tab:
            st.subheader("Student Login")
            with st.form("student_login_form"):
                login_name = st.text_input("Student Name", key="student_login_name")
                login_department = st.text_input("Department", key="student_login_department")
                login_usn = st.text_input("USN", key="student_login_usn")
                login_password = st.text_input(
                    "Password", type="password", key="student_login_password"
                )
                login_clicked = st.form_submit_button(
                    "Student Login", use_container_width=True
                )

            st.caption(
                "For an older account without profile details, enter your old username as your name and USN, and leave Department blank."
            )
            if login_clicked:
                if not login_name.strip() or not login_usn.strip() or not login_password:
                    st.warning("Enter your student name, USN, and password.")
                else:
                    success, result = login_student(
                        login_usn,
                        login_password,
                        student_name=login_name,
                        department=login_department,
                        usn=login_usn,
                    )
                    if success:
                        st.session_state.logged_in = True
                        st.session_state.auth_role = "student"
                        st.session_state.user_id = result
                        st.session_state.username = login_name.strip()
                        st.session_state.page = "Dashboard"
                        st.session_state.nav_selection = "Dashboard"
                        st.rerun()
                    else:
                        st.error(result)

        with admin_tab:
            st.subheader("Administrator Login")
            with st.form("admin_login_form"):
                admin_username = st.text_input("Admin Username", key="admin_login_username")
                admin_password = st.text_input(
                    "Admin Password", type="password", key="admin_login_password"
                )
                admin_login_clicked = st.form_submit_button(
                    "Admin Login", use_container_width=True
                )

            if admin_login_clicked:
                configured_username = os.getenv("APTIVERSE_ADMIN_USERNAME", "")
                configured_password = os.getenv("APTIVERSE_ADMIN_PASSWORD", "")
                if not configured_username or not configured_password:
                    st.error(
                        "Admin login is not configured. Add APTIVERSE_ADMIN_USERNAME and APTIVERSE_ADMIN_PASSWORD to your .env file."
                    )
                elif (
                    secrets.compare_digest(admin_username.strip(), configured_username)
                    and secrets.compare_digest(admin_password, configured_password)
                ):
                    st.session_state.logged_in = True
                    st.session_state.auth_role = "admin"
                    st.session_state.user_id = None
                    st.session_state.username = "Administrator"
                    st.session_state.page = "Admin Student Search"
                    st.session_state.admin_search_results = []
                    st.session_state.admin_view_student_id = None
                    st.rerun()
                else:
                    st.error("Admin username or password is incorrect.")

        with register_tab:
            st.subheader("Create Your AptiVerse Student Account")
            st.write("Enter your student details to create your account.")
            with st.form("student_register_form"):
                new_name = st.text_input("Student Name", key="register_student_name")
                new_department = st.text_input("Department", key="register_department")
                new_usn = st.text_input("USN", key="register_usn")
                new_password = st.text_input(
                    "Create Password", type="password", key="register_password"
                )
                confirm_password = st.text_input(
                    "Confirm Password", type="password", key="confirm_password"
                )
                register_clicked = st.form_submit_button(
                    "Create Student Account", use_container_width=True
                )

            if register_clicked:
                if not all((new_name.strip(), new_department.strip(), new_usn.strip(), new_password, confirm_password)):
                    st.warning("Please fill in all fields.")
                elif new_password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    success, result = register_student(
                        new_usn,
                        new_password,
                        student_name=new_name,
                        department=new_department,
                        usn=new_usn,
                    )
                    if success:
                        st.success("Student account created successfully.")
                        st.info(
                            f"Your student ID is {result}. Sign in with your name, department, USN, and password."
                        )
                    else:
                        st.error(result)


# ==========================================
# DASHBOARD PAGE
# ==========================================

def dashboard_page():

    display_student_dashboard(
        st.session_state.user_id,
        st.session_state.username
    )


# ==========================================
# RESET QUIZ
# ==========================================

def reset_quiz():

    st.session_state.quiz_active = False
    st.session_state.quiz_topic = None
    st.session_state.quiz_difficulty = "Easy"
    st.session_state.quiz_question = None
    st.session_state.quiz_feedback = None

    st.session_state.easy_correct_streak = 0
    st.session_state.medium_correct_streak = 0
    st.session_state.consecutive_wrong = 0

    st.session_state.attempted_ids_by_difficulty = {
        "Easy": [],
        "Medium": [],
        "Hard": []
    }

    st.session_state.question_started_at = None
    st.session_state.last_answered_question = None
    st.session_state.last_tutor_response = None
    st.session_state.last_tutor_response_language = None


# ==========================================
# LOAD NEXT QUESTION
# ==========================================

def load_next_question():

    difficulty = st.session_state.quiz_difficulty

    attempted_ids = (
        st.session_state.attempted_ids_by_difficulty[difficulty]
    )

    question = get_question(
        st.session_state.quiz_topic,
        difficulty,
        attempted_ids
    )

    # Restart question pool when exhausted
    if question is None:

        st.session_state.attempted_ids_by_difficulty[
            difficulty
        ] = []

        question = get_question(
            st.session_state.quiz_topic,
            difficulty,
            []
        )

    st.session_state.quiz_question = question

    st.session_state.quiz_feedback = None
    st.session_state.last_tutor_response = None
    st.session_state.last_tutor_response_language = None

    if question is not None:

        st.session_state.question_started_at = time.time()

    else:

        st.session_state.question_started_at = None


# ==========================================
# DIFFICULTY PROGRESS DISPLAY
# ==========================================

def display_difficulty_progress():

    difficulty = st.session_state.quiz_difficulty

    st.subheader("📊 Difficulty Progress")

    if difficulty == "Easy":

        current = st.session_state.easy_correct_streak

        st.write("Easy → Medium")

        st.progress(current / 5)

        st.caption(
            f"{current}/5 consecutive correct answers "
            "needed to unlock Medium."
        )

    elif difficulty == "Medium":

        current = st.session_state.medium_correct_streak
        wrong = st.session_state.consecutive_wrong

        st.write("Medium → Hard")

        st.progress(current / 7)

        st.caption(
            f"{current}/7 consecutive correct answers "
            "needed to unlock Hard."
        )

        st.write(f"Incorrect-answer streak: {wrong}/2")

        st.caption(
            "Two consecutive incorrect answers "
            "will move you back to Easy."
        )

    else:

        wrong = st.session_state.consecutive_wrong

        st.write("Current Level: HARD")

        st.write(f"Incorrect-answer streak: {wrong}/2")

        st.caption(
            "Two consecutive incorrect answers "
            "will move you back to Medium."
        )


# ==========================================
# UPDATE DIFFICULTY
# ==========================================

def update_difficulty(correct, question_level):

    message = ""

    if question_level == "Easy":

        if correct:

            st.session_state.easy_correct_streak += 1

        else:

            st.session_state.easy_correct_streak = 0

        if st.session_state.easy_correct_streak >= 5:

            st.session_state.quiz_difficulty = "Medium"

            st.session_state.medium_correct_streak = 0
            st.session_state.consecutive_wrong = 0

            message = "🎉 Congratulations! You unlocked MEDIUM level!"

    elif question_level == "Medium":

        if correct:

            st.session_state.medium_correct_streak += 1
            st.session_state.consecutive_wrong = 0

        else:

            st.session_state.medium_correct_streak = 0
            st.session_state.consecutive_wrong += 1

        if st.session_state.consecutive_wrong >= 2:

            st.session_state.quiz_difficulty = "Easy"

            st.session_state.easy_correct_streak = 0
            st.session_state.medium_correct_streak = 0
            st.session_state.consecutive_wrong = 0

            message = "Keep practicing! Moving back to EASY level."

        elif st.session_state.medium_correct_streak >= 7:

            st.session_state.quiz_difficulty = "Hard"

            st.session_state.consecutive_wrong = 0

            message = "🔥 Amazing! You unlocked HARD level!"

    elif question_level == "Hard":

        if correct:

            st.session_state.consecutive_wrong = 0

        else:

            st.session_state.consecutive_wrong += 1

        if st.session_state.consecutive_wrong >= 2:

            st.session_state.quiz_difficulty = "Medium"

            st.session_state.medium_correct_streak = 0
            st.session_state.consecutive_wrong = 0

            message = "Moving back to MEDIUM level. Keep going!"

    return message


# ==========================================
# GAMIFICATION UPDATE
# ==========================================

def update_gamification(correct):

    result = award_xp(
        st.session_state.user_id,
        correct
    )

    new_achievements = []

    if result["total_xp"] >= 10:

        if unlock_achievement(
            st.session_state.user_id,
            "First Steps"
        ):
            new_achievements.append("First Steps")

    if result["best_streak"] >= 5:

        if unlock_achievement(
            st.session_state.user_id,
            "Consistency"
        ):
            new_achievements.append("Consistency")

    if result["total_xp"] >= 100:

        if unlock_achievement(
            st.session_state.user_id,
            "XP Collector"
        ):
            new_achievements.append("XP Collector")

    return result, new_achievements


# ==========================================
# PERFORMANCE RECOMMENDATION
# ==========================================

def get_ml_recommendation():

    user_id = st.session_state.user_id
    topic = st.session_state.quiz_topic

    performance = get_student_performance(
        user_id,
        topic
    )

    attempts = get_student_attempts(user_id)

    topic_attempts = [
        a for a in attempts
        if a["topic"].lower() == topic.lower()
    ]

    total = len(topic_attempts)

    correct_count = sum(
        a["correct"] for a in topic_attempts
    )

    mistakes = total - correct_count

    accuracy = performance["accuracy"] / 100
    avg_time = performance["average_time"]

    recommendation = get_adaptive_recommendation(
        skill_id=5948,
        previous_attempts=total,
        previous_accuracy=accuracy,
        previous_avg_time=avg_time,
        previous_mistakes=mistakes
    )

    return recommendation


# ==========================================
# SUBMIT ANSWER
# ==========================================

def submit_answer():

    question = st.session_state.quiz_question

    answer_key = f"answer_{question['id']}"

    student_answer = st.session_state.get(answer_key)

    if student_answer is None:

        st.warning("Please select an answer first.")
        return

    question_level = st.session_state.quiz_difficulty

    time_taken = (
        time.time() - st.session_state.question_started_at
    )

    correct = record_attempt(
        st.session_state.user_id,
        question,
        student_answer,
        time_taken
    )

    difficulty_message = update_difficulty(
        correct,
        question_level
    )

    game_result, new_achievements = update_gamification(
        correct
    )

    st.session_state.last_answered_question = question

    display_question = localize_question(question)
    st.session_state.quiz_feedback = {
        "correct": correct,
        "explanation": display_question["explanation"],
        "correct_answer": display_question.get("_display_answer", question["answer"]),
        "student_answer": student_answer,
        "time_taken": time_taken,
        "difficulty_message": difficulty_message,
        "game_result": game_result,
        "new_achievements": new_achievements,
        "question_level": question_level
    }

    # Get Random Forest recommendation
    try:

        recommendation = get_ml_recommendation()

        st.session_state.quiz_feedback[
            "recommendation"
        ] = recommendation

    except Exception as error:

        st.session_state.quiz_feedback[
            "recommendation_error"
        ] = str(error)

    st.rerun()


# ==========================================
# AI TUTOR PANEL
# ==========================================

SPEECH_LOCALES = {
    "English": "en-IN",
    "Tamil": "ta-IN",
    "Hindi": "hi-IN",
    "Kannada": "kn-IN",
}


def render_tutor_speech_button(text, language):
    """Render a local browser text-to-speech control for the tutor response."""
    locale = SPEECH_LOCALES.get(language, "en-IN")
    safe_text = json.dumps(text, ensure_ascii=False).replace("</", "<\\/")
    safe_locale = json.dumps(locale)
    safe_language = json.dumps(language)

    speech_html = f"""
    <!doctype html>
    <html><head><meta charset="utf-8">
      <style>
        body {{ margin:0; background:transparent; font-family:Arial,sans-serif; }}
        .control {{ display:flex; align-items:center; gap:10px; min-height:48px; }}
        button {{ border:1px solid #7766CF; border-radius:11px; padding:10px 15px;
          background:linear-gradient(135deg,#A78BFA,#C4B5FD); color:#17152F;
          font-size:13px; font-weight:750; cursor:pointer; }}
        button:hover {{ background:linear-gradient(135deg,#C4B5FD,#DDD6FE); }}
        #status {{ color:#AEB9D5; font-size:12px; }}
      </style>
    </head><body>
      <div class="control">
        <button id="speak" type="button">🔊 Read aloud</button>
        <span id="status" aria-live="polite"></span>
      </div>
      <script>
        const tutorText = {safe_text};
        const requestedLocale = {safe_locale};
        const languageName = {safe_language};
        const button = document.getElementById("speak");
        const status = document.getElementById("status");
        const synth = window.speechSynthesis;
        let voices = synth ? synth.getVoices() : [];
        if (synth) synth.addEventListener("voiceschanged", () => {{ voices = synth.getVoices(); }});

        button.addEventListener("click", () => {{
          if (!synth || typeof SpeechSynthesisUtterance === "undefined") {{
            status.textContent = "Speech is not supported by this browser.";
            return;
          }}
          if (synth.speaking) {{
            synth.cancel();
            button.textContent = "🔊 Read aloud";
            status.textContent = "Speech stopped.";
            return;
          }}
          voices = synth.getVoices();
          if (!voices.length) {{
            status.textContent = "Speech voices are still loading. Please press again.";
            return;
          }}
          const wanted = requestedLocale.toLowerCase();
          const base = wanted.split("-")[0];
          const voice = voices.find(v => v.lang.toLowerCase().replace("_", "-") === wanted)
            || voices.find(v => v.lang.toLowerCase().replace("_", "-").startsWith(base + "-"));
          if (!voice) {{
            status.textContent = "No " + languageName + " voice is installed on this device.";
            return;
          }}
          const spokenText = tutorText
            .replace(/```[\\s\\S]*?```/g, " ")
            .replace(/!?\\[([^\\]]*)\\]\\([^)]*\\)/g, "$1")
            .replace(/[#*_`>]/g, " ")
            .replace(/\\s+/g, " ").trim();
          const utterance = new SpeechSynthesisUtterance(spokenText);
          utterance.voice = voice;
          utterance.lang = voice.lang || requestedLocale;
          utterance.rate = 0.95;
          utterance.onstart = () => {{ button.textContent = "⏹ Stop speaking"; status.textContent = "Speaking in " + languageName + "…"; }};
          utterance.onend = () => {{ button.textContent = "🔊 Read aloud"; status.textContent = ""; }};
          utterance.onerror = () => {{ button.textContent = "🔊 Read aloud"; status.textContent = "Speech could not be played."; }};
          synth.cancel();
          synth.speak(utterance);
        }});
      </script>
    </body></html>
    """
    st.iframe(
        speech_html,
        height=58,
        alt="AI Tutor speech playback controls",
    )


def ai_tutor_panel(question, pre_submission=False):

    if question is None:
        st.info("No question is available for the AI Tutor.")
        return

    st.subheader("🤖 AptiVerse AI Tutor")

    # Before submission, only provide hints.
    if pre_submission:
        tutor_options = {
            "Give Me a Hint": "2"
        }
    else:
        tutor_options = {
            "Explain Simply": "1",
            "Give Me a Hint": "2",
            "Explain Correct Answer": "3",
            "Show Another Method": "4",
            "Generate Similar Question": "5"
        }

    suffix = "before" if pre_submission else "after"

    selected_option = st.selectbox(
        "How can I help you?",
        list(tutor_options.keys()),
        key=f"tutor_option_{suffix}"
    )

    selected_language = st.selectbox(
        "Response language",
        list(RESPONSE_LANGUAGES.keys()),
        index=list(RESPONSE_LANGUAGES.keys()).index(
            {"ಕನ್ನಡ": "Kannada", "हिन्दी": "Hindi"}.get(
                st.session_state.get("app_language"), "English"
            )
        ),
        key=f"tutor_language_{suffix}",
    )

    if st.button(
        "Ask AI Tutor",
        key=f"ask_tutor_{suffix}"
    ):

        choice = tutor_options[selected_option]

        # Never reveal the answer before submission.
        if pre_submission or choice == "2":
            answer = None
            explanation = None
        else:
            answer = question["answer"]
            explanation = question["explanation"]

        with st.spinner("AI Tutor is thinking..."):

            try:
                response = ask_ai_tutor(
                    choice,
                    question["question"],
                    question["options"],
                    answer,
                    explanation,
                    selected_language,
                )

                st.session_state.last_tutor_response = response
                st.session_state.last_tutor_response_language = selected_language

            except Exception as error:
                st.error(f"AI Tutor error: {error}")

    if st.session_state.last_tutor_response:
        response_language = (
            st.session_state.last_tutor_response_language or "English"
        )
        st.markdown(f"### AI Tutor Response · {response_language}")
        st.write(st.session_state.last_tutor_response)
        render_tutor_speech_button(
            st.session_state.last_tutor_response,
            response_language,
        )


# ==========================================
# ADAPTIVE QUIZ PAGE
# ==========================================

def adaptive_quiz_page():

    st.title("🧠 Adaptive Quiz")

    st.write(
        "Practice smarter with personalized difficulty progression."
    )

    st.divider()

    # --------------------------------------
    # TOPIC SELECTION
    # --------------------------------------

    # --------------------------------------
    # REDESIGNED QUIZ LANDING PAGE
    # --------------------------------------

    if not st.session_state.quiz_active:

        st.markdown("""
        <div style="
            padding: 28px;
            border-radius: 18px;
            background: linear-gradient(120deg, #1D2850, #29204C);
            border: 1px solid #44416E;
            margin-bottom: 25px;
        ">
            <div style="color:#B7A9FF; font-size:13px;
                        font-weight:700; letter-spacing:2px;">
                YOUR LEARNING JOURNEY
            </div>
            <h1 style="margin:10px 0 5px 0; font-size:32px;">
                Ready to challenge yourself?
            </h1>
            <p style="color:#C5CBE0; margin:0;">
                Practice smarter. Improve your accuracy.
                Unlock your potential with adaptive learning.
            </p>
        </div>
        """, unsafe_allow_html=True)

        # Gamification statistics
        game_profile = get_gamification_profile(
            st.session_state.user_id
        )

        st.markdown("### 🏆 Your Progress")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total XP",
            game_profile["xp"]
        )

        col2.metric(
            "Current Level",
            f"Level {game_profile['level']}"
        )

        col3.metric(
            "Current Streak",
            f"🔥 {game_profile['current_streak']}"
        )

        st.markdown("<br>", unsafe_allow_html=True)

        # Topic selection card
        with st.container(border=True):

            st.markdown("### 📚 Choose Your Topic")

            st.caption(
                "Select an aptitude topic to begin your personalized practice session."
            )

            topics = [
                "Probability",
                "Percentages",
                "Time and Work",
                "Logical Reasoning",
                "Verbal Ability",
                "Data Interpretation",
                "Technical Aptitude",
            ]

            topic_descriptions = {
                "Probability": "Master chance, outcomes and probability problems.",
                "Percentages": "Practice percentage calculations and applications.",
                "Time and Work": "Improve your speed with work and efficiency problems.",
                "Logical Reasoning": "Develop analytical and logical thinking.",
                "Verbal Ability": "Build vocabulary with synonyms, grammar and reading comprehension.",
                "Data Interpretation": "Learn to analyze charts, tables and numerical data.",
                "Technical Aptitude": "Practice OOP, programming, data structures, databases, operating systems and computer networks.",
            }

            selected_topic = st.selectbox(
                "Select your topic",
                topics,
                key="landing_topic"
            )

            st.info(topic_descriptions[selected_topic])

            st.divider()

            left, right = st.columns([1, 1])

            with left:

                st.markdown("**🎯 Adaptive Difficulty**")

                st.caption(
                    "Start with Easy questions and progress "
                    "to Medium and Hard based on your performance."
                )

            with right:

                st.markdown("**🤖 AI-Powered Learning**")

                st.caption(
                    "Get hints from your AI Tutor whenever "
                    "you need help."
                )

            if st.button(
                "🚀 Start My Learning Session",
                use_container_width=True,
                key="start_learning_session"
            ):

                reset_quiz()

                st.session_state.quiz_active = True
                st.session_state.quiz_topic = selected_topic

                load_next_question()

                st.rerun()

        st.caption(
            "💡 Tip: Try to answer consistently to unlock higher difficulty levels."
        )

        return

    # --------------------------------------
    # QUIZ HEADER
    # --------------------------------------

    st.subheader(
        f"📚 Topic: {st.session_state.quiz_topic}"
    )

    difficulty = st.session_state.quiz_difficulty

    if difficulty == "Easy":

        st.success("Current Difficulty: EASY")

    elif difficulty == "Medium":

        st.warning("Current Difficulty: MEDIUM")

    else:

        st.error("Current Difficulty: HARD")

    display_difficulty_progress()

    st.divider()

    question = st.session_state.quiz_question

    if question is None:

        st.warning(
            "No questions are available for this topic and difficulty."
        )

        if st.button("Choose Another Topic"):

            reset_quiz()
            st.rerun()

        return

    # --------------------------------------
    # DISPLAY QUESTION
    # --------------------------------------

    # --------------------------------------
# PREMIUM QUESTION CARD
# --------------------------------------

    with st.container(border=True):

        st.markdown(
            '<div class="card-label">YOUR CHALLENGE</div>',
            unsafe_allow_html=True
        )

        display_question = localize_question(question)
        if question.get("subtopic"):
            st.caption(f"{display_question.get('topic', question['topic'])} \u00b7 {display_question.get('subtopic', question['subtopic'])}")

        st.markdown("### 🧩 Solve this question")

        st.markdown(
            f'<div class="question-text">{display_question["question"]}</div>',
            unsafe_allow_html=True
        )

        st.divider()

        answer_key = f"answer_{question['id']}"

        st.radio(
            "Choose your answer",
            question["options"],
            index=None,
            key=answer_key,
            format_func=lambda choice: display_question.get("_option_labels", {}).get(choice, tr(choice)),
        )

    # --------------------------------------
    # SUBMIT ANSWER
    # --------------------------------------

    if st.session_state.quiz_feedback is None:

        with st.container(border=True):

            st.markdown(
                '<div class="card-label">NEED SOME HELP?</div>',
                unsafe_allow_html=True
            )

            with st.expander("🤖 Ask AptiVerse AI Tutor for a Hint"):

                ai_tutor_panel(
                    question,
                    pre_submission=True
                )

            st.write("")

            if st.button(
                "🚀 Submit My Answer",
                use_container_width=True
            ):

                submit_answer()

    # --------------------------------------
    # FEEDBACK
    # --------------------------------------

    feedback = st.session_state.quiz_feedback

    if feedback is not None:

        st.divider()

        if feedback["correct"]:

            st.success("🎉 Correct Answer!")

        else:

            st.error("❌ Incorrect Answer")

            st.write(
                f"**Correct answer:** {feedback['correct_answer']}"
            )

        st.write("### Explanation")

        st.info(feedback["explanation"])

        st.caption(
            f"Time taken: {feedback['time_taken']:.2f} seconds"
        )

        if feedback["difficulty_message"]:

            st.success(
                feedback["difficulty_message"]
            )

        # ----------------------------------
        # XP AND GAMIFICATION
        # ----------------------------------

        game = feedback["game_result"]

        st.subheader("🏆 Your Rewards")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "XP Earned",
            f"+{game['xp_earned']}"
        )

        col2.metric(
            "Total XP",
            game["total_xp"]
        )

        col3.metric(
            "Level",
            game["level"]
        )

        st.write(
            f"🔥 Current Streak: {game['current_streak']}"
        )

        st.write(
            f"🏅 Best Streak: {game['best_streak']}"
        )

        for badge in feedback["new_achievements"]:

            st.success(
                f"🏆 New Achievement Unlocked: {badge}"
            )

        # ----------------------------------
        # ML RECOMMENDATION
        # ----------------------------------

        if "recommendation" in feedback:

            recommendation = feedback["recommendation"]

            st.subheader(
                "🤖 Random Forest Performance Prediction"
            )

            st.write(
                "Predicted result:",
                recommendation["prediction"]
            )

            st.write(
                "Correct probability:",
                f"{recommendation['correct_probability']}%"
            )

            st.write(
                "Suggested difficulty:",
                recommendation["recommended_difficulty"]
            )

            st.caption(
                "This is an informational recommendation. "
                "Your actual difficulty is controlled by "
                "the streak-based progression system."
            )

        elif "recommendation_error" in feedback:

            st.warning(
                "ML recommendation unavailable for this attempt."
            )

        # ----------------------------------
        # AI TUTOR
        # ----------------------------------

        with st.expander("🤖 Need help? Ask AI Tutor"):

            ai_tutor_panel(
                feedback_question()
            )

        # ----------------------------------
        # NEXT QUESTION
        # ----------------------------------

        st.divider()

        if st.button(
            "Next Question ➜",
            use_container_width=True
        ):

            load_next_question()
            st.rerun()

        if st.button("End Quiz"):

            reset_quiz()
            st.session_state.page = "Dashboard"
            st.rerun()


# ==========================================
# LAST QUESTION HELPER
# ==========================================

def feedback_question():

    return st.session_state.last_answered_question


# ==========================================
# AI TUTOR PAGE
# ==========================================

def ai_tutor_page():

    st.title("🤖 AptiVerse AI Tutor")

    st.write(
        "Get personalized explanations, hints and alternative solutions."
    )

    question = st.session_state.last_answered_question

    if question is None:

        st.info(
            "Complete a quiz question first. "
            "You can then use the AI Tutor here."
        )

    else:

        st.write("**Last answered question:**")

        st.info(question["question"])

        ai_tutor_panel(question)


# ==========================================
# LEADERBOARD PAGE
# ==========================================

def leaderboard_page():

    st.title("🏆 AptiVerse Leaderboard")

    leaderboard = get_leaderboard()

    if not leaderboard:

        st.info("No students registered yet.")

        return

    for student in leaderboard:

        st.write(
            f"**#{student['rank']} — {student['username']}**"
            f" | XP: {student['xp']}"
            f" | Level: {student['level']}"
            f" | Best Streak: {student['best_streak']}"
        )

        st.divider()

def profile_page(user_id, admin_view=False):

    st.title("Student Profile" if admin_view else "My Profile")
    st.write("AptiVerse student profile" if admin_view else "Your AptiVerse learning profile")

    # Fetch student details
    profile = get_student_profile(user_id)

    if profile is None:
        st.error("Student profile not found.")
        return

    # Fetch gamification details
    gamification = get_gamification_profile(user_id)
    active_theme = get_active_profile_theme(user_id)
    coin_balance = get_arena_coin_balance(user_id)

    theme_id = active_theme["id"] if active_theme else "default"
    theme_label = active_theme["name"] if active_theme else "AptiVerse Default"
    theme_palettes = {
        "theme_aurora": {
            "background": "linear-gradient(125deg, #0B3B3A 0%, #12495A 48%, #252C59 100%)",
            "accent": "#8CF5D2", "border": "rgba(140, 245, 210, 0.58)",
            "glow": "rgba(76, 230, 190, 0.25)",
        },
        "theme_nebula": {
            "background": "linear-gradient(125deg, #251B4B 0%, #452E70 48%, #18284F 100%)",
            "accent": "#D7BCFF", "border": "rgba(215, 188, 255, 0.58)",
            "glow": "rgba(166, 113, 255, 0.28)",
        },
        "theme_solar": {
            "background": "linear-gradient(125deg, #4A251C 0%, #754126 48%, #34213B 100%)",
            "accent": "#FFD38A", "border": "rgba(255, 190, 112, 0.58)",
            "glow": "rgba(255, 145, 68, 0.24)",
        },
        "theme_ocean": {
            "background": "linear-gradient(125deg, #0B3443 0%, #10546A 48%, #1A3157 100%)",
            "accent": "#8CE7E0", "border": "rgba(107, 221, 218, 0.55)",
            "glow": "rgba(61, 190, 209, 0.24)",
        },
        "theme_sakura": {
            "background": "linear-gradient(125deg, #48253F 0%, #713A62 48%, #35274E 100%)",
            "accent": "#FFC1D6", "border": "rgba(255, 177, 209, 0.56)",
            "glow": "rgba(232, 118, 180, 0.23)",
        },
        "theme_ember": {
            "background": "linear-gradient(125deg, #431D2A 0%, #702D35 48%, #452334 100%)",
            "accent": "#FFB29C", "border": "rgba(255, 157, 136, 0.56)",
            "glow": "rgba(255, 100, 88, 0.23)",
        },
        "default": {
            "background": "linear-gradient(125deg, #18223B 0%, #121B30 100%)",
            "accent": "#A995FF", "border": "rgba(169, 149, 255, 0.45)",
            "glow": "rgba(116, 87, 245, 0.16)",
        },
    }
    palette = theme_palettes.get(theme_id, theme_palettes["default"])
    safe_username = escape(profile["student_name"])
    st.markdown(f"""
    <style>
      .aptiverse-profile-hero {{
        background: {palette['background']};
        border: 1px solid {palette['border']};
        border-radius: 22px;
        padding: 26px 30px;
        margin: 8px 0 24px;
        box-shadow: 0 12px 32px {palette['glow']};
      }}
      .aptiverse-profile-hero .theme-label {{
        color: {palette['accent']}; font-size: 12px; font-weight: 800;
        letter-spacing: 2px; text-transform: uppercase;
      }}
      .aptiverse-profile-hero h2 {{ color: #FFFFFF; margin: 8px 0 22px; }}
      .aptiverse-profile-stats {{ display: flex; flex-wrap: wrap; gap: 12px; }}
      .aptiverse-profile-stat {{
        background: rgba(8, 13, 29, 0.34); border: 1px solid rgba(255,255,255,0.12);
        border-radius: 14px; padding: 12px 16px; min-width: 118px;
      }}
      .aptiverse-profile-stat span {{ display:block; color:#D0D5E6; font-size:12px; }}
      .aptiverse-profile-stat strong {{ display:block; color:#FFFFFF; font-size:21px; margin-top:3px; }}
    </style>
    <div class="aptiverse-profile-hero">
      <div class="theme-label">{escape(theme_label)} · Student Profile</div>
      <h2>{safe_username}</h2>
      <div class="aptiverse-profile-stats">
        <div class="aptiverse-profile-stat"><span>Level</span><strong>{gamification['level']}</strong></div>
        <div class="aptiverse-profile-stat"><span>Total XP</span><strong>{gamification['xp']}</strong></div>
        <div class="aptiverse-profile-stat"><span>AptiCoins</span><strong>{coin_balance}</strong></div>
        <div class="aptiverse-profile-stat"><span>Learning streak</span><strong>{gamification['current_streak']} days</strong></div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Fetch achievements
    achievements = get_achievements(user_id)

    # Fetch learning history
    attempts = get_student_attempts(user_id)
    placement_attempts = {
        test_number: get_latest_placement_attempt(user_id, test_number=test_number)
        for test_number in (1, 2)
    }

    # -------------------------------
    # STUDENT INFORMATION
    # -------------------------------

    st.subheader("Student Information")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Student Name:**", profile["student_name"])
        st.write("**Department:**", profile["department"] or "Not provided")
        st.write("**USN:**", profile["usn"])
        st.write("**Student ID:**", profile["id"])

    with col2:
        st.write("**Joined On:**", profile["created_at"])

    st.divider()

    # -------------------------------
    # GAMIFICATION PROFILE
    # -------------------------------

    st.subheader("🏆 Gamification Profile")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total XP", gamification["xp"])
    col2.metric("Level", gamification["level"])
    col3.metric("Current Streak", gamification["current_streak"])
    col4.metric("Best Streak", gamification["best_streak"])

    st.subheader("Placement Test Results")
    test_result_cols = st.columns(2)
    for test_number, result_column in zip((1, 2), test_result_cols):
        with result_column:
            result = placement_attempts[test_number]
            st.markdown(f"**Placement Test {test_number}**")
            if result:
                total = max(result["total_questions"], 1)
                score = result["score"] or 0
                result_column.metric("Score", f"{score}/{result['total_questions']}")
                result_column.metric("Accuracy", f"{score / total * 100:.1f}%")
                submitted_at = result.get("submitted_at")
                if submitted_at:
                    try:
                        submitted_label = datetime.fromtimestamp(
                            float(submitted_at)
                        ).strftime("%d %b %Y, %I:%M %p")
                    except (TypeError, ValueError, OSError):
                        submitted_label = str(submitted_at)
                else:
                    submitted_label = "—"
                result_column.caption(f"Submitted: {submitted_label}")
            else:
                st.info("Not attempted yet.")

    st.divider()

    # -------------------------------
    # ACHIEVEMENTS
    # -------------------------------

    st.subheader("🎖️ My Achievements")

    if achievements:
        for achievement in achievements:
            st.success(f"🏅 {achievement['badge']}")
    else:
        st.info("No achievements unlocked yet. Keep practicing!")

    st.divider()

    # -------------------------------
    # LEARNING HISTORY
    # -------------------------------

    st.subheader("📊 Learning Summary")

    if not attempts:
        st.info("You haven't attempted any questions yet.")
        return

    total_attempts = len(attempts)
    total_correct = sum(int(a["correct"]) for a in attempts)
    total_incorrect = total_attempts - total_correct

    accuracy = (total_correct / total_attempts) * 100

    col1, col2, col3 = st.columns(3)

    col1.metric("Questions Attempted", total_attempts)
    col2.metric("Correct Answers", total_correct)
    col3.metric("Overall Accuracy", f"{accuracy:.1f}%")

    st.write("**Incorrect Answers:**", total_incorrect)

    # -------------------------------
    # TOPIC-WISE PERFORMANCE
    # -------------------------------

    st.subheader("📚 Topic-wise Performance")

    topic_data = {}

    for attempt in attempts:
        topic = attempt["topic"]

        if topic not in topic_data:
            topic_data[topic] = {
                "total": 0,
                "correct": 0,
                "time": 0
            }

        topic_data[topic]["total"] += 1
        topic_data[topic]["correct"] += int(attempt["correct"])
        topic_data[topic]["time"] += float(attempt["time_taken"] or 0)

    for topic, data in topic_data.items():

        topic_accuracy = (
            data["correct"] / data["total"]
        ) * 100

        average_time = data["time"] / data["total"]

        st.markdown(f"**{topic}**")

        col1, col2, col3 = st.columns(3)

        col1.metric("Attempts", data["total"])
        col2.metric("Accuracy", f"{topic_accuracy:.1f}%")
        col3.metric("Avg. Time", f"{average_time:.1f} sec")

        st.progress(topic_accuracy / 100)

        st.write("")

        st.divider()

    # ==================================
    # QUESTION HISTORY
    # ==================================

    
    st.subheader("📝 Question History")

    st.write("Review your previous quiz attempts.")

    recent_attempts = attempts[::-1]
    question_lookup = {
        str(question["id"]): question
        for question in load_questions()
    }

    for index, attempt in enumerate(recent_attempts):

        source_question = question_lookup.get(str(attempt["question_id"]))
        display_question = (
            localize_question(source_question) if source_question else None
        )
        display_topic = (
            display_question.get("topic", attempt["topic"])
            if display_question else attempt["topic"]
        )
        display_difficulty = (
            display_question.get("difficulty", attempt["difficulty"])
            if display_question else attempt["difficulty"]
        )

        status = "✅ Correct" if attempt["correct"] else "❌ Incorrect"

        with st.expander(
            f"Attempt {index + 1} | {display_topic} | {status}"
        ):

            # Question details
            st.markdown("### Question")

            question_text = (
                display_question.get("question")
                if display_question else attempt.get("question_text")
            )

            if question_text:
                st.write(question_text)
            else:
                st.info(
                    "Question details weren't saved for this older attempt."
                )

            # Display options
            options = attempt.get("options", [])
            option_labels = (
                display_question.get("_option_labels", {})
                if display_question else {}
            )

            if options:

                st.markdown("**Answer Options:**")

                if isinstance(options, dict):

                    for key, value in options.items():
                        st.write(f"**{key}.** {option_labels.get(value, value)}")

                elif isinstance(options, list):

                    for option_index, option in enumerate(options):

                        st.write(
                            f"**{option_index + 1}.** {option_labels.get(option, option)}"
                        )

                else:
                    st.write(options)

            st.divider()

            # Student's answer and correct answer
            col1, col2 = st.columns(2)

            with col1:

                st.markdown("**Your Answer**")

                st.write(
                    option_labels.get(
                        attempt.get("student_answer"),
                        attempt.get("student_answer") or "Not available",
                    )
                )

                st.markdown("**Correct Answer**")

                st.write(
                    (
                        display_question.get("_display_answer")
                        if display_question else None
                    ) or attempt.get("correct_answer") or "Not available"
                )

            with col2:

                st.markdown("**Result**")
                st.write(status)

                st.markdown("**Difficulty**")
                st.write(display_difficulty)

                st.markdown("**Time Taken**")

                st.write(
                    f"{float(attempt['time_taken'] or 0):.2f} seconds"
                )

            # Explanation
            st.divider()

            st.markdown("### Explanation")

            explanation = (
                display_question.get("explanation")
                if display_question else attempt.get("explanation")
            )

            if explanation:
                st.info(explanation)
            else:
                st.write("Explanation not available.")

            # Attempt date
            st.caption(
                f"Attempted on: {attempt['created_at']}"
            )


def admin_page():
    with st.sidebar:
        st.markdown("### AptiVerse Admin")
        st.selectbox(
            tr("Language"),
            list(LANGUAGES),
            key="app_language",
            on_change=sync_tutor_response_language,
        )
        st.caption("Search student records by department or USN.")
        if st.button("Sign out", use_container_width=True, key="admin_sign_out"):
            st.session_state.logged_in = False
            st.session_state.auth_role = None
            st.session_state.user_id = None
            st.session_state.username = None
            st.session_state.page = "Login"
            st.session_state.admin_search_results = []
            st.session_state.admin_view_student_id = None
            st.rerun()

    st.title("Admin Student Search")
    st.write("Search by a full or partial department name or USN.")
    with st.form("admin_student_search_form"):
        search_term = st.text_input("Department or USN", key="admin_student_search_term")
        search_clicked = st.form_submit_button("Search Students", type="primary")

    if search_clicked:
        st.session_state.pop("admin_selected_student", None)
        if not search_term.strip():
            st.session_state.admin_search_results = []
            st.session_state.admin_view_student_id = None
            st.warning("Enter a department name or USN to search.")
        else:
            st.session_state.admin_search_results = search_students(search_term)
            st.session_state.admin_view_student_id = None

    results = st.session_state.get("admin_search_results", [])
    if search_clicked and search_term.strip() and not results:
        st.info("No students matched that department or USN.")

    if results:
        st.caption(f"{len(results)} matching student record(s). Select a student to open the complete profile.")
        st.dataframe(
            [
                {
                    "Student Name": row["student_name"],
                    "Department": row["department"],
                    "USN": row["usn"],
                }
                for row in results
            ],
            hide_index=True,
            use_container_width=True,
        )
        selected = st.selectbox(
            "Select student",
            results,
            format_func=lambda row: f"{row['student_name']} | {row['department']} | {row['usn']}",
            key="admin_selected_student",
        )
        if st.button("View Complete Profile", type="primary", use_container_width=True):
            st.session_state.admin_view_student_id = selected["id"]

    selected_student_id = st.session_state.get("admin_view_student_id")
    if selected_student_id is not None:
        st.divider()
        if st.button("Clear selected profile", key="admin_clear_student_profile"):
            st.session_state.admin_view_student_id = None
            st.rerun()
        profile_page(selected_student_id, admin_view=True)


# ==========================================
# MAIN APPLICATION
# ==========================================

if not st.session_state.logged_in:

    login_page()

elif st.session_state.get("auth_role") == "admin":

    admin_page()

else:

    with st.sidebar:

        st.selectbox(
            tr("Language"),
            list(LANGUAGES),
            key="app_language",
            on_change=sync_tutor_response_language,
        )

        sidebar_profile = get_gamification_profile(st.session_state.user_id)
        sidebar_username = escape(str(st.session_state.username or "Student"))
        sidebar_initial = escape(str(st.session_state.username or "A")[:1].upper())

        st.markdown("""
        <div class="sidebar-brand">
          <div class="sidebar-brand-name">AptiVerse<span style="color:#A995FF">.</span></div>
          <div class="sidebar-brand-tag">SMARTER LEARNING</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown(f"""
        <div class="sidebar-user">
          <div class="sidebar-avatar">{sidebar_initial}</div>
          <div>
            <div class="sidebar-user-name">{sidebar_username}</div>
            <div class="sidebar-user-meta">Level {sidebar_profile['level']} · {sidebar_profile['xp']} XP</div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        pages = [
            "Dashboard",
            "AptiVerse Arena",
            "Company-Wise Preparation",
            "Adaptive Quiz",
            "Placement Test",
            "AI Tutor",
            "Leaderboard",
            "My Profile"
        ]

        page_icons = {
            "Dashboard": "⌂",
            "AptiVerse Arena": "✦",
            "Adaptive Quiz": "▣",
            "Placement Test": "◷",
            "AI Tutor": "◉",
            "Leaderboard": "♛",
            "My Profile": "○",
        }

        page_icons["Company-Wise Preparation"] = "🏢"

        with st.container(key="page_nav"):
            selected_page = st.radio(
                tr("YOUR SPACE"),
                pages,
                index=pages.index(st.session_state.page)
                if st.session_state.page in pages else 0,
                format_func=lambda page: f"{page_icons[page]}   {tr(page)}",
                key="nav_selection",
            )

        st.session_state.page = selected_page

        st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

        if st.button(
            "↪  Sign out",
            use_container_width=True
        ):

            reset_quiz()

            st.session_state.logged_in = False
            st.session_state.auth_role = None
            st.session_state.user_id = None
            st.session_state.username = None
            st.session_state.page = "Login"

            st.rerun()

    if st.session_state.page == "Dashboard":

        dashboard_page()

    elif st.session_state.page == "Adaptive Quiz":

        adaptive_quiz_page()

    elif st.session_state.page == "Placement Test":

        display_placement_test(st.session_state.user_id)

    elif st.session_state.page == "AptiVerse Arena":

        display_arena(
            st.session_state.user_id,
            st.session_state.username
        )

    elif st.session_state.page == "Company-Wise Preparation":

        display_company_preparation(st.session_state.user_id)

    elif st.session_state.page == "AI Tutor":

        ai_tutor_page()

    elif st.session_state.page == "Leaderboard":

        leaderboard_page()

    elif st.session_state.page == "My Profile":
    
            profile_page(st.session_state.user_id)
