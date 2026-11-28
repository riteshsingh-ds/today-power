"""Progress: XP, subject accuracy, topic mastery and exam history."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import config, progress, subjects, ui
from ..database import Database, DatabaseError, User
from ..progress import level_info
from ..views.certs import local_time


def render(db: Database, user: User) -> None:
    ui.page_header("Progress", "Your accuracy by subject and topic, and every test you have taken.")
    try:
        summary = db.subject_summary(user.id)
        diffs = db.difficulty_summary(user.id)
        xp = db.total_xp(user.id)
        stamps = db.activity_stamps(user.id)
        attempts = db.attempts(user.id)
    except DatabaseError as exc:
        ui.error_state("Progress could not be loaded", str(exc))
        return
    answered = sum(v["answered"] for v in summary.values())
    if answered == 0 and not attempts:
        ui.empty_state("Nothing to show yet", "Solve a few practice questions and your progress will appear here.")
        ui.call_stretch(st.button, "Start practising", type="primary", key="prog_go", on_click=ui.go, args=("Practice",))
        return
    lvl = level_info(xp)
    current, best = progress.streaks(progress.local_days(stamps))
    correct = sum(v["correct"] for v in summary.values())
    ui.card_grid([ui.card("Level", f"{lvl.level}", lvl.title, "brand"), ui.card("XP", f"{xp:,}", f"{lvl.ceiling - xp} to next level"),
                  ui.card("Streak", f"{current}", f"Best {best} days", "amber"), ui.card("Solved", f"{answered:,}"),
                  ui.card("Accuracy", f"{correct / answered * 100:.0f}%" if answered else "--", "", "ok")], cols=5)

    ui.section_title("By difficulty")
    ui.card_grid([ui.card(d, f"{diffs[d]['correct'] / diffs[d]['answered'] * 100:.0f}%" if d in diffs else "--",
                          f"{diffs[d]['answered']} solved" if d in diffs else "not attempted") for d in config.DIFFICULTIES], cols=3)

    ui.section_title("By subject")
    rows = []
    for s in subjects.SUBJECTS:
        st_ = summary.get(s.id)
        pct = st_["correct"] / st_["answered"] if st_ else 0
        rows.append(f'<div style="margin-bottom:12px"><div style="display:flex;justify-content:space-between"><span><b>{ui.esc(s.code)}</b> {ui.esc(s.name)}</span>'
                    f'<span style="color:var(--muted)">{st_["answered"] if st_ else 0} solved, {pct * 100:.0f}%</span></div>{ui.progress_bar(pct, s.color)}</div>')
    ui.html_block("".join(rows))

    ui.section_title("Topic mastery")
    sid = st.selectbox("Subject", [s.id for s in subjects.SUBJECTS], format_func=lambda i: subjects.get(i).name, key="prog_subject")
    try:
        topics = db.topic_summary(user.id, sid)
    except DatabaseError as exc:
        st.error(str(exc)); return
    if not topics:
        st.caption("No answers in this subject yet.")
    else:
        sub = subjects.get(sid)
        out = []
        for t in sorted(topics, key=lambda k: topics[k]["correct"] / topics[k]["answered"]):
            v = topics[t]; pct = v["correct"] / v["answered"]
            tone = "var(--ok)" if pct >= 0.75 else "var(--amber)" if pct >= 0.5 else "var(--bad)"
            out.append(f'<div style="margin-bottom:10px"><div style="display:flex;justify-content:space-between;font-size:.9rem"><span>{ui.esc(t)}</span>'
                       f'<span style="color:var(--muted)">{v["correct"]}/{v["answered"]} ({pct * 100:.0f}%)</span></div>{ui.progress_bar(pct, tone)}</div>')
        ui.html_block("".join(out))
        st.caption("Sorted from weakest to strongest. Practise the red topics first.")

    if attempts:
        ui.section_title("Exam and daily history")
        df = pd.DataFrame([{"Date": local_time(a["finished_at"]), "Type": "Exam" if a["mode"] == "exam" else "Daily",
                            "Subject": subjects.get(a["subject"]).name if a["subject"] in subjects.BY_ID else "Mixed",
                            "Score": f'{a["correct"]}/{a["total"]}', "Percent": a["percent"],
                            "Result": ("Passed " + a["grade"]) if a["passed"] else ("Not passed" if a["mode"] == "exam" else "-"),
                            "Time": f'{a["duration_sec"] // 60}m {a["duration_sec"] % 60:02d}s'} for a in attempts])
        ui.show_table(df, column_config={"Percent": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100)})
