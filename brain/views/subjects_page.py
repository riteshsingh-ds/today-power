"""Subject catalogue (LeetCode-style problem sets)."""
from __future__ import annotations

import streamlit as st

from .. import config, engine, subjects, ui
from ..database import Database, DatabaseError, User
from .home import _go_exam, _go_practice


def render(db: Database, user: User) -> None:
    ui.page_header("Subjects", "Choose a subject to practise unlimited questions or take its certification exam.")
    try:
        summary = db.subject_summary(user.id)
        best = db.best_exams(user.id)
        passed = {p["subject"]: p for p in db.passed_exams(user.id)}
    except DatabaseError as exc:
        ui.error_state("Subjects could not be loaded", str(exc))
        return

    for i in range(0, len(subjects.SUBJECTS), 3):
        cols = st.columns(3)
        for col, s in zip(cols, subjects.SUBJECTS[i:i + 3]):
            stat = summary.get(s.id, {"answered": 0, "correct": 0})
            cap = engine.capacity(s.id)
            acc = stat["correct"] / stat["answered"] if stat["answered"] else 0
            if s.id in passed:
                status = f'<span class="dbc-badge ok">Certified {passed[s.id]["grade"]} ({passed[s.id]["percent"]:.0f}%)</span>'
            elif s.id in best:
                status = f'<span class="dbc-badge bad">Best {best[s.id]["percent"]:.0f}%, need {config.PASS_PERCENT:.0f}%</span>'
            else:
                status = '<span class="dbc-badge">No exam yet</span>'
            with col:
                ui.html_block(
                    f'<div class="dbc-subject" style="--c:{s.color}"><span class="code">{ui.esc(s.code)}</span><h4>{ui.esc(s.name)}</h4><p>{ui.esc(s.blurb)}</p>'
                    f'{ui.progress_bar(acc, s.color)}<div class="meta"><span>{stat["answered"]} solved</span><span>{acc * 100:.0f}% accuracy</span></div>'
                    f'<div class="meta"><span>{len(s.topics)} topics</span><span>Unlimited + {cap["bank"]} curated</span></div><div style="margin-top:10px">{status}</div></div>')
                b1, b2 = st.columns(2)
                with b1:
                    ui.call_stretch(st.button, "Practise", type="primary", key=f"sub_p_{s.id}", on_click=_go_practice, args=(s.id,))
                with b2:
                    ui.call_stretch(st.button, "Exam", key=f"sub_e_{s.id}", on_click=_go_exam, args=(s.id,))
