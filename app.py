"""Daily Brain Challenge - practise unlimited questions, get subject certificates.  Run:  streamlit run app.py"""
from __future__ import annotations

import streamlit as st

from brain import auth, config, splash, ui
from brain.database import Database, DatabaseError
from brain.state import current_user, init_state, set_user
from brain.styles import inject_css
from brain.views import account, certs, home, landing, leaderboard, practice, progress_page, runner, subjects_page

try:
    from PIL import Image
    _ICON = Image.open(config.ASSETS_DIR / "favicon.png")
except Exception:
    _ICON = "D"

st.set_page_config(page_title="Daily Brain Challenge", page_icon=_ICON, layout="wide", initial_sidebar_state="collapsed")

PAGES = {
    "Home": home.render, "Subjects": subjects_page.render, "Practice": practice.render, "Exam": runner.render_exam, "Daily": runner.render_daily,
    "Progress": progress_page.render, "Certificates": certs.render, "Leaderboard": leaderboard.render,
}


@st.cache_resource(show_spinner=False)
def get_database() -> Database:
    return Database(config.DB_PATH)


def _brand_header() -> None:
    ui.html_block(f'<div class="dbc-brand"><div class="dbc-logo">DBC</div><div><div class="dbc-title">{config.APP_NAME}</div><div class="dbc-tag">{config.APP_TAGLINE}</div></div></div>')


def _verify_page(db: Database, code: str) -> None:
    _, main, _ = st.columns([1, 3, 1])
    with main:
        _brand_header()
        ui.page_header("Verify a certificate", "Anyone can check that a Daily Brain Challenge certificate is genuine.")
        certs.verify_box(db, prefill=code, key="public_verify")
        ui.html_block(f'<div class="dbc-footer"><div><b>{config.APP_NAME}</b></div><div>{config.FOUNDER_TITLE}: <b>{ui.esc(config.FOUNDER_NAME)}</b></div></div>')


def main() -> None:
    inject_css()
    init_state()
    if not st.session_state.booted:
        db = splash.show(get_database)
        st.session_state.booted = True
    else:
        try:
            db = get_database()
        except DatabaseError:
            db = None
    if db is None:
        _brand_header()
        ui.error_state("The database could not be opened", f"Check that {config.DB_PATH.parent} exists and is writable, then reload.")
        st.stop()

    code = st.query_params.get("verify")
    if code:
        _verify_page(db, code)
        return

    google_on = auth.google_configured()
    if google_on and current_user() is None:
        gu = auth.google_user()
        if gu is not None:
            if not gu.verified:
                _brand_header()
                ui.error_state("Your Google email is not verified", "Verify it with Google, then sign in again.")
                return
            try:
                set_user(auth.login_with_google(db, gu))
            except DatabaseError as exc:
                ui.error_state("Sign-in failed", str(exc))
                return

    user = current_user()
    if user is None:
        landing.render(db, google_on)
        return

    brand, menu = st.columns([4, 1.3], vertical_alignment="center")
    with brand:
        _brand_header()
    with menu:
        account.menu(db, user, google_on)

    page = st.radio("Navigate", list(config.PAGES), horizontal=True, key="nav", label_visibility="collapsed")
    t = st.session_state.test
    if t and ((t["mode"] == "exam" and page != "Exam") or (t["mode"] == "daily" and page != "Daily")):
        st.info(f"You have a {t['title']} in progress. It keeps running until you submit.")
        ui.call_stretch(st.button, "Return to it", key="return_test", on_click=ui.go, args=("Exam" if t["mode"] == "exam" else "Daily",))
    PAGES[page](db, user)


main()
