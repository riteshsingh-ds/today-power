"""Sign-in / registration panel and the account menu."""
from __future__ import annotations

import streamlit as st

from .. import auth, config, ui
from ..database import Database, DatabaseError, User
from ..state import reset_sessions, set_user, sign_out


def auth_panel(db: Database, google_on: bool) -> None:
    """Inline registration + sign-in forms (and a Google button when configured)."""
    with st.container(key="auth_panel"):
        tab_new, tab_in = st.tabs(["Create account", "Sign in"])
        with tab_new:
            with st.form("register_form"):
                name = st.text_input("Full name (printed on your certificates)", max_chars=40, key="reg_name")
                email = st.text_input("Email", max_chars=120, key="reg_email")
                pw = st.text_input("Password (8+ characters)", type="password", key="reg_pw")
                go = st.form_submit_button("Create my free account", type="primary")
            if go:
                try:
                    set_user(auth.register(db, name, email, pw, pw))
                except (auth.AuthError, DatabaseError) as exc:
                    st.error(str(exc))
                else:
                    st.rerun()
        with tab_in:
            with st.form("login_form"):
                email = st.text_input("Email", max_chars=120, key="login_email")
                pw = st.text_input("Password", type="password", key="login_pw")
                go = st.form_submit_button("Sign in", type="primary")
            if go:
                try:
                    set_user(auth.login(db, email, pw))
                except (auth.AuthError, DatabaseError) as exc:
                    st.error(str(exc))
                else:
                    st.rerun()
        if google_on:
            st.caption("or")
            st.button("Continue with Google", key="google_btn", on_click=auth.google_login)


def _sign_out_cb(google_on: bool) -> None:
    sign_out()
    if google_on:
        auth.google_logout()


def menu(db: Database, user: User, google_on: bool) -> None:
    with ui.call_stretch(st.popover, user.name):
        st.caption(user.email)
        with st.form("rename_form"):
            new = st.text_input("Full name (printed on certificates)", value=user.name, max_chars=40)
            save = st.form_submit_button("Save name")
        if save:
            try:
                clean = auth.clean_name(new)
                db.rename_user(user.id, clean)
                st.session_state.user = User(user.id, user.email, clean)
            except (auth.AuthError, DatabaseError) as exc:
                st.error(str(exc))
            else:
                st.rerun()
        st.button("Sign out", key="signout_btn", on_click=_sign_out_cb, args=(google_on,))
        with st.expander("Delete my account"):
            st.write("Permanently deletes your account, progress and certificates. This cannot be undone.")
            sure = st.checkbox("I understand", key="delete_confirm")
            if st.button("Delete everything", key="delete_btn", disabled=not sure):
                try:
                    db.delete_user(user.id)
                except DatabaseError as exc:
                    st.error(str(exc))
                else:
                    _sign_out_cb(google_on)
