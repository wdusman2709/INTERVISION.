
import html
import json
import random
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from modules.scorer import score_answer
from modules.accounts import (initialize_accounts, create_user, authenticate, get_user,
    create_organization, join_organization, list_user_organizations,
    organization_members, save_custom_rubric, list_custom_rubrics,
    save_organization_assessment, list_organization_assessments)
from modules.evaluation_repository import initialize_evaluation_storage, save_evaluation, list_evaluations
from modules.universal_evaluator import evaluate_submission
from modules.reports import evaluation_pdf
from modules.rubrics import RUBRICS
from modules.evaluator import evaluate_answer
from modules.hardening.security import authenticate_with_throttle, enforce_session
from modules.hardening.ai_controls import evaluate_for_user
from modules.hardening.org_access import (list_org_members, list_org_rubrics, list_org_assessments,
    list_org_evaluations, save_org_rubric, save_org_assessment)
from modules.database import (
    initialize_database,
    create_candidate,
    create_interview,
    save_answer,
    update_interview_summary,
)
# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="INTERVISION | AI Interview Simulator",
    page_icon="🎤",
    layout="wide",
    initial_sidebar_state="expanded",
)

from config.settings import DATABASE_PATH
from database.seed import initialize_all
from modules.audit import record_event
from components.theme import load_theme
from components.sidebar import render_sidebar
from components.header import render_header
from components.footer import render_footer

initialize_all(DATABASE_PATH)   # legacy tables + accounts + evaluations + audit + assessments + SQL migrations
load_theme()                    # one dark theme for login and every page

# Persistent authentication: browser cookie contains a random bearer token; only its
# SHA-256 hash is stored in SQLite. The database remains the source of truth.
import extra_streamlit_components as stx
from datetime import datetime, timedelta
from modules.persistent_sessions import (
    COOKIE_NAME, issue_session, resolve_session, revoke_session, initialize_sessions
)
initialize_sessions(DATABASE_PATH)
cookie_manager = stx.CookieManager(key="intervision_cookie_manager")
browser_token = cookie_manager.get(COOKIE_NAME)

if not st.session_state.get("user") and browser_token:
    restored_user = resolve_session(DATABASE_PATH, browser_token, get_user)
    if restored_user:
        st.session_state.user = restored_user
        st.session_state.page = st.session_state.get("page", "home")

if not st.session_state.get("user"):
    st.markdown("""
    <div class="iv-auth-shell">
      <div class="iv-auth-brand"><div class="iv-auth-mark">◈</div>
        <div><div class="iv-auth-word">INTERVISION</div><div class="iv-auth-sub">INTELLIGENCE PLATFORM</div></div>
      </div>
      <div class="iv-auth-heading">Think clearly. Perform confidently.</div>
      <div class="iv-auth-description">Your workspace for AI-powered evaluation, skill development and performance intelligence.</div>
    </div>
    """, unsafe_allow_html=True)
    if st.session_state.get("_auth_notice"):
        st.warning(st.session_state.pop("_auth_notice"))
    login_tab, register_tab = st.tabs(["Sign in", "Create account"])
    with login_tab:
        with st.form("login_form", clear_on_submit=False):
            login_email = st.text_input("Email address", key="login_email", placeholder="you@example.com")
            login_password = st.text_input("Password", type="password", key="login_password", placeholder="Enter your password")
            login_submit = st.form_submit_button("Sign in", use_container_width=True, type="primary")
        if login_submit:
            user, login_error = authenticate_with_throttle(DATABASE_PATH, login_email, login_password, authenticate)
            if user:
                record_event(DATABASE_PATH, user["id"], "login", "Signed in")
                token = issue_session(DATABASE_PATH, user["id"])
                cookie_manager.set(COOKIE_NAME, token, expires_at=datetime.now() + timedelta(days=14))
                st.session_state.user = user
                st.session_state.page = "home"
                st.rerun()
            else:
                record_event(DATABASE_PATH, None, "login_failed", "Failed sign-in attempt")
                st.error(login_error or "Email or password is incorrect.")
    with register_tab:
        with st.form("register_form", clear_on_submit=True):
            reg_name = st.text_input("Your name", key="reg_name", placeholder="Your full name")
            reg_email = st.text_input("Email address", key="reg_email", placeholder="you@example.com")
            reg_password = st.text_input("Password (at least 10 characters)", type="password", key="reg_password")
            reg_confirm = st.text_input("Confirm password", type="password", key="reg_confirm")
            reg_submit = st.form_submit_button("Create account", use_container_width=True, type="primary")
        if reg_submit:
            if reg_password != reg_confirm:
                st.error("Passwords do not match.")
            else:
                try:
                    new_id = create_user(DATABASE_PATH, reg_email, reg_name, reg_password)
                    record_event(DATABASE_PATH, new_id, "register", "Account created")
                    st.success("Account created. Your details have been cleared; sign in to continue.")
                except ValueError as exc:
                    st.error(str(exc))
    st.stop()

current_user = get_user(DATABASE_PATH, st.session_state.user.get("id")) if st.session_state.get("user") else None
if not current_user and browser_token:
    current_user = resolve_session(DATABASE_PATH, browser_token, get_user)
if not current_user:
    st.session_state.pop("user", None)
    st.stop()
st.session_state.user = current_user

# Redirect bookmarks/session state for removed user-facing modules.
if st.session_state.get("page") in {"assessments", "interview_studio", "integrations"}:
    st.session_state.page = "home"

# ============================================================
# SESSION STATE
# ============================================================

if "page" not in st.session_state:
    st.session_state.page = "home"


def reset_interview():
    """Clear interview-specific state for a fresh interview."""
    keys_to_clear = [
        "interview_questions",
        "current_question",
        "answers",
        "evaluated_answers",
        "difficulty",
        "interview_type",
        "number_of_questions",
    ]

    for key in keys_to_clear:
        st.session_state.pop(key, None)


def go_to(page):
    st.session_state.page = page
    st.rerun()

render_sidebar(st.session_state.page, current_user)

render_header(current_user, DATABASE_PATH, st.session_state.page)

# ============================================================
# REUSABLE DISPLAY HELPERS
# ============================================================

def show_page_header(eyebrow, title, description):
    st.markdown(
        f"""
        <div style="margin-bottom: 24px;">
            <div class="section-label">{html.escape(str(eyebrow))}</div>
            <h1 style="margin-bottom: 8px;">{html.escape(str(title))}</h1>
            <p style="color: var(--iv-muted); margin-top: 0;">
                {html.escape(str(description))}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def safe_score(value):
    """Convert a canonical 0-100 score to the UI's legacy 0-10 scale."""
    try:
        numeric = float(value)
        if not 0 <= numeric <= 100:
            return 0.0
        return numeric / 10.0
    except (TypeError, ValueError):
        return 0.0


def canonical_score(value):
    """Validate and return a canonical score on a 0-100 scale."""
    try:
        numeric = float(value)
        return max(0.0, min(100.0, numeric))
    except (TypeError, ValueError):
        return 0.0


# ============================================================
# HOME PAGE
# ============================================================

if st.session_state.page == "home":
    from views.dashboard import render as render_dashboard
    render_dashboard(current_user)

elif st.session_state.page == "profile":

    show_page_header(
        "STEP 01 · YOUR PROFILE",
        "Candidate Profile",
        "Tell us a little about yourself to personalize your interview.",
    )

    with st.container(border=True):
        st.markdown("### 👤 Personal Information")

        name = st.text_input(
            "Full Name",
            value=st.session_state.get("name", ""),
            placeholder="Enter your full name",
        )

        education = st.text_input(
            "Education",
            value=st.session_state.get("education", ""),
            placeholder="Example: B.E. Artificial Intelligence and Machine Learning",
        )

        col1, col2 = st.columns(2)

        with col1:
            skills = st.text_input(
                "Skills",
                value=st.session_state.get("skills", ""),
                placeholder="Python, SQL, Machine Learning",
            )

        with col2:
            job_roles = [
                "AI/ML Intern",
                "Python Developer",
                "Data Analyst",
                "Software Developer",
            ]

            saved_role = st.session_state.get(
                "job_role",
                "AI/ML Intern",
            )

            role_index = (
                job_roles.index(saved_role)
                if saved_role in job_roles
                else 0
            )

            job_role = st.selectbox(
                "Target Job Role",
                job_roles,
                index=role_index,
            )

        experience = st.text_area(
            "Projects and Experience",
            value=st.session_state.get("experience", ""),
            placeholder=(
                "Describe your projects, internships, "
                "experience, or relevant accomplishments."
            ),
            height=120,
        )

    st.write("")

    col_back, col_continue = st.columns(2)

    with col_back:
        if st.button("← Back to Home", use_container_width=True):
            go_to("home")

    with col_continue:
        if st.button("Continue to Setup →", use_container_width=True):
            if not name.strip():
                st.warning("Please enter your name.")
            elif not education.strip():
                st.warning("Please enter your education.")
            else:
                candidate_id = create_candidate(
                    name=name.strip(),
                    education=education.strip(),
                    skills=skills.strip(),
                    experience=experience.strip(),
                    job_role=job_role,
                    owner_id=current_user["id"],
                )

                st.session_state.name = name.strip()
                st.session_state.education = education.strip()
                st.session_state.skills = skills.strip()
                st.session_state.experience = experience.strip()
                st.session_state.job_role = job_role
                st.session_state.candidate_id = candidate_id

                go_to("setup")


# ============================================================
# INTERVIEW SETUP PAGE
# ============================================================

elif st.session_state.page == "setup":

    show_page_header(
        "STEP 02 · CONFIGURATION",
        "Interview Setup",
        "Choose the interview settings that suit your preparation goals.",
    )

    with st.container(border=True):
        st.markdown("### ⚙️ Customize Your Session")

        difficulty_options = ["Easy", "Medium", "Hard"]
        type_options = ["HR", "Technical", "Mixed"]
        question_options = [5, 10]

        difficulty = st.selectbox(
            "Difficulty Level",
            difficulty_options,
            index=(
                difficulty_options.index(st.session_state.difficulty)
                if st.session_state.get("difficulty")
                in difficulty_options
                else 1
            ),
        )

        interview_type = st.selectbox(
            "Interview Type",
            type_options,
            index=(
                type_options.index(st.session_state.interview_type)
                if st.session_state.get("interview_type")
                in type_options
                else 2
            ),
        )

        number_of_questions = st.selectbox(
            "Number of Questions",
            question_options,
            index=(
                question_options.index(
                    st.session_state.number_of_questions
                )
                if st.session_state.get("number_of_questions")
                in question_options
                else 0
            ),
        )

        st.info(
            "Your answers will be evaluated by the configured AI "
            "evaluator. Make sure to write clear, complete answers."
        )

    st.write("")

    col_back, col_start = st.columns(2)

    with col_back:
        if st.button("← Back to Profile", use_container_width=True):
            go_to("profile")

    with col_start:
        if st.button(
            "🎤 Begin Interview",
            use_container_width=True,
        ):
            try:
                questions_path = Path(__file__).resolve().parent / "data" / "questions.json"
                with questions_path.open(
                    "r",
                    encoding="utf-8",
                ) as file:
                    question_bank = json.load(file)

                role = st.session_state.job_role
                role_questions = question_bank.get(role, {})

                available_questions = role_questions.get(
                    difficulty,
                    [],
                )

                if not available_questions:
                    st.error(
                        "No questions are available for this role "
                        "and difficulty. Check data/questions.json."
                    )
                else:
                    st.session_state.difficulty = difficulty
                    st.session_state.interview_type = interview_type
                    st.session_state.number_of_questions = (
                        number_of_questions
                    )

                    # Start with a clean interview.
                    reset_interview()

                    st.session_state.difficulty = difficulty
                    st.session_state.interview_type = interview_type
                    st.session_state.number_of_questions = (
                        number_of_questions
                    )

                    # Prioritize questions matching the selected interview type.
                    # If there are not enough matching questions, fill the
                    # remaining slots with other questions of the same level.
                    filtered_questions = list(available_questions)

                    if interview_type in ("HR", "Technical"):
                        desired_category = interview_type.lower()

                        matching = [
                            question
                            for question in available_questions
                            if desired_category in str(
                                question.get("category", "")
                            ).lower()
                        ]

                        other_questions = [
                            question
                            for question in available_questions
                            if question not in matching
                        ]

                        filtered_questions = matching + other_questions

                    requested_count = int(number_of_questions)
                    question_count = min(
                        requested_count,
                        len(filtered_questions),
                    )

                    if question_count < requested_count:
                        st.warning(
                            f"You requested {requested_count} questions, "
                            f"but only {question_count} are available for "
                            f"{role} at {difficulty} difficulty."
                        )

                    if question_count == 0:
                        st.error("No usable questions were found for this interview.")
                    else:
                        selected_questions = random.sample(
                            filtered_questions,
                            question_count,
                        )

                        st.session_state.interview_questions = selected_questions
                        st.session_state.current_question = 0
                        st.session_state.answers = []
                        st.session_state.evaluated_answers = {}

                        # Create database record for this interview.
                        candidate_id = st.session_state.get("candidate_id")

                        if candidate_id:
                            interview_id = create_interview(
                                candidate_id=candidate_id,
                                difficulty=difficulty,
                                interview_type=interview_type,
                                number_of_questions=question_count,
                            )

                            st.session_state.interview_id = interview_id

                        go_to("interview")

            except (OSError, json.JSONDecodeError) as error:
                st.error(
                    f"Could not load interview questions: {error}"
                )
            except Exception as error:
                st.error(
                    f"Unable to start the interview: {error}"
                )


# ============================================================
# INTERVIEW PAGE
# ============================================================

elif st.session_state.page == "interview":

    if "interview_questions" not in st.session_state:
        st.warning("No active interview was found.")
        if st.button("Set Up an Interview"):
            go_to("setup")
        st.stop()

    questions = st.session_state.interview_questions
    question_number = st.session_state.get("current_question", 0)

    if question_number >= len(questions):
        go_to("results")

    current_question = questions[question_number]

    if "answers" not in st.session_state:
        st.session_state.answers = []

    if "evaluated_answers" not in st.session_state:
        st.session_state.evaluated_answers = {}

    saved_result = st.session_state.evaluated_answers.get(
        question_number
    )

    show_page_header(
        "STEP 03 · INTERVIEW SESSION",
        "Interview Practice",
        "Take your time, organize your thoughts, and answer clearly.",
    )

    progress = (question_number + 1) / len(questions)

    st.progress(
        progress,
        text=(
            f"Question {question_number + 1} of {len(questions)}"
        ),
    )

    meta1, meta2, meta3 = st.columns(3)

    with meta1:
        st.caption(
            f"💼 {st.session_state.get('job_role', 'N/A')}"
        )

    with meta2:
        st.caption(
            f"📊 {st.session_state.get('difficulty', 'N/A')} Difficulty"
        )

    with meta3:
        st.caption(
            f"📝 {st.session_state.get('interview_type', 'N/A')} Interview"
        )

    st.markdown(
        f"""
        <div class="question-card">
            <div class="question-label">
                QUESTION {question_number + 1:02d}
                &nbsp; · &nbsp;
                {html.escape(str(current_question.get("category", "General")))}
            </div>
            <div class="question-text">
                {html.escape(str(current_question.get("question", "Question unavailable.")))}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if saved_result is None:

        answer = st.text_area(
            "Your Answer",
            placeholder=(
                "Write your answer here. Explain your reasoning, "
                "include relevant concepts, and use examples where useful."
            ),
            height=220,
            key=f"answer_{question_number}",
        )

        st.caption(
            "Tip: A clear answer with an explanation and example "
            "can help demonstrate your understanding."
        )

        if st.button(
            "Submit Answer for Evaluation →",
            use_container_width=True,
        ):
            if not answer.strip():
                st.warning(
                    "Please enter your answer before submitting."
                )
            else:
                try:
                    expected_concepts = current_question.get(
                        "expected_concepts",
                        [],
                    )

                    basic_result = score_answer(
                        answer,
                        expected_concepts,
                    )

                    with st.spinner(
                        "🤖 AI is evaluating your answer..."
                    ):
                        ai_result = evaluate_answer(
                            current_question["question"],
                            answer,
                            expected_concepts,
                        )

                    if not isinstance(ai_result, dict):
                        raise ValueError("The evaluator did not return a valid result.")
                    if ai_result.get("status") != "completed":
                        failure_detail = ai_result.get("error") or ai_result.get("feedback") or "Unknown AI evaluation error."
                        st.error("AI evaluation failed. Your answer has not been scored or saved. Please check your Gemini API configuration and try again.")
                        st.caption(f"Details: {failure_detail}")
                        st.stop()

                    result = {
                        "question": current_question["question"],
                        "answer": answer.strip(),
                        "category": current_question.get(
                            "category",
                            "General",
                        ),
                        "expected_concepts": expected_concepts,
                        "score": basic_result.get("score", 0),
                        "concepts_found": basic_result.get(
                            "concepts_found",
                            0,
                        ),
                        "total_concepts": basic_result.get(
                            "total_concepts",
                            len(expected_concepts),
                        ),
                        "ai_evaluation": ai_result,
                    }

                    st.session_state.evaluated_answers[
                        question_number
                    ] = result

                    st.session_state.answers.append(result)

                    # Save evaluated answer to database.
                    interview_id = st.session_state.get("interview_id")

                    if interview_id:

                        save_answer(
                            interview_id=interview_id,
                            question=current_question["question"],
                            answer=answer.strip(),
                            category=current_question.get(
                                "category",
                                "General",
                            ),
                            score=canonical_score(ai_result.get("overall_score", 0)),
                            relevance=canonical_score(ai_result.get("relevance", 0)),
                            correctness=canonical_score(ai_result.get("correctness", 0)),
                            completeness=canonical_score(ai_result.get("completeness", 0)),
                            clarity=canonical_score(ai_result.get("clarity", 0)),
                            depth=canonical_score(ai_result.get("depth", 0)),
                            concept_coverage=canonical_score(ai_result.get("concept_coverage", 0)),
                            evaluation_status="completed",
                            feedback=ai_result.get(
                                "feedback",
                                "",
                            ),
                            strengths=ai_result.get(
                                "strengths",
                                [],
                            ),
                            weaknesses=ai_result.get(
                                "weaknesses",
                                [],
                            ),
                        )

                        # Update interview statistics.
                        saved_scores = [
                            canonical_score(
                                item.get("ai_evaluation", {}).get("overall_score", 0)
                            )
                            for item in st.session_state.answers
                        ]

                        update_interview_summary(
                            interview_id,
                            saved_scores,
                        )


                    st.rerun()

                except Exception as error:
                    st.error(
                        "Evaluation could not be completed. "
                        "Please try again."
                    )
                    st.caption(f"Details: {error}")

    else:
        ai_result = saved_result.get("ai_evaluation", {})

        st.success("Answer evaluated successfully!")

        overall_score = safe_score(
            ai_result.get("overall_score", 0)
        )

        st.markdown("### 📊 Your Evaluation")

        main_score_col, score_col1, score_col2, score_col3, score_col4 = (
            st.columns(5)
        )

        with main_score_col:
            st.metric(
                "Overall Score",
                f"{overall_score:.1f}/10",
            )

        for column, label, key in [
            (score_col1, "Relevance", "relevance"),
            (score_col2, "Correctness", "correctness"),
            (score_col3, "Completeness", "completeness"),
            (score_col4, "Clarity", "clarity"),
        ]:
            with column:
                st.metric(
                    label,
                    f"{safe_score(ai_result.get(key, 0)):.1f}/10",
                )

        st.markdown("### 💬 Your Answer")
        st.write(saved_result["answer"])

        st.markdown("### ✅ Strengths")
        strengths = ai_result.get("strengths", [])

        if isinstance(strengths, list) and strengths:
            for strength in strengths:
                st.markdown(f"- {strength}")
        else:
            st.write("No strengths were returned.")

        st.markdown("### 🎯 Areas for Improvement")
        weaknesses = ai_result.get("weaknesses", [])

        if isinstance(weaknesses, list) and weaknesses:
            for weakness in weaknesses:
                st.markdown(f"- {weakness}")
        else:
            st.write("No improvement areas were returned.")

        st.markdown("### 💡 AI Feedback")
        st.info(
            ai_result.get(
                "feedback",
                "No additional feedback is available.",
            )
        )

        st.caption(
            f"Keyword score: {saved_result.get('score', 0)}/10 "
            f"· Concepts found: "
            f"{saved_result.get('concepts_found', 0)}/"
            f"{saved_result.get('total_concepts', 0)}"
        )

        st.divider()

        if question_number + 1 < len(questions):
            if st.button(
                "Next Question →",
                use_container_width=True,
            ):
                st.session_state.current_question += 1
                st.rerun()
        else:
            st.success(
                "🎉 You have completed all the interview questions!"
            )

            if st.button(
                "View Final Results →",
                use_container_width=True,
            ):
                go_to("results")

    st.divider()

    if st.button("End Interview and View Results"):
        go_to("results")


# ============================================================
# RESULTS DASHBOARD
# ============================================================

elif st.session_state.page == "results":

    st.markdown(
        """
        <div class="hero" style="padding: 32px 24px;">
            <div class="eyebrow">INTERVIEW SUMMARY</div>
            <div style="font-size: 38px; margin: 8px 0;">📊</div>
            <div class="hero-title" style="font-size: 34px;">
                Your Performance Dashboard
            </div>
            <p class="hero-subtitle">
                Review your performance, explore AI feedback,
                and identify opportunities to improve.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    answers = st.session_state.get("answers", [])
    total_questions = len(
        st.session_state.get("interview_questions", [])
    )
    total_answered = len(answers)

    # --------------------------------------------------------
    # CANDIDATE SUMMARY
    # --------------------------------------------------------

    st.markdown("## 👤 Candidate Profile")

    with st.container(border=True):
        profile_col1, profile_col2 = st.columns(2)

        with profile_col1:
            st.markdown(
                f"**Name:** {st.session_state.get('name', 'N/A')}"
            )
            st.markdown(
                f"**Education:** "
                f"{st.session_state.get('education', 'N/A')}"
            )
            st.markdown(
                f"**Target Role:** "
                f"{st.session_state.get('job_role', 'N/A')}"
            )

        with profile_col2:
            st.markdown(
                f"**Difficulty:** "
                f"{st.session_state.get('difficulty', 'N/A')}"
            )
            st.markdown(
                f"**Interview Type:** "
                f"{st.session_state.get('interview_type', 'N/A')}"
            )
            st.markdown(
                f"**Skills:** "
                f"{st.session_state.get('skills', 'N/A') or 'Not specified'}"
            )

    st.divider()

    # --------------------------------------------------------
    # SCORE CALCULATION
    # --------------------------------------------------------

    st.markdown("## 📈 Performance Overview")

    if answers:

        scores = [
            safe_score(
                item.get("ai_evaluation", {}).get(
                    "overall_score",
                    0,
                )
            )
            for item in answers
        ]

        average_score = sum(scores) / len(scores)
        highest_score = max(scores)
        lowest_score = min(scores)

        completion = (
            total_answered / total_questions * 100
            if total_questions
            else 0
        )

        metric1, metric2, metric3, metric4 = st.columns(4)

        with metric1:
            st.metric(
                "Questions Answered",
                f"{total_answered}/{total_questions}",
            )

        with metric2:
            st.metric(
                "Average Score",
                f"{average_score:.1f}/10",
            )

        with metric3:
            st.metric(
                "Highest Score",
                f"{highest_score:.1f}/10",
            )

        with metric4:
            st.metric(
                "Completion",
                f"{completion:.0f}%",
            )

        st.progress(
            min(completion / 100, 1.0),
            text=f"Interview completion: {completion:.0f}%",
        )

        st.caption(f"Lowest score recorded: {lowest_score:.1f}/10")

        # ----------------------------------------------------
        # PERFORMANCE INTERPRETATION
        # ----------------------------------------------------

        st.markdown("## 💡 Performance Insights")

        if average_score >= 8:
            st.success(
                "Your average score is high in this session. "
                "Continue practicing to maintain consistency "
                "and refine your explanations."
            )
        elif average_score >= 6:
            st.info(
                "Your results show a developing understanding. "
                "Review the feedback below and practice the "
                "concepts that need more clarity."
            )
        else:
            st.warning(
                "Use this session as a learning opportunity. "
                "Review the explanations, revisit the relevant "
                "concepts, and try another practice interview."
            )

        # ----------------------------------------------------
        # QUESTION-WISE PERFORMANCE CHART
        # ----------------------------------------------------

        st.divider()
        st.markdown("## 📊 Question-wise Performance")

        chart_data = pd.DataFrame(
            {
                "Question": [
                    f"Q{i + 1}"
                    for i in range(len(answers))
                ],
                "Score": scores,
            }
        )

        figure = px.bar(
            chart_data,
            x="Question",
            y="Score",
            text="Score",
            range_y=[0, 10],
            color="Score",
            color_continuous_scale=[
                "#c7d2fe",
                "#6366f1",
                "#312e81",
            ],
            labels={
                "Question": "Interview Question",
                "Score": "AI Score out of 10",
            },
            hover_data={
                "Score": ":.1f",
            },
        )

        figure.update_traces(
            texttemplate="%{text:.1f}",
            textposition="outside",
            cliponaxis=False,
            marker_line_width=0,
        )

        figure.update_layout(
            height=360,
            margin=dict(l=15, r=15, t=25, b=15),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(
                family="Inter, Segoe UI, sans-serif",
                color="#172554",
            ),
            yaxis=dict(
                range=[0, 11],
                dtick=2,
                gridcolor="#e0e7ff",
                zeroline=False,
            ),
            xaxis=dict(
                showgrid=False,
            ),
            coloraxis_showscale=False,
        )

        st.plotly_chart(
            figure,
            use_container_width=True,
            key="question_performance_chart",
        )

        # ----------------------------------------------------
        # CATEGORY ANALYSIS
        # ----------------------------------------------------

        st.divider()
        st.markdown("## 🧩 Category Analysis")

        category_scores = {}

        for item in answers:
            category = item.get("category", "General")
            evaluation = item.get("ai_evaluation", {})

            category_score = safe_score(
                evaluation.get("overall_score", 0)
            )

            category_scores.setdefault(
                category,
                [],
            ).append(category_score)

        category_data = pd.DataFrame(
            [
                {
                    "Category": category,
                    "Average Score": sum(values) / len(values),
                    "Questions": len(values),
                }
                for category, values in category_scores.items()
            ]
        )

        if not category_data.empty:

            category_figure = px.bar(
                category_data,
                x="Category",
                y="Average Score",
                text="Average Score",
                range_y=[0, 10],
                color="Average Score",
                color_continuous_scale=[
                    "#c7d2fe",
                    "#4f46e5",
                ],
                hover_data=["Questions"],
                labels={
                    "Average Score": "Average AI Score out of 10",
                },
            )

            category_figure.update_traces(
                texttemplate="%{text:.1f}",
                textposition="outside",
                cliponaxis=False,
                marker_line_width=0,
            )

            category_figure.update_layout(
                height=340,
                margin=dict(l=15, r=15, t=25, b=15),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(
                    family="Inter, Segoe UI, sans-serif",
                    color="#172554",
                ),
                yaxis=dict(
                    range=[0, 11],
                    dtick=2,
                    gridcolor="#e0e7ff",
                    zeroline=False,
                ),
                xaxis=dict(showgrid=False),
                coloraxis_showscale=False,
            )

            st.plotly_chart(
                category_figure,
                use_container_width=True,
                key="category_performance_chart",
            )

        # ----------------------------------------------------
        # DIMENSION-WISE AI SCORES
        # ----------------------------------------------------

        st.divider()
        st.markdown("## 🎯 Evaluation Dimensions")

        dimensions = [
            ("Relevance", "relevance"),
            ("Correctness", "correctness"),
            ("Completeness", "completeness"),
            ("Clarity", "clarity"),
        ]

        dimension_averages = {}

        for label, key in dimensions:
            dimension_values = [
                safe_score(
                    item.get("ai_evaluation", {}).get(
                        key,
                        0,
                    )
                )
                for item in answers
            ]

            dimension_averages[label] = (
                sum(dimension_values) / len(dimension_values)
            )

        dimension_columns = st.columns(4)

        for column, (label, key) in zip(
            dimension_columns,
            dimensions,
        ):
            with column:
                st.metric(
                    label,
                    f"{dimension_averages[label]:.1f}/10",
                )

                st.progress(
                    min(dimension_averages[label] / 10, 1.0)
                )

        # ----------------------------------------------------
        # AI ANSWER REVIEW
        # ----------------------------------------------------

        st.divider()
        st.markdown("## 🤖 AI Feedback & Answer Review")

        st.write(
            "Expand a question to review your answer, evaluation "
            "scores, strengths, and improvement suggestions."
        )

        for index, item in enumerate(answers, start=1):

            evaluation = item.get("ai_evaluation", {})
            question_text = item.get(
                "question",
                f"Question {index}",
            )

            question_score = safe_score(
                evaluation.get("overall_score", 0)
            )

            with st.expander(
                f"Q{index}. {question_text} — "
                f"{question_score:.1f}/10"
            ):

                st.markdown("### ❓ Interview Question")
                st.write(question_text)

                st.markdown("### 💬 Your Answer")
                st.write(
                    item.get(
                        "answer",
                        "No answer recorded.",
                    )
                )

                st.markdown("### 📋 Evaluation Breakdown")

                score_columns = st.columns(4)

                for column, (label, key) in zip(
                    score_columns,
                    dimensions,
                ):
                    with column:
                        dimension_score = safe_score(
                            evaluation.get(key, 0)
                        )

                        st.metric(
                            label,
                            f"{dimension_score:.1f}/10",
                        )

                st.markdown("### ✅ Strengths")

                strengths = evaluation.get("strengths", [])

                if isinstance(strengths, list) and strengths:
                    for strength in strengths:
                        st.markdown(f"- {strength}")
                elif isinstance(strengths, str) and strengths.strip():
                    st.write(strengths)
                else:
                    st.write("No strengths were provided.")

                st.markdown("### 🎯 Areas for Improvement")

                weaknesses = evaluation.get("weaknesses", [])

                if isinstance(weaknesses, list) and weaknesses:
                    for weakness in weaknesses:
                        st.markdown(f"- {weakness}")
                elif isinstance(weaknesses, str) and weaknesses.strip():
                    st.write(weaknesses)
                else:
                    st.write(
                        "No improvement suggestions were provided."
                    )

                st.markdown("### 💡 Personalized Feedback")

                feedback = evaluation.get(
                    "feedback",
                    "No additional feedback is available.",
                )

                st.info(feedback)

                st.caption(
                    f"Category: {item.get('category', 'General')} "
                    f"· Keyword score: {item.get('score', 0)}/10 "
                    f"· Concepts found: "
                    f"{item.get('concepts_found', 0)}/"
                    f"{item.get('total_concepts', 0)}"
                )

    else:
        st.info(
            "No answers have been evaluated yet. Complete at least "
            "one interview question to view your performance dashboard."
        )

    # --------------------------------------------------------
    # FOOTER ACTIONS
    # --------------------------------------------------------

    st.divider()

    st.markdown("## 🚀 What's Next?")
    st.write(
        "Continue practicing to build confidence and improve "
        "your interview performance."
    )

    action_col1, action_col2 = st.columns(2)

    with action_col1:
        if st.button(
            "🔄 Start New Interview",
            use_container_width=True,
        ):
            reset_interview()
            go_to("profile")

    with action_col2:
        if st.button(
            "🏠 Return Home",
            use_container_width=True,
        ):
            reset_interview()
            go_to("home")

# ============================================================
# UNIVERSAL EVALUATOR
# ============================================================
elif st.session_state.page == "universal":
    st.title("Universal Evaluator")
    st.caption("Evaluate answers, explanations and written submissions with transparent, weighted scoring.")
    orgs = list_user_organizations(DATABASE_PATH, current_user["id"])
    org_map = {o["name"]: o for o in orgs}
    org_choice = st.selectbox("Save to workspace", ["Personal workspace"] + list(org_map))
    active_org = org_map.get(org_choice)
    custom_rubrics = list_org_rubrics(DATABASE_PATH, active_org["id"], current_user["id"], list_custom_rubrics) if active_org else []
    saved_assessments = list_org_assessments(DATABASE_PATH, active_org["id"], current_user["id"], list_organization_assessments) if active_org else []
    selected_assessment = None
    if saved_assessments:
        assessment_labels = {f"{a['title']} ({a['evaluation_type']})": a for a in saved_assessments}
        chosen_assessment = st.selectbox("Load a saved team assessment (optional)", ["Start from scratch"] + list(assessment_labels))
        selected_assessment = assessment_labels.get(chosen_assessment)
    type_options = {RUBRICS[k]["label"]: k for k in RUBRICS}
    if custom_rubrics:
        type_options.update({f"Organization: {r['name']}": f"custom:{r['id']}" for r in custom_rubrics})
    with st.form("universal_evaluation_form"):
        selected_label = st.selectbox("Evaluation type", list(type_options), index=(list(type_options.values()).index(selected_assessment['evaluation_type']) if selected_assessment and selected_assessment['evaluation_type'] in type_options.values() else 0))
        assessment_level = st.selectbox("Expected level", ["Beginner", "Intermediate", "Advanced"])
        prompt = st.text_area("Question or task", value=(selected_assessment['prompt'] if selected_assessment else ""), key=f"universal_prompt_{selected_assessment['id'] if selected_assessment else 'new'}", height=110, placeholder="Paste the question, assignment, prompt or assessment task...")
        response_text = st.text_area("Your answer or submission", height=220, placeholder="Paste your answer, explanation, code or written submission...")
        reference = st.text_area("Reference answer / marking guide (optional)", value=(selected_assessment['reference_answer'] if selected_assessment else ""), key=f"universal_reference_{selected_assessment['id'] if selected_assessment else 'new'}", height=110)
        extra = st.text_area("Additional evaluation instructions (optional)", height=75)
        submitted = st.form_submit_button("Evaluate submission", type="primary", use_container_width=True)
    if submitted:
        if not prompt.strip() or not response_text.strip():
            st.error("Enter both a question/task and a submission.")
        else:
            evaluation_type = type_options[selected_label]
            override = None
            if evaluation_type.startswith("custom:"):
                rubric_id = int(evaluation_type.split(":",1)[1])
                override = next((r for r in custom_rubrics if r['id']==rubric_id), None)
                evaluation_type = "custom"
            with st.spinner("Evaluating your submission. This can take a little while if the AI provider is busy..."):
                result = evaluate_for_user(DATABASE_PATH, current_user["id"], evaluate_submission, prompt=prompt, response_text=response_text,
                    evaluation_type=evaluation_type, reference_answer=reference,
                    rubric_instructions=f"Expected level: {assessment_level}. {extra}", rubric_override=override)
            if result.get("status") != "completed":
                st.error(result.get("error", "Evaluation failed."))
                st.caption("No score was saved. Check Gemini configuration or try again later.")
            else:
                result["assessment_level"] = assessment_level
                evaluation_id = save_evaluation(DATABASE_PATH, owner_id=current_user["id"],
                    org_id=active_org["id"] if active_org else None, source_type="universal",
                    prompt=prompt, response_text=response_text, result=result)
                record_event(DATABASE_PATH, current_user["id"], "evaluation_saved", f"universal · {evaluation_type} · {result['overall_score']}/100 · id {evaluation_id}")
                st.session_state.latest_evaluation = {"id":evaluation_id,"prompt":prompt,
                    "response_text":response_text,"evaluation_type":evaluation_type,
                    "overall_score":result["overall_score"],"result":result}
                st.success(f"Evaluation completed and saved. Evaluation ID: {evaluation_id}")
    latest = st.session_state.get("latest_evaluation")
    if latest:
        result = latest["result"]
        st.divider(); st.subheader("Evaluation results")
        st.metric("Overall score", f"{result['overall_score']:.1f}/100")
        st.caption(f"Rubric: {result.get('rubric_label',latest['evaluation_type'])} · Version {result.get('rubric_version')} · Model {result.get('model_used','Gemini')}")
        st.markdown("#### Dimension-wise scoring")
        for dim, score in result["dimensions"].items():
            weight = result["dimension_weights"].get(dim,0)
            if score is None:
                st.write(f"**{dim.replace('_',' ').title()}** — N/A · Weight: {weight}%")
            else:
                st.write(f"**{dim.replace('_',' ').title()}** — {score}/100 · Weight: {weight}%")
                st.progress(int(score))
            st.caption(result.get("dimension_feedback",{}).get(dim,""))
        for title,key in [("Strengths","strengths"),("Missing concepts","missing_concepts"),("Areas to improve","improvements"),("Recommended next steps","suggested_next_steps"),("Evaluation evidence","evidence")]:
            st.markdown(f"#### {title}")
            values=result.get(key,[])
            if values:
                for value in values: st.markdown(f"- {value}")
            else: st.caption("None identified.")
        st.markdown("#### Personalized feedback")
        st.info(result.get("feedback","No additional feedback."))
        pdf_row={**latest,"result":result}
        st.download_button("Download evaluation report (PDF)", evaluation_pdf(pdf_row),
            file_name=f"intervision-evaluation-{latest['id']}.pdf", mime="application/pdf")

# ============================================================
# EVALUATION HISTORY
# ============================================================
elif st.session_state.page == "history":
    st.title("Evaluation history")
    st.caption("Review every saved evaluation, revisit the complete feedback, inspect the original Gemini JSON, and compare attempts.")
    rows = list_evaluations(DATABASE_PATH, owner_id=current_user["id"], limit=300)
    if not rows:
        st.info("Your completed evaluations will appear here.")
    else:
        df = pd.DataFrame([
            {
                "ID": r["id"],
                "Date": r["created_at"],
                "Type": r["evaluation_type"],
                "Score": r["overall_score"],
                "Task": (r["prompt"] or "")[:100],
            }
            for r in rows
        ])
        st.dataframe(df, use_container_width=True, hide_index=True)

        selected = st.selectbox("Open an evaluation", [r["id"] for r in rows], key="history_selected_evaluation")
        row = next(r for r in rows if r["id"] == selected)
        try:
            result = json.loads(row["result_json"])
            if not isinstance(result, dict):
                result = {"evaluation_result": result}
        except (TypeError, json.JSONDecodeError) as exc:
            result = {}
            st.error(f"The saved evaluation JSON could not be parsed: {exc}")

        st.divider()
        st.subheader(f"Evaluation #{row['id']}")
        st.metric("Overall score", f"{float(row['overall_score']):.1f}/100")
        st.caption(
            f"Type: {row.get('evaluation_type', '—')} · "
            f"Date: {row.get('created_at', '—')} · "
            f"Rubric: {result.get('rubric_label', '—')} · "
            f"Model: {result.get('model_used', '—')}"
        )
        st.markdown("#### Task / prompt")
        st.write(row.get("prompt") or "No task prompt was saved.")
        with st.expander("View submitted response", expanded=False):
            st.write(row.get("response_text") or "No submitted response was saved.")

        dimensions = result.get("dimensions") or {}
        weights = result.get("dimension_weights") or result.get("weights") or {}
        feedback_by_dimension = result.get("dimension_feedback") or {}
        if dimensions:
            st.markdown("#### Dimension-wise evaluation")
            for dim, score in dimensions.items():
                label = str(dim).replace("_", " ").title()
                weight = weights.get(dim)
                suffix = f" · Weight: {weight}%" if weight is not None else ""
                if score is None:
                    st.write(f"**{label}** — N/A{suffix}")
                else:
                    numeric_score = max(0.0, min(100.0, float(score)))
                    st.write(f"**{label}** — {numeric_score:.1f}/100{suffix}")
                    st.progress(numeric_score / 100)
                if feedback_by_dimension.get(dim):
                    st.caption(str(feedback_by_dimension[dim]))

        for heading, keys in (
            ("Strengths", ("strengths",)),
            ("Missing concepts", ("missing_concepts", "missing_concept")),
            ("Areas to improve", ("improvements", "areas_to_improve")),
            ("Recommended next steps", ("suggested_next_steps", "next_steps")),
            ("Evaluation evidence", ("evidence", "evaluation_evidence")),
        ):
            values = []
            for key in keys:
                candidate = result.get(key)
                if candidate:
                    values = candidate if isinstance(candidate, list) else [candidate]
                    break
            st.markdown(f"#### {heading}")
            if values:
                for value in values:
                    st.markdown(f"- {value}")
            else:
                st.caption("No items recorded for this section.")

        feedback = result.get("feedback") or result.get("personalized_feedback")
        st.markdown("#### Personalized feedback")
        if feedback:
            st.info(str(feedback))
        else:
            st.caption("No additional personalized feedback was recorded.")

        # Preserve access to the exact stored evaluation payload for auditing/debugging.
        with st.expander("View original raw JSON", expanded=False):
            st.caption("This is the original saved evaluation result, not a reconstructed summary.")
            st.json(result, expanded=True)
            st.download_button(
                "Download raw evaluation JSON",
                data=json.dumps(result, indent=2, ensure_ascii=False).encode("utf-8"),
                file_name=f"intervision-evaluation-{row['id']}.json",
                mime="application/json",
                key=f"download_raw_json_{row['id']}",
            )

        if len(rows) >= 2:
            st.markdown("#### Compare two attempts")
            compare_ids = [r["id"] for r in rows]
            left_col, right_col = st.columns(2)
            with left_col:
                first_id = st.selectbox(
                    "Earlier / first attempt", compare_ids,
                    index=min(1, len(compare_ids) - 1), key="compare_first",
                )
            with right_col:
                second_id = st.selectbox(
                    "Later / second attempt", compare_ids,
                    index=0, key="compare_second",
                )
            first_row = next(r for r in rows if r["id"] == first_id)
            second_row = next(r for r in rows if r["id"] == second_id)
            first_result = json.loads(first_row["result_json"])
            second_result = json.loads(second_row["result_json"])
            delta = float(second_row["overall_score"]) - float(first_row["overall_score"])
            st.metric("Score change (second minus first)", f"{delta:+.1f} points")
            first_dims = first_result.get("dimensions", {})
            second_dims = second_result.get("dimensions", {})
            compare_data = []
            for dim in sorted(set(first_dims) | set(second_dims)):
                a = first_dims.get(dim)
                b = second_dims.get(dim)
                compare_data.append({
                    "Dimension": str(dim).replace("_", " ").title(),
                    "First": "N/A" if a is None else a,
                    "Second": "N/A" if b is None else b,
                    "Change": "—" if a is None or b is None else round(float(b) - float(a), 1),
                })
            if compare_data:
                st.dataframe(pd.DataFrame(compare_data), use_container_width=True, hide_index=True)

        report_row = {**row, "result": result}
        st.download_button(
            "Download PDF report", evaluation_pdf(report_row),
            file_name=f"intervision-{row['id']}.pdf", mime="application/pdf",
            key=f"download_history_pdf_{row['id']}",
        )
        csv_data = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Export history as CSV", csv_data,
            file_name="intervision-history.csv", mime="text/csv",
        )

# ============================================================
# ANALYTICS
# ============================================================
elif st.session_state.page == "analytics":
    from views.performance_intelligence import render as render_perf
    render_perf(current_user)

# ============================================================
# ORGANIZATION WORKSPACE
# ============================================================
elif st.session_state.page == "organization":
    st.title("Organization workspace")
    st.caption("Create a team workspace, invite members with a code, and define shared assessment rubrics.")
    create_tab, join_tab, manage_tab = st.tabs(["Create organization","Join organization","Manage workspace"])
    with create_tab:
        with st.form("create_org_form"):
            org_name=st.text_input("Organization name")
            org_submit=st.form_submit_button("Create workspace")
        if org_submit:
            try:
                org=create_organization(DATABASE_PATH,current_user['id'],org_name)
                record_event(DATABASE_PATH,current_user['id'],'organization_created',org_name)
                st.success(f"Workspace created. Invite code: {org['invite_code']}")
            except ValueError as exc: st.error(str(exc))
    with join_tab:
        with st.form("join_org_form"):
            invite=st.text_input("Organization invite code")
            join_submit=st.form_submit_button("Join workspace")
        if join_submit:
            try:
                org=join_organization(DATABASE_PATH,current_user['id'],invite)
                record_event(DATABASE_PATH,current_user['id'],'organization_joined',str(org.get('name','')))
                st.success(f"You joined {org['name']}.")
            except ValueError as exc: st.error(str(exc))
    with manage_tab:
        orgs=list_user_organizations(DATABASE_PATH,current_user['id'])
        if not orgs: st.info("Create or join an organization to manage a shared workspace.")
        else:
            org_choice=st.selectbox("Workspace",orgs,format_func=lambda o:f"{o['name']} ({o['role']})")
            st.write(f"**Invite code:** `{org_choice['invite_code']}`")
            st.markdown("#### Members")
            member_rows=list_org_members(DATABASE_PATH,org_choice['id'],current_user['id'],organization_members)
            st.dataframe(pd.DataFrame(member_rows),use_container_width=True,hide_index=True)
            shared_snapshot=list_org_evaluations(DATABASE_PATH,org_choice['id'],current_user['id'],list_evaluations,limit=300)
            if shared_snapshot:
                avg_org=sum(float(r['overall_score']) for r in shared_snapshot)/len(shared_snapshot)
                m1,m2,m3=st.columns(3); m1.metric("Members",len(member_rows)); m2.metric("Shared evaluations",len(shared_snapshot)); m3.metric("Average score",f"{avg_org:.1f}/100")
            if org_choice['role'] in ('owner','admin'):
                st.markdown("#### Create a custom rubric")
                with st.form("custom_rubric_form"):
                    rubric_name=st.text_input("Rubric name")
                    dimension_names=st.text_input("Dimensions (comma-separated)","accuracy,relevance,completeness,clarity")
                    rubric_guidance=st.text_area("Rubric guidance","Assess the submission fairly against the stated task.")
                    rubric_submit=st.form_submit_button("Save custom rubric")
                if rubric_submit:
                    names=[x.strip() for x in dimension_names.split(',') if x.strip()][:8]
                    if len(names)<2: st.error("Enter at least two dimensions.")
                    else:
                        base=100//len(names); weights={n:base for n in names}; weights[names[-1]]+=100-sum(weights.values())
                        try:
                            save_org_rubric(DATABASE_PATH,org_choice['id'],current_user['id'],save_custom_rubric,rubric_name,weights,rubric_guidance)
                            record_event(DATABASE_PATH,current_user['id'],'rubric_saved',rubric_name)
                            st.success("Custom rubric saved. It is available in the Universal Evaluator for this organization.")
                        except ValueError as exc: st.error(str(exc))
            st.markdown("#### Assessment library")
            with st.form("org_assessment_form"):
                assessment_title=st.text_input("Assessment title")
                assessment_type=st.selectbox("Assessment type",list(RUBRICS),format_func=lambda k:RUBRICS[k]['label'])
                assessment_prompt=st.text_area("Assessment prompt")
                assessment_reference=st.text_area("Reference answer / marking guide")
                assessment_submit=st.form_submit_button("Save reusable assessment")
            if assessment_submit:
                try:
                    save_org_assessment(DATABASE_PATH,org_choice['id'],current_user['id'],save_organization_assessment,assessment_title,assessment_type,assessment_prompt,assessment_reference)
                    record_event(DATABASE_PATH,current_user['id'],'assessment_saved',assessment_title)
                    st.success("Reusable assessment saved.")
                except ValueError as exc: st.error(str(exc))
            assessment_rows=list_org_assessments(DATABASE_PATH,org_choice['id'],current_user['id'],list_organization_assessments)
            if assessment_rows:
                st.dataframe(pd.DataFrame([{'Title':a['title'],'Type':a['evaluation_type'],'Created':a['created_at']} for a in assessment_rows]),use_container_width=True,hide_index=True)
            org_rows=list_org_evaluations(DATABASE_PATH,org_choice['id'],current_user['id'],list_evaluations,limit=300)
            st.markdown("#### Shared assessment results")
            if org_rows:
                st.dataframe(pd.DataFrame([{'ID':r['id'],'Owner ID':r['owner_id'],'Date':r['created_at'],'Type':r['evaluation_type'],'Score':r['overall_score']} for r in org_rows]),use_container_width=True,hide_index=True)
            else: st.caption("No shared evaluations yet. Select this workspace when submitting an evaluation.")

# ============================================================
# ACCOUNT SETTINGS
# ============================================================
elif st.session_state.page == "account":
    st.title("Account settings")
    st.write(f"**Name:** {current_user['display_name']}")
    st.write(f"**Email:** {current_user['email']}")
    st.caption("Passwords are stored as salted PBKDF2 hashes, never as plain text.")
    st.info("For production deployment, configure HTTPS, backups, rate limiting, email verification, password reset, and managed authentication.")


# ============================================================
# EXTENDED PLATFORM MODULES
# ============================================================

elif st.session_state.page == "coding_lab":
    from views.coding_labs import render
    render(current_user)
elif st.session_state.page == "learning_center":
    from views.learning_center import render
    render(current_user)
elif st.session_state.page == "reports":
    from views.reports_analytics import render
    render(current_user)
elif st.session_state.page == "security":
    from views.security_audit import render
    render(current_user)
elif st.session_state.page == "database_backup":
    from views.system_backup import render
    render(current_user, DATABASE_PATH)

render_footer(DATABASE_PATH)
