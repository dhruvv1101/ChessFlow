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


def launch_runner() -> None:
    subprocess.Popen([sys.executable, "runner.py"])


ensure_runtime_dirs()
st_autorefresh(interval=config.settings.streamlit_refresh_ms, key="json_refresh")
set_bg(ASSETS_DIR / "this.jpeg")
db.init_db(str(USERS_DB))

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None
if "played" not in st.session_state:
    st.session_state.played = False

st.sidebar.title("🔑 Authentication")
auth_choice = st.sidebar.selectbox("Choose an option:", ["Login", "Sign Up", "Logout"])
render_runtime_status()

st.markdown('<h1 class="title-text">♟ Chess Dashboard</h1>', unsafe_allow_html=True)

if auth_choice == "Login" and not st.session_state.logged_in:
    st.markdown('<h3 class="login-text">Login to Your Account</h3>', unsafe_allow_html=True)
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        user = db.login_user(username, password, db_path=str(USERS_DB))
        if user:
            st.success("Login Successful ✅")
            st.session_state.logged_in = True
            st.session_state.username = username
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

if st.session_state.logged_in:
    st.markdown(
        f'<label class="welcome-text">Welcome, {st.session_state.username} 🎉</label>',
        unsafe_allow_html=True,
    )

    if config.settings.disable_automation:
        st.info(
            "Automation is disabled in this environment. You can still review analysis output and "
            "use this app in hosted/demo mode."
        )
    elif st.button("▶ Play"):
        st.success("Launching game...")
        launch_runner()
        st.session_state.played = True

    if st.session_state.played or config.settings.disable_automation:
        if FLAG_FILE.exists() and ANALYSIS_FILE.exists():
            data = load_analysis()

            if data.get("error"):
                st.error(data["error"])
            else:
                st.subheader("Best Move Analysis")
                fen_labels = {"Current_FEN": "White", "Flipped_FEN": "Black"}
                for fen_type, fen_data in data.items():
                    label = fen_labels.get(fen_type, fen_type.replace("_", " "))
                    st.markdown(f"### {label}")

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
        else:
            st.warning("No analysis is ready yet. Capture a board position to see engine output.")
