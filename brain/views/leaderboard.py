"""Leaderboards: XP, subject exams, daily."""
from __future__ import annotations

from datetime import date

import streamlit as st

from .. import subjects, ui
from ..database import Database, DatabaseError, User


def render(db: Database, user: User) -> None:
    ui.page_header("Leaderboard", "Top learners by XP, best exam scores per subject, and today's challenge.")
    board = ui.choice("Board", ("Top learners", "Subject exams", "Today's challenge"), key="lb_board", default="Top learners")
    try:
        if board == "Top learners":
            rows = db.xp_leaderboard()
            if not rows:
                ui.empty_state("No learners ranked yet", "Answer questions to earn XP and appear here."); return
            names = ui.board_labels(rows, user.id)
            data = [{"Rank": i + 1, "Learner": names[i], "XP": r["xp"], "Solved": r["answered"], "Accuracy": r["correct"] / r["answered"] * 100} for i, r in enumerate(rows)]
            ui.show_table(data, column_config={"Accuracy": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100)})
        elif board == "Subject exams":
            sid = st.selectbox("Subject", [s.id for s in subjects.SUBJECTS], format_func=lambda i: subjects.get(i).name, key="lb_subject")
            rows = db.subject_leaderboard(sid)
            if not rows:
                ui.empty_state("No exam scores yet", "Take this subject's exam to set the first score."); return
            names = ui.board_labels(rows, user.id)
            ui.show_table([{"Rank": i + 1, "Learner": names[i], "Best score": r["best"], "Attempts": r["attempts"], "Certified": "Yes" if r["passed"] else "No"} for i, r in enumerate(rows)],
                          column_config={"Best score": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100)})
        else:
            rows = db.daily_leaderboard(date.today().isoformat())
            if not rows:
                ui.empty_state("No scores today", "Play today's challenge to set the first score."); return
            names = ui.board_labels(rows, user.id)
            ui.show_table([{"Rank": i + 1, "Learner": names[i], "Score": f'{r["correct"]}/{r["total"]}', "Time": f'{r["duration_sec"] // 60}m {r["duration_sec"] % 60:02d}s'} for i, r in enumerate(rows)])
    except DatabaseError as exc:
        ui.error_state("The leaderboard could not be loaded", str(exc))
