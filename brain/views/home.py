"""Signed-in dashboard."""
from __future__ import annotations

from datetime import date

import streamlit as st

from .. import config, engine, progress, subjects, ui
from ..database import Database, DatabaseError, User


def _go_practice(sid: str) -> None:
    st.session_state.pick_subject = sid
    ui.go("Practice")


def _go_exam(sid: str) -> None:
    st.session_state.pick_subject = sid
    ui.go("Exam")


def render(db: Database, user: User) -> None:
    try:
        summary = db.subject_summary(user.id)
        xp = db.total_xp(user.id)
        best = db.best_exams(user.id)
        passed = db.passed_exams(user.id)
        stamps = db.activity_stamps(user.id)
        daily = db.daily_attempt(user.id, date.today().isoformat())
        last = db.last_subject(user.id)
    except DatabaseError as exc:
        ui.error_state("Your dashboard could not be loaded", str(exc))
        return

    answered = sum(v["answered"] for v in summary.values())
    correct = sum(v["correct"] for v in summary.values())
    level = progress.level_info(xp)
    current, longest = progress.streaks(progress.local_days(stamps))
    certified = {p["subject"] for p in passed}

    ui.page_header(f"Welcome back, {user.name.split()[0]}", "Pick up where you left off, or start something new.")
    ui.card_grid([
        ui.card("Level", str(level.level), level.title, "brand"),
        ui.card("Day streak", str(current), f"Best {longest} days", "amber"),
        ui.card("Questions solved", f"{answered:,}", "never repeated"),
        ui.card("Accuracy", f"{correct / answered * 100:.0f}%" if answered else "--", f"{correct:,} correct", "ok" if answered else ""),
        ui.card("Certificates", f"{len(certified)}/{len(subjects.SUBJECTS)}", "subjects certified"),
    ], cols=5)
    ui.html_block(f'<div class="dbc-sub" style="color:var(--muted);margin-top:-8px">{level.xp - level.floor} / {level.ceiling - level.floor} XP to level {level.level + 1}</div>'
                  + ui.progress_bar(level.progress))

    left, right = st.columns([1.3, 1], gap="large")
    with left:
        ui.section_title("Continue learning")
        sid = last or "python"
        sub = subjects.get(sid)
        stat = summary.get(sid, {"answered": 0, "correct": 0})
        acc = f"{stat['correct'] / stat['answered'] * 100:.0f}% accuracy" if stat["answered"] else "Not started"
        ui.html_block(f'<div class="dbc-subject" style="--c:{sub.color}"><span class="code">{ui.esc(sub.code)}</span><h4>{ui.esc(sub.name)}</h4>'
                      f'<p>{ui.esc(sub.blurb)}</p><div class="meta"><span>{stat["answered"]} solved</span><span>{acc}</span></div></div>')
        c1, c2 = st.columns(2)
        with c1:
            ui.call_stretch(st.button, "Practise", type="primary", key="home_practice", on_click=_go_practice, args=(sid,))
        with c2:
            ui.call_stretch(st.button, "Take the exam", key="home_exam", on_click=_go_exam, args=(sid,))

        ready = [s for s in subjects.SUBJECTS if s.id not in certified and summary.get(s.id, {}).get("answered", 0) >= 20
                 and summary[s.id]["correct"] / summary[s.id]["answered"] >= 0.65]
        if ready:
            ui.section_title("Ready for certification", "You practise well here. Time to prove it.")
            for s in ready[:2]:
                ui.html_block(f'<div class="dbc-card" style="margin-bottom:8px;border-left:4px solid {s.color}"><b>{ui.esc(s.name)}</b>'
                              f'<div class="dbc-sub">{summary[s.id]["correct"] / summary[s.id]["answered"] * 100:.0f}% accuracy over {summary[s.id]["answered"]} questions</div></div>')
                ui.call_stretch(st.button, f"Take the {s.code} exam", key=f"home_ready_{s.id}", on_click=_go_exam, args=(s.id,))
    with right:
        ui.section_title("Daily challenge")
        if daily:
            ui.html_block(f'<div class="dbc-card ok"><div class="dbc-label">Today</div><div class="dbc-value">{daily["correct"]}/{daily["total"]}</div><div class="dbc-sub">Completed. Come back tomorrow.</div></div>')
        else:
            ui.html_block(f'<div class="dbc-card brand"><div class="dbc-label">Today</div><div class="dbc-value">{config.DAILY_QUESTIONS} questions</div><div class="dbc-sub">Mixed subjects. Same set for everyone.</div></div>')
            ui.call_stretch(st.button, "Play today's challenge", type="primary", key="home_daily", on_click=ui.go, args=("Daily",))
        ui.section_title("Your subjects")
        rows = []
        for s in subjects.SUBJECTS:
            st_ = summary.get(s.id)
            if not st_:
                continue
            pct = st_["correct"] / st_["answered"]
            rows.append(f'<div style="margin-bottom:10px"><div style="display:flex;justify-content:space-between;font-size:.88rem"><span>{ui.esc(s.name)}</span>'
                        f'<span style="color:var(--muted)">{st_["answered"]} solved, {pct * 100:.0f}%</span></div>{ui.progress_bar(pct, s.color)}</div>')
        ui.html_block("".join(rows) if rows else '<div class="dbc-empty-body">Solve a few questions to see your subject progress here.</div>')
    ui.html_block(f'<div class="dbc-footer"><div><b>{config.APP_NAME}</b> &middot; {config.APP_TAGLINE}</div><div>{config.FOUNDER_TITLE}: <b>{ui.esc(config.FOUNDER_NAME)}</b></div></div>')
