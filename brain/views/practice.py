"""Practice: unlimited, never-repeating questions with instant feedback."""
from __future__ import annotations

import random

import streamlit as st

from .. import config, engine, subjects, ui
from ..database import Database, DatabaseError, User

TONE = {"Easy": "ok", "Medium": "brand", "Hard": "bad"}


def _start_live(db: Database, user: User) -> None:
    """Start button callback: read the live widget values (not values frozen at render time)."""
    ss = st.session_state
    subject = ss.get("prac_subject") or subjects.SUBJECTS[0].id
    _start(db, user, subject, ss.get("prac_diff_widget", "Mixed"), list(ss.get(f"prac_topics_{subject}", [])))


def _start(db: Database, user: User, subject: str, difficulty: str, topics: list[str]) -> None:
    try:
        seen = db.seen_ids(user.id, subject)
    except DatabaseError as exc:
        st.session_state.practice_error = str(exc)
        return
    st.session_state.practice = {
        "subject": subject, "difficulty": None if difficulty == "Mixed" else difficulty, "topics": topics or None, "seen": seen, "used": set(),
        "topic_use": {}, "rng": random.Random(), "q": None, "checked": False, "answered": 0, "correct": 0, "xp": 0, "streak": 0, "best_streak": 0,
    }


def _end() -> None:
    st.session_state.practice = None


def _log(db: Database, user: User, p: dict, q, ok: bool, answered: bool) -> None:
    db.log_questions(user.id, [{"qid": q.qid, "subject": q.subject, "topic": q.topic, "difficulty": q.difficulty, "mode": "practice", "correct": ok, "answered": answered}])
    p["seen"].add(q.qid)


def _next(p: dict) -> None:
    p["q"], p["checked"] = None, False


def _check(db: Database, user: User, p: dict) -> None:
    q = p["q"]
    chosen = st.session_state.get(f"opt_{q.qid}")
    if chosen is None:
        return
    ok = chosen == q.answer_index
    try:
        _log(db, user, p, q, ok, True)
    except DatabaseError as exc:
        st.session_state.practice_error = str(exc)
    p["checked"], p["last_ok"] = True, ok
    p["answered"] += 1
    p["correct"] += int(ok)
    p["streak"] = p["streak"] + 1 if ok else 0
    p["best_streak"] = max(p["best_streak"], p["streak"])
    p["xp"] += config.XP_PER_CORRECT[q.difficulty] if ok else 0


def _skip(db: Database, user: User, p: dict) -> None:
    try:
        _log(db, user, p, p["q"], False, False)
    except DatabaseError as exc:
        st.session_state.practice_error = str(exc)
    p["streak"] = 0
    _next(p)


def _setup(db: Database, user: User) -> None:
    ui.page_header("Practice", "Unlimited questions. You will never see the same one twice.")
    ids = [s.id for s in subjects.SUBJECTS]
    default = st.session_state.get("pick_subject") or ids[0]
    sid = st.selectbox("Subject", ids, index=ids.index(default) if default in ids else 0, format_func=lambda i: subjects.get(i).name, key="prac_subject")
    sub = subjects.get(sid)
    difficulty = ui.choice("Difficulty", ("Mixed", "Easy", "Medium", "Hard"), key="prac_diff", default="Mixed")
    topics = st.multiselect("Topics (leave empty for all)", list(sub.topics), key=f"prac_topics_{sid}")
    try:
        seen = len(db.seen_ids(user.id, sid))
    except DatabaseError:
        seen = 0
    cap = engine.capacity(sid)
    ui.card_grid([ui.card("You have solved", f"{seen:,}", f"questions in {sub.code}"), ui.card("Curated questions", str(cap["bank"]), "hand-written theory"),
                  ui.card("Generators", str(cap["generators"]), "unlimited fresh variants", "brand")], cols=3)
    if st.session_state.get("practice_error"):
        st.error(st.session_state.pop("practice_error"))
    ui.call_stretch(st.button, "Start practising", type="primary", key="prac_start", on_click=_start_live, args=(db, user))


def _run(db: Database, user: User) -> None:
    p = st.session_state.practice
    sub = subjects.get(p["subject"])
    if p["q"] is None:
        try:
            p["q"] = engine.next_question(p["subject"], p["rng"], difficulty=p["difficulty"], topics=p["topics"], seen=p["seen"], used=p["used"], topic_use=p["topic_use"])
        except engine.Exhausted:
            ui.empty_state("You have seen every available question here", "Try another subject, topic or difficulty.")
            ui.call_stretch(st.button, "Back to setup", key="prac_back", on_click=_end)
            return
        p["used"].add(p["q"].qid)
    q = p["q"]

    top, side = st.columns([4, 1.4], vertical_alignment="center")
    with top:
        ui.page_header(sub.name, "Practice mode")
    with side:
        ui.call_stretch(st.button, "End session", key="prac_end", on_click=_end)
    acc = p["correct"] / p["answered"] * 100 if p["answered"] else 0
    ui.card_grid([ui.card("Solved", str(p["answered"]), "this session"), ui.card("Accuracy", f"{acc:.0f}%" if p["answered"] else "--", "", "ok" if p["answered"] else ""),
                  ui.card("Streak", str(p["streak"]), f"best {p['best_streak']}", "amber"), ui.card("XP earned", f"+{p['xp']}", "", "brand")], cols=4)

    if st.session_state.get("practice_error"):
        st.error(st.session_state.pop("practice_error"))
    ui.html_block(f'<div class="dbc-q-meta">{ui.badge(q.topic, "brand")}{ui.badge(q.difficulty, TONE[q.difficulty])}{ui.badge("+" + str(config.XP_PER_CORRECT[q.difficulty]) + " XP")}</div>')
    with st.container(border=True):
        st.markdown(q.text)
    with st.container(key="options"):
        st.radio("Choose an answer", list(range(4)), index=None, format_func=lambda i: ui.md_escape(q.options[i]), key=f"opt_{q.qid}",
                 disabled=p["checked"], label_visibility="collapsed")

    if not p["checked"]:
        c1, c2, _ = st.columns([1, 1, 2])
        with c1:
            ui.call_stretch(st.button, "Check answer", type="primary", key="prac_check", on_click=_check, args=(db, user, p), disabled=st.session_state.get(f"opt_{q.qid}") is None)
        with c2:
            ui.call_stretch(st.button, "Skip", key="prac_skip", on_click=_skip, args=(db, user, p))
    else:
        ok = p["last_ok"]
        head = f"Correct! +{config.XP_PER_CORRECT[q.difficulty]} XP" if ok else "Not quite."
        ui.html_block(f'<div class="dbc-feedback {"ok" if ok else "bad"}"><b>{ui.esc(head)}</b>'
                      + ("" if ok else f'The correct answer is: {ui.esc(q.answer)}<br>') + f'{ui.esc(q.explanation)}</div>')
        ui.call_stretch(st.button, "Next question", type="primary", key="prac_next", on_click=_next, args=(p,))


def render(db: Database, user: User) -> None:
    if st.session_state.practice is None:
        _setup(db, user)
    else:
        _run(db, user)
