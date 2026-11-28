"""Short branded boot screen shown once per session."""
from __future__ import annotations

import time

import streamlit as st

from . import config


def show(load_database):
    seconds = config.SPLASH_SECONDS
    holder = st.empty()
    started = time.monotonic()
    if seconds > 0:
        holder.markdown(
            f'<div class="dbc-splash" style="--splash:{seconds}s;--step:{seconds / 3:.2f}s"><div class="dbc-splash-inner"><div class="dbc-logo">DBC</div>'
            f'<div class="dbc-splash-title">{config.APP_NAME}</div><div class="dbc-splash-tag">{config.APP_TAGLINE}</div><div class="dbc-splash-bar"><i></i></div>'
            '<div class="dbc-splash-steps"><span>Connecting to your account</span><span>Loading 11 subjects</span><span>Preparing fresh questions</span></div></div>'
            f'<div class="dbc-splash-by">{config.FOUNDER_TITLE} <b>{config.FOUNDER_NAME}</b></div></div>', unsafe_allow_html=True)
    db = None
    try:
        db = load_database()
        db.platform_stats()
    except Exception:
        db = None
    remaining = seconds - (time.monotonic() - started)
    if remaining > 0:
        time.sleep(remaining)
    holder.empty()
    return db
