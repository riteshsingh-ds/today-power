"""Session-state helpers."""
from __future__ import annotations

import streamlit as st

from .database import User

_DEFAULTS = {
    "user": None,        # User | None
    "booted": False,     # splash shown
    "practice": None,    # dict: practice session
    "test": None,        # dict: running exam / daily session
    "test_result": None, # dict: finished exam / daily result (shown until dismissed)
    "nav": "Home",
    "pick_subject": None,
}


def init_state() -> None:
    for k, v in _DEFAULTS.items():
        if k not in st.session_state:
            st.session_state[k] = v


def current_user():
    return st.session_state.user


def set_user(user: User) -> None:
    st.session_state.user = user
    reset_sessions()


def reset_sessions() -> None:
    st.session_state.practice = None
    st.session_state.test = None
    st.session_state.test_result = None


def sign_out() -> None:
    st.session_state.user = None
    reset_sessions()
