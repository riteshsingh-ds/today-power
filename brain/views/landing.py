"""Public landing page for visitors who are not signed in."""
from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st

from .. import certificates, config, engine, subjects, ui
from ..database import Database, DatabaseError
from . import account

FAQ = (
    ("Is Daily Brain Challenge free?", "Yes. Unlimited practice, the Daily Challenge and certification exams are free to use."),
    ("Will I ever see the same question twice?", "No. Every question you see is recorded, and the platform only serves questions you have never seen. Most questions are generated on the fly, so the supply never runs out."),
    ("How do the certificates work?", f"Each subject has a {config.EXAM_QUESTIONS}-question timed exam. Score {config.PASS_PERCENT:.0f}% or more to pass and download a certificate with your percentage, grade, a QR code and a signed ID that anyone can verify."),
    ("Can I retake an exam?", "Yes, as often as you like. Every attempt uses brand-new questions, and your best result counts."),
    ("Which subjects are covered?", "Eleven subjects for BTech CSE with Data Science: Python, DSA, DBMS & SQL, Statistics, Data Science using R, Machine Learning, Engineering Mathematics, Operating Systems, Computer Networks, Aptitude and Digital Logic."),
)
STEPS = (("01", "Choose a subject", "Pick any of the 11 subjects and the topics you want to practise."),
         ("02", "Practise without limits", "Get instant feedback and explanations on fresh questions every time."),
         ("03", "Get certified", "Pass the timed exam with 60% or more and download your signed certificate."))


@st.cache_data(show_spinner=False)
def _sample_certificate() -> bytes:
    att = {"subject": "dsa", "percent": 86.0, "correct": 17, "total": 20, "grade": "A", "duration_sec": 1264,
           "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    return certificates.certificate_png(att, "Your Name Here", "DBC-00000-DSA-086-SAMPLE")


def _preview() -> None:
    ui.html_block(
        '<div class="lp-preview-wrap"><div class="lp-preview">'
        '<div class="top"><span class="dbc-badge brand">Data Structures &amp; Algorithms</span><span class="dbc-badge">Medium</span></div>'
        '<div class="q">A stack starts empty. Operations: push(7), push(3), pop(), push(9). What is the top element now?</div>'
        '<div class="lp-opt">3</div><div class="lp-opt right">9</div><div class="lp-opt">7</div><div class="lp-opt">4</div>'
        '</div><div class="lp-float one"><b>Never repeats</b><span>Every question is new to you</span></div>'
        '<div class="lp-float two"><b>86% - Grade A</b><span>Certificate unlocked</span></div></div>')


def _stats(db: Database) -> None:
    try:
        s = db.platform_stats()
    except DatabaseError:
        return
    if s["answered"] == 0 and s["users"] == 0:
        ui.html_block('<div class="lp-strip" style="display:block;text-align:center;padding:18px;color:var(--muted)">Be among the first learners on the platform.</div>')
        return
    cells = ((f'{s["users"]:,}', "learners"), (f'{s["answered"]:,}', "questions answered"), (f'{s["exams"]:,}', "exams taken"), (f'{s["certificates"]:,}', "certificates issued"))
    ui.html_block('<div class="lp-strip">' + "".join(f'<div><b>{v}</b><span>{l}</span></div>' for v, l in cells) + "</div>")


def _heading(title: str, sub: str = "") -> None:
    ui.html_block(f'<div class="lp-heading"><div class="t">{ui.esc(title)}</div>{f"<p>{ui.esc(sub)}</p>" if sub else ""}</div>')


def render(db: Database, google_on: bool) -> None:
    _, main, _ = st.columns([0.3, 6, 0.3])
    with main:
        ui.html_block(f'<div class="dbc-brand"><div class="dbc-logo">DBC</div><div><div class="dbc-title">{config.APP_NAME}</div></div></div>')
        left, right = st.columns([1.1, 1], gap="large", vertical_alignment="center")
        with left:
            ui.html_block('<div class="lp-pill">Free for BTech CSE &amp; Data Science students</div>'
                          '<div class="lp-h1"><span>Practise unlimited.</span><span class="hl">Get certified.</span><span>Every subject.</span></div>'
                          '<p class="lp-sub">Eleven subjects, thousands of fresh questions that never repeat, instant explanations and timed exams that earn you a signed certificate with your percentage.</p>')
            account.auth_panel(db, google_on)
        with right:
            _preview()
        _stats(db)

        _heading("Eleven subjects. One platform.", "Pick a subject like you would on a coding platform and start solving.")
        cards = []
        for s in subjects.SUBJECTS:
            cap = engine.capacity(s.id)
            cards.append(f'<div class="dbc-subject" style="--c:{s.color}"><span class="code">{ui.esc(s.code)}</span><h4>{ui.esc(s.name)}</h4>'
                         f'<p>{ui.esc(s.blurb)}</p><div class="meta"><span>{len(s.topics)} topics</span><span>Unlimited questions</span></div></div>')
        for i in range(0, len(cards), 3):
            cols = st.columns(3)
            for col, card in zip(cols, cards[i:i + 3]):
                with col:
                    ui.html_block(card)

        cert_col, text_col = st.columns([1.5, 1], gap="large", vertical_alignment="center")
        with cert_col:
            ui.call_stretch(st.image, _sample_certificate())
        with text_col:
            ui.html_block(
                '<div class="lp-pill">Verifiable certificates</div><div class="lp-h1" style="font-size:2rem;margin:14px 0 10px">A certificate for every subject you pass</div>'
                f'<p class="lp-sub" style="font-size:1rem">Each certificate shows your percentage, marks, grade and the skills assessed, signed by {ui.esc(config.FOUNDER_NAME)}, {ui.esc(config.FOUNDER_TITLE)}.</p>'
                f'<div class="dbc-chips"><span class="dbc-badge ok">Pass mark {config.PASS_PERCENT:.0f}%</span><span class="dbc-badge">{config.EXAM_QUESTIONS} questions</span>'
                f'<span class="dbc-badge">{config.EXAM_MINUTES} minutes</span><span class="dbc-badge brand">QR verification</span></div>')

        _heading("How it works")
        ui.html_block('<div class="dbc-grid cols-3">' + "".join(
            f'<div class="dbc-card"><div class="dbc-value brand" style="color:var(--brand);font-size:1.2rem">{n}</div><div style="font-weight:800;margin-top:4px">{ui.esc(t)}</div>'
            f'<div class="dbc-sub">{ui.esc(b)}</div></div>' for n, t, b in STEPS) + "</div>")

        _heading("Questions, answered")
        for q, a in FAQ:
            with st.expander(q):
                st.write(a)
        ui.html_block(f'<div class="dbc-footer"><div><b>{config.APP_NAME}</b> &middot; {config.APP_TAGLINE}</div>'
                      f'<div>{config.FOUNDER_TITLE}: <b>{ui.esc(config.FOUNDER_NAME)}</b></div></div>')
