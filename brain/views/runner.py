"""Timed certification exams and the Daily Challenge (shared runner, grading, review and certificates)."""
from __future__ import annotations

import random
import time
from datetime import date, datetime, timezone

import streamlit as st

from .. import certificates, config, engine, grading, subjects, ui
from ..database import Database, DatabaseError, User
from . import certs


# --------------------------------------------------------------------- start
def start_exam(db: Database, user: User, subject: str) -> None:
    try:
        questions = engine.build_exam(subject, random.Random(), db.seen_ids(user.id, subject))
    except (engine.Exhausted, DatabaseError) as exc:
        st.session_state.runner_error = str(exc)
        return
    _begin("exam", subject, f"{subjects.get(subject).name} exam", questions, config.EXAM_MINUTES * 60, None)


def start_exam_live(db: Database, user: User) -> None:
    """Start button callback: use the subject currently selected in the dropdown."""
    start_exam(db, user, st.session_state.get("exam_subject") or subjects.SUBJECTS[0].id)


def start_daily(db: Database, user: User) -> None:
    try:
        questions = engine.build_daily(date.today(), db.seen_ids(user.id))
    except (engine.Exhausted, DatabaseError) as exc:
        st.session_state.runner_error = str(exc)
        return
    _begin("daily", "mixed", "Daily Challenge", questions, None, date.today().isoformat())


def _begin(mode, subject, title, questions, limit, day) -> None:
    now = time.time()
    st.session_state.test_result = None
    st.session_state.test = {"mode": mode, "subject": subject, "title": title, "questions": questions, "answers": {}, "idx": 0, "confirm": False,
                             "started": now, "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "limit": limit,
                             "deadline": now + limit if limit else None, "day": day}


def _save_answer(i: int, key: str) -> None:
    t = st.session_state.test
    if t is not None:
        t["answers"][i] = st.session_state.get(key)


def _move(delta: int) -> None:
    t = st.session_state.test
    t["idx"] = max(0, min(len(t["questions"]) - 1, t["idx"] + delta))
    t["confirm"] = False


def _jump(key: str) -> None:
    t = st.session_state.test
    t["idx"] = int(st.session_state[key].split()[0][1:]) - 1


def _dismiss() -> None:
    st.session_state.test_result = None


# ------------------------------------------------------------------- finish
def finish(db: Database, user: User, auto: bool = False) -> None:
    t = st.session_state.test
    qs = t["questions"]
    result = grading.evaluate(qs, t["answers"])
    duration = int(min(time.time() - t["started"], t["limit"] or 10 ** 9))
    details = [{"qid": q.qid, "topic": q.topic, "difficulty": q.difficulty, "text": q.text, "options": list(q.options), "answer": q.answer_index,
                "chosen": t["answers"].get(i), "explanation": q.explanation} for i, q in enumerate(qs)]
    rows = [{"qid": q.qid, "subject": q.subject, "topic": q.topic, "difficulty": q.difficulty, "mode": t["mode"],
             "correct": t["answers"].get(i) == q.answer_index, "answered": t["answers"].get(i) is not None} for i, q in enumerate(qs)]
    out = {"mode": t["mode"], "subject": t["subject"], "title": t["title"], "result": result, "details": details, "duration": duration, "auto": auto, "attempt_id": None, "rank": None, "error": None}
    try:
        db.log_questions(user.id, rows)
        out["attempt_id"] = db.save_attempt(user.id, t["mode"], t["subject"], result.total, result.correct, result.percent, result.passed if t["mode"] == "exam" else False,
                                            result.grade if t["mode"] == "exam" else "", t["started_at"], duration, details, t["day"])
        if t["mode"] == "daily":
            board = db.daily_leaderboard(t["day"], 500)
            ids = [r["user_id"] for r in board]
            out["rank"] = (ids.index(user.id) + 1, len(ids)) if user.id in ids else None
    except DatabaseError as exc:
        out["error"] = str(exc)
    st.session_state.test_result = out
    st.session_state.test = None


# ------------------------------------------------------------------- running
@st.fragment(run_every=1)
def _timer(deadline: float) -> None:
    left = int(deadline - time.time())
    if left <= 0:
        st.rerun()
    m, s = divmod(max(left, 0), 60)
    ui.html_block(f'<div class="dbc-label" style="color:var(--muted);font-size:.82rem">Time left</div><div class="dbc-timer {"warn" if left <= 120 else ""}">{m:02d}:{s:02d}</div>')


def _running(db: Database, user: User) -> None:
    t = st.session_state.test
    if t["deadline"] and time.time() >= t["deadline"]:
        finish(db, user, auto=True)
        st.rerun()
    qs, idx = t["questions"], t["idx"]
    q = qs[idx]
    answered = sum(1 for i in range(len(qs)) if t["answers"].get(i) is not None)

    head, timer = st.columns([3, 1], vertical_alignment="center")
    with head:
        ui.page_header(t["title"], f"Question {idx + 1} of {len(qs)}. {answered} answered.")
    with timer:
        if t["deadline"]:
            _timer(t["deadline"])
    cells = "".join(f'<span class="{"done" if t["answers"].get(i) is not None else ""} {"cur" if i == idx else ""}">{i + 1}</span>' for i in range(len(qs)))
    ui.html_block(f'<div class="dbc-palette">{cells}</div>')

    sub_badge = ui.badge(subjects.get(q.subject).name, "brand") if t["mode"] == "daily" else ""
    ui.html_block(f'<div class="dbc-q-meta">{sub_badge}{ui.badge(q.topic)}{ui.badge(q.difficulty, {"Easy": "ok", "Medium": "brand", "Hard": "bad"}[q.difficulty])}</div>')
    with st.container(border=True):
        st.markdown(q.text)
    key = f"ex_{idx}_{q.qid}"
    with st.container(key="options"):
        st.radio("Choose an answer", list(range(4)), index=t["answers"].get(idx), format_func=lambda i: ui.md_escape(q.options[i]), key=key,
                 label_visibility="collapsed", on_change=_save_answer, args=(idx, key))

    c1, c2, c3, c4 = st.columns([1, 1, 1.4, 1.6], vertical_alignment="bottom")
    with c1:
        ui.call_stretch(st.button, "Previous", key="ex_prev", on_click=_move, args=(-1,), disabled=idx == 0)
    with c2:
        ui.call_stretch(st.button, "Next", key="ex_next", on_click=_move, args=(1,), disabled=idx == len(qs) - 1)
    with c3:
        labels = [f"Q{i + 1} {'(answered)' if t['answers'].get(i) is not None else ''}".strip() for i in range(len(qs))]
        jk = f"jump_{idx}"
        st.selectbox("Jump to", labels, index=idx, key=jk, on_change=_jump, args=(jk,), label_visibility="collapsed")
    with c4:
        if ui.call_stretch(st.button, "Submit " + ("exam" if t["mode"] == "exam" else "answers"), type="primary", key="ex_submit"):
            if answered < len(qs):
                t["confirm"] = True
                st.rerun()
            finish(db, user)
            st.rerun()
    if t["confirm"]:
        st.warning(f"You have {len(qs) - answered} unanswered question(s). Unanswered questions score zero. Submit anyway?")
        y, n = st.columns(2)
        with y:
            if ui.call_stretch(st.button, "Yes, submit now", type="primary", key="ex_yes"):
                finish(db, user)
                st.rerun()
        with n:
            ui.call_stretch(st.button, "Keep working", key="ex_no", on_click=_move, args=(0,))


# -------------------------------------------------------------------- result
def _result(db: Database, user: User) -> None:
    r = st.session_state.test_result
    res = r["result"]
    exam = r["mode"] == "exam"
    tone = "pass" if (res.passed if exam else res.percent >= 50) else "fail"
    if exam:
        title = f"Passed with Grade {res.grade} ({res.remark})" if res.passed else "Not passed this time"
        note = (f"You scored {res.correct} of {res.total} marks. Pass mark is {config.PASS_PERCENT:.0f}%." if not res.passed
                else f"{res.correct} of {res.total} marks. Your certificate is ready to download.")
    else:
        title = "Daily Challenge complete"
        note = f"{res.correct} of {res.total} correct." + (f" Today's rank: #{r['rank'][0]} of {r['rank'][1]}." if r["rank"] else "")
    if r["auto"]:
        note += " Time ran out, so the exam was submitted automatically."
    ui.html_block(f'<div class="dbc-result {tone}"><div><div class="dbc-pct">{res.percent:.0f}%</div><div style="font-weight:800;font-size:1.25rem;margin-top:6px">{ui.esc(title)}</div></div>'
                  f'<div class="note">{ui.esc(note)}</div></div>')
    if r["error"]:
        st.warning(f"Your result could not be saved. {r['error']}")
    mm, ss = divmod(r["duration"], 60)
    ui.card_grid([ui.card("Marks", f"{res.correct}/{res.total}", "", "ok" if tone == "pass" else "bad"), ui.card("Percentage", f"{res.percent:.1f}%"),
                  ui.card("Unanswered", str(res.unanswered)), ui.card("Time taken", f"{mm}m {ss:02d}s")], cols=4)

    if exam and res.passed and r["attempt_id"]:
        att = db.get_attempt(r["attempt_id"])
        code = certificates.certificate_code(att["id"], att["subject"], att["percent"])
        ui.html_block(f'<div class="dbc-card ok" style="margin-bottom:8px"><div class="dbc-label">Certificate unlocked</div><div class="dbc-value" style="font-size:1.1rem">{ui.esc(subjects.get(r["subject"]).name)}</div>'
                      f'<div class="dbc-sub">ID {ui.esc(code)}. Approved and signed by {ui.esc(config.FOUNDER_NAME)}, {ui.esc(config.FOUNDER_TITLE)}.</div></div>')
        certs.download_buttons(att, user.name, key=f"res_{att['id']}")

    ui.section_title("Topic breakdown")
    rows = []
    for topic, (ok, total) in sorted(res.per_topic.items(), key=lambda kv: kv[1][0] / kv[1][1]):
        pct = ok / total
        tone_c = "var(--ok)" if pct >= 0.7 else "var(--amber)" if pct >= 0.5 else "var(--bad)"
        rows.append(f'<div style="margin-bottom:10px"><div style="display:flex;justify-content:space-between;font-size:.9rem"><span>{ui.esc(topic)}</span><span style="color:var(--muted)">{ok}/{total}</span></div>{ui.progress_bar(pct, tone_c)}</div>')
    ui.html_block("".join(rows))

    ui.section_title("Review your answers")
    for i, d in enumerate(r["details"]):
        chosen = d["chosen"]
        ok = chosen == d["answer"]
        label = f"Q{i + 1}. {'Correct' if ok else ('Unanswered' if chosen is None else 'Wrong')}  -  {d['topic']}"
        with st.expander(label):
            st.markdown(d["text"])
            st.markdown(f"**Your answer:** {ui.md_escape(d['options'][chosen]) if chosen is not None else 'Not answered'}")
            st.markdown(f"**Correct answer:** {ui.md_escape(d['options'][d['answer']])}")
            st.caption(d["explanation"])

    c1, c2 = st.columns(2)
    with c1:
        if exam:
            ui.call_stretch(st.button, "Retake with new questions" if not res.passed else "Take it again for a better score", type="primary", key="res_retake",
                            on_click=start_exam, args=(db, user, r["subject"]))
    with c2:
        ui.call_stretch(st.button, "Done", key="res_done", on_click=_dismiss)


# ---------------------------------------------------------------------- pages
def render_exam(db: Database, user: User) -> None:
    t = st.session_state.test
    if t and t["mode"] == "exam":
        _running(db, user); return
    if t:
        ui.empty_state("A Daily Challenge is in progress", "Finish it first, or continue it from the Daily page.")
        ui.call_stretch(st.button, "Go to Daily", key="ex_to_daily", on_click=ui.go, args=("Daily",)); return
    r = st.session_state.test_result
    if r and r["mode"] == "exam":
        _result(db, user); return

    ui.page_header("Certification exam", "Prove your skills in a timed exam and earn a signed certificate for the subject.")
    ids = [s.id for s in subjects.SUBJECTS]
    default = st.session_state.get("pick_subject") or ids[0]
    sid = st.selectbox("Subject", ids, index=ids.index(default) if default in ids else 0, format_func=lambda i: subjects.get(i).name, key="exam_subject")
    sub = subjects.get(sid)
    try:
        best = db.best_exams(user.id).get(sid)
    except DatabaseError as exc:
        ui.error_state("Exam details could not be loaded", str(exc)); return
    ui.card_grid([ui.card("Questions", str(config.EXAM_QUESTIONS), f"{config.EXAM_BLUEPRINT['Easy']} easy, {config.EXAM_BLUEPRINT['Medium']} medium, {config.EXAM_BLUEPRINT['Hard']} hard"),
                  ui.card("Time limit", f"{config.EXAM_MINUTES} min", "auto-submits at zero"),
                  ui.card("Pass mark", f"{config.PASS_PERCENT:.0f}%", "1 mark per question", "ok"),
                  ui.card("Your best", f"{best['percent']:.0f}%" if best else "--", ("Certified" if best and best["passed"] else "Not passed yet") if best else "No attempts", "brand" if best else "")], cols=4)
    ui.html_block('<div class="dbc-card" style="margin-bottom:12px"><b>Rules</b><div class="dbc-sub" style="line-height:1.7">Every question is brand new to you. There is no negative marking. '
                  'You can move between questions and change answers until you submit. Grades: A+ 90%+, A 80%+, B+ 70%+, B 60%+. Retakes always use new questions.</div></div>')
    if st.session_state.get("runner_error"):
        st.error(st.session_state.pop("runner_error"))
    ui.call_stretch(st.button, f"Start the {sub.code} exam", type="primary", key="exam_start", on_click=start_exam_live, args=(db, user))


def render_daily(db: Database, user: User) -> None:
    t = st.session_state.test
    if t and t["mode"] == "daily":
        _running(db, user); return
    if t:
        ui.empty_state("An exam is in progress", "Finish it first, or continue it from the Exam page.")
        ui.call_stretch(st.button, "Go to Exam", key="dl_to_exam", on_click=ui.go, args=("Exam",)); return
    r = st.session_state.test_result
    if r and r["mode"] == "daily":
        _result(db, user); return

    today = date.today()
    ui.page_header("Daily Challenge", f"{today.strftime('%A, %B %d')}. {config.DAILY_QUESTIONS} mixed-subject questions, the same set for every learner.")
    try:
        done = db.daily_attempt(user.id, today.isoformat())
        board = db.daily_leaderboard(today.isoformat(), 10)
    except DatabaseError as exc:
        ui.error_state("The Daily Challenge could not be loaded", str(exc)); return
    if done:
        ui.card_grid([ui.card("Your score today", f"{done['correct']}/{done['total']}", "completed", "ok"), ui.card("Time", f"{done['duration_sec'] // 60}m {done['duration_sec'] % 60:02d}s")], cols=2)
        st.caption("One scored attempt per day. Come back tomorrow for a new set.")
    else:
        ui.card_grid([ui.card("Questions", str(config.DAILY_QUESTIONS), "mixed subjects", "brand"), ui.card("Time limit", "None", "your time is recorded")], cols=2)
        if st.session_state.get("runner_error"):
            st.error(st.session_state.pop("runner_error"))
        ui.call_stretch(st.button, "Start today's challenge", type="primary", key="daily_start", on_click=start_daily, args=(db, user))
    ui.section_title("Today's board")
    if not board:
        ui.empty_state("Nobody has played yet", "Set the first score of the day.")
    else:
        names = ui.board_labels(board, user.id)
        ui.show_table([{"Rank": i + 1, "Learner": names[i], "Score": f"{b['correct']}/{b['total']}", "Time": f"{b['duration_sec'] // 60}m {b['duration_sec'] % 60:02d}s"} for i, b in enumerate(board)])
