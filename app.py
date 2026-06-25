import base64
import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh

import browser_support
import config
import database as db


DATA_DIR = Path("data")
ASSETS_DIR = Path("assets")
USERS_DB = DATA_DIR / "users.db"
ANALYSIS_FILE = DATA_DIR / "chess_analysis.json"
FLAG_FILE = DATA_DIR / "ready.flag"


def ensure_runtime_dirs() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    (ASSETS_DIR / "moves").mkdir(parents=True, exist_ok=True)


def set_bg(image_path: Path) -> None:
    if not image_path.exists():
        return

    with image_path.open("rb") as file_handle:
        encoded = base64.b64encode(file_handle.read()).decode()

    css = f"""
    <style>
    .stApp {{
        background-image: url("data:image/png;base64,{encoded}");
        background-size: cover;
        background-position: center;
    }}
    .title-text, .login-text, label, .stMarkdown p {{
        color: white !important;
        font-weight: bold;
        -webkit-text-stroke: 1px black;
        text-shadow: 1px 1px 2px black;
    }}
    .stButton>button {{
        background-color: #5BBC2E !important;
        color: white !important;
        border-radius: 8px;
        font-weight: bold;
    }}
    label {{
        font-size: 2rem !important;
        font-weight: bold !important;
        color: white !important;
        -webkit-text-stroke: 0.5px black;
        text-shadow: 1px 1px 2px black;
    }}
    .welcome-text {{
        font-size: 2rem !important;
        font-weight: bold !important;
        color: white !important;
        -webkit-text-stroke: 1px black;
        text-shadow: 1px 1px 2px black;
    }}
    .stTable table {{
        background-color: black !important;
        color: white !important;
    }}
    .stTable th {{
        color: white !important;
        background-color: #222 !important;
    }}
    .stTable td {{
        color: white !important;
        background-color: #111 !important;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def load_analysis() -> dict:
    if not ANALYSIS_FILE.exists():
        return {}

    try:
        return json.loads(ANALYSIS_FILE.read_text())
    except json.JSONDecodeError:
        return {"error": "Analysis file is corrupted or incomplete."}


def render_runtime_status() -> None:
    browser = browser_support.detect_browser(config.settings.browser_path)
    st.sidebar.subheader("Runtime Status")
    st.sidebar.write(
        "Mode: Hosted/demo" if config.settings.disable_automation else "Mode: Local automation"
    )
    st.sidebar.write(f"Refresh interval: {config.settings.streamlit_refresh_ms} ms")
    st.sidebar.write(f"Board region: {config.settings.screenshot_region}")
    st.sidebar.write(
        f"Stockfish configured: {'yes' if config.resolve_stockfish_path() else 'no'}"
    )
    st.sidebar.write(f"Browser selected: {browser['name'] if browser else 'none'}")


def launch_runner(username: str) -> None:
    env = os.environ.copy()
    env["CHESSFLOW_SKIP_STREAMLIT"] = "1"
    env["CHESSFLOW_ACTIVE_USERNAME"] = username
    subprocess.Popen([sys.executable, "mouse.py"], env=env)


def render_analysis_table(fen_data: dict) -> None:
    if fen_data.get("best_moves"):
        st.table(pd.DataFrame(fen_data["best_moves"]))

    if fen_data.get("future_moves"):
        moves_str = ", ".join(str(move) for move in fen_data["future_moves"])
        st.markdown(
            f"""
            <div style="
                background-color: white;
                color: black;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
                ">
                <strong>Future Moves:</strong> {moves_str}
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_live_analysis(data: dict) -> None:
    st.subheader("Latest Analysis")
    if data.get("warning"):
        st.warning(data["warning"])

    fen_labels = {"Current_FEN": "White", "Flipped_FEN": "Black"}
    for fen_type, fen_data in data.items():
        if fen_type not in {"Current_FEN", "Flipped_FEN"}:
            continue
        label = fen_labels.get(fen_type, fen_type.replace("_", " "))
        st.markdown(f"### {label}")
        render_analysis_table(fen_data)


def render_history_entry(entry: dict) -> None:
    title = f"{entry['created_at']} | {entry['summary']}"
    with st.expander(title):
        screenshot_path = Path(entry["screenshot_path"])
        if screenshot_path.exists():
            st.image(str(screenshot_path), caption="Saved board capture", use_column_width=True)
        else:
            st.info("Saved screenshot file is no longer available.")

        st.markdown(f"**Current FEN:** `{entry['current_fen']}`")
        st.markdown(f"**Flipped FEN:** `{entry['flipped_fen']}`")

        st.markdown("#### White")
        render_analysis_table(
            {
                "best_moves": entry["current_best_moves"],
                "future_moves": entry["current_future_moves"],
            }
        )

        st.markdown("#### Black")
        render_analysis_table(
            {
                "best_moves": entry["flipped_best_moves"],
                "future_moves": entry["flipped_future_moves"],
            }
        )


def render_history_controls(username: str) -> None:
    st.subheader("Past Analyses")
    history = db.list_history_for_user(username, db_path=str(USERS_DB))

    if not history:
        st.info("No saved analysis history yet.")
        return

    confirm_clear = st.checkbox("I understand this will permanently delete all saved history.")
    if st.button("Delete All History", type="secondary"):
        if confirm_clear:
            screenshot_paths = db.delete_all_history_for_user(username, db_path=str(USERS_DB))
            for screenshot_path in screenshot_paths:
                db.safe_remove_file(screenshot_path)
            st.success("All saved history deleted.")
            st.rerun()
        else:
            st.warning("Tick the confirmation box before deleting all history.")

    for entry in history:
        render_history_entry(entry)
        if st.button("Delete Entry", key=f"delete-history-{entry['id']}"):
            screenshot_path = db.delete_history_entry(
                entry["id"], username, db_path=str(USERS_DB)
            )
            if screenshot_path is None:
                st.warning("History entry was already removed.")
            else:
                db.safe_remove_file(screenshot_path)
                st.success("History entry deleted.")
                st.rerun()


def render_authenticated_home() -> None:
    username = st.session_state.username
    st.markdown(
        f'<label class="welcome-text">Welcome, {username} 🎉</label>',
        unsafe_allow_html=True,
    )

    if config.settings.disable_automation:
        st.info(
            "Automation is disabled in this environment. You can still review analysis output and "
            "use this app in hosted/demo mode."
        )
    elif st.button("▶ Play"):
        st.success("Launching game...")
        launch_runner(username)
        st.session_state.played = True

    if st.session_state.played or config.settings.disable_automation:
        if FLAG_FILE.exists() and ANALYSIS_FILE.exists():
            data = load_analysis()
            if data.get("error"):
                st.error(data["error"])
            else:
                render_live_analysis(data)
        else:
            st.warning("No analysis is ready yet. Capture a board position to see engine output.")

    render_history_controls(username)


def render_auth() -> None:
    st.sidebar.title("🔑 Authentication")
    auth_choice = st.sidebar.selectbox("Choose an option:", ["Login", "Sign Up", "Logout"])

    if auth_choice == "Login" and not st.session_state.logged_in:
        st.markdown('<h3 class="login-text">Login to Your Account</h3>', unsafe_allow_html=True)
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            user = db.login_user(username, password, db_path=str(USERS_DB))
            if user:
                st.success("Login Successful ✅")
                st.session_state.logged_in = True
                st.session_state.username = user["username"]
                st.rerun()
            else:
                st.error("Invalid credentials ❌")

    elif auth_choice == "Sign Up" and not st.session_state.logged_in:
        st.markdown('<h3 class="login-text">Create a New Account</h3>', unsafe_allow_html=True)
        new_user = st.text_input("New Username")
        new_pass = st.text_input("New Password", type="password")
        confirm_pass = st.text_input("Confirm Password", type="password")

        if st.button("Sign Up"):
            if new_pass == confirm_pass and new_user.strip():
                result = db.add_user(new_user, new_pass, profile="standard", db_path=str(USERS_DB))
                if "successfully" in result:
                    st.success("Account Created 🎉 You can now login!")
                else:
                    st.error(result)
            else:
                st.error("Passwords do not match ❌")

    elif auth_choice == "Logout":
        st.session_state.logged_in = False
        st.session_state.username = None
        st.session_state.played = False
        st.success("You have been logged out!")


ensure_runtime_dirs()
db.init_db(str(USERS_DB))
st_autorefresh(interval=config.settings.streamlit_refresh_ms, key="json_refresh")
set_bg(ASSETS_DIR / "this.jpeg")

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None
if "played" not in st.session_state:
    st.session_state.played = False

render_runtime_status()
render_auth()
st.markdown('<h1 class="title-text">♟ Chess Dashboard</h1>', unsafe_allow_html=True)

if st.session_state.logged_in:
    render_authenticated_home()
