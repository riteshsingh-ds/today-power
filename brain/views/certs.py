"""Certificates: downloads, public verification."""
from __future__ import annotations

from datetime import datetime

import streamlit as st

from .. import certificates, config, subjects, ui
from ..database import Database, DatabaseError, User
from .home import _go_exam


def local_time(stamp: str) -> datetime:
    try:
        return datetime.fromisoformat(stamp).astimezone().replace(tzinfo=None)
    except ValueError:
        return datetime.now()


@st.cache_data(show_spinner=False, max_entries=128)
def cert_bytes(att_id: int, subject: str, percent: float, correct: int, total: int, grade: str, finished_at: str, duration: int, holder: str, fmt: str) -> bytes:
    att = {"subject": subject, "percent": percent, "correct": correct, "total": total, "grade": grade, "finished_at": finished_at, "duration_sec": duration}
    code = certificates.certificate_code(att_id, subject, percent)
    return certificates.certificate_pdf(att, holder, code) if fmt == "pdf" else certificates.certificate_png(att, holder, code)


def download_buttons(att: dict, holder: str, key: str) -> None:
    args = (att["id"], att["subject"], att["percent"], att["correct"], att["total"], att["grade"], att["finished_at"], att.get("duration_sec", 0) or 0, holder)
    slug = holder.replace(" ", "_")
    c1, c2 = st.columns(2)
    with c1:
        ui.call_stretch(st.download_button, "Certificate (PNG)", cert_bytes(*args, "png"), file_name=f"DBC-{att['subject']}-{slug}.png", mime="image/png", key=f"dlp_{key}", type="primary")
    with c2:
        ui.call_stretch(st.download_button, "Certificate (PDF)", cert_bytes(*args, "pdf"), file_name=f"DBC-{att['subject']}-{slug}.pdf", mime="application/pdf", key=f"dld_{key}")


def verify_box(db: Database, prefill: str = "", key: str = "verify") -> None:
    code = st.text_input("Certificate ID", value=prefill, placeholder="DBC-00012-DSA-086-658E43", key=f"{key}_code")
    if st.button("Verify certificate", key=f"{key}_btn") or (prefill and code):
        if not code.strip():
            return
        try:
            found = certificates.verify_certificate(db, code)
        except DatabaseError as exc:
            st.error(str(exc)); return
        if found:
            st.success(f"Genuine certificate. {found.holder} passed {found.subject} with {found.percent:.0f}% ({found.correct}/{found.total}), grade {found.grade}, issued {found.issued}.")
        else:
            st.error("This certificate ID could not be verified. Check it for typing mistakes.")


def render(db: Database, user: User) -> None:
    ui.page_header("Certificates", "Pass a subject exam to earn a signed, verifiable certificate with your percentage.")
    try:
        passed = db.passed_exams(user.id)
        best = db.best_exams(user.id)
    except DatabaseError as exc:
        ui.error_state("Certificates could not be loaded", str(exc)); return
    top = {}
    for p in passed:
        if p["subject"] not in top or p["percent"] > top[p["subject"]]["percent"]:
            top[p["subject"]] = p
    ui.card_grid([ui.card("Earned", f"{len(top)}", f"of {len(subjects.SUBJECTS)} subjects", "ok" if top else ""),
                  ui.card("Pass mark", f"{config.PASS_PERCENT:.0f}%", f"{config.EXAM_QUESTIONS} questions, {config.EXAM_MINUTES} min"),
                  ui.card("Grades", "A+ to B", "90, 80, 70, 60 and above")], cols=3)
    for i in range(0, len(subjects.SUBJECTS), 2):
        cols = st.columns(2)
        for col, s in zip(cols, subjects.SUBJECTS[i:i + 2]):
            with col:
                if s.id in top:
                    p = top[s.id]
                    ui.html_block(f'<div class="dbc-subject" style="--c:{s.color}"><span class="code">{ui.esc(s.code)}</span><span class="dbc-badge ok" style="float:right">CERTIFIED</span>'
                                  f'<h4>{ui.esc(s.name)}</h4><p style="min-height:0">{p["percent"]:.0f}% ({p["correct"]}/{p["total"]}), Grade {ui.esc(p["grade"])}<br>'
                                  f'<span style="font-family:var(--mono);font-size:.75rem">{certificates.certificate_code(p["id"], s.id, p["percent"])}</span></p></div>')
                    full = db.get_attempt(p["id"])
                    download_buttons(full, user.name, key=f"c_{s.id}")
                else:
                    note = f"Best attempt {best[s.id]['percent']:.0f}%. You need {config.PASS_PERCENT:.0f}%." if s.id in best else "Pass the exam to unlock."
                    ui.html_block(f'<div class="dbc-subject" style="--c:{s.color};opacity:.6"><span class="code">{ui.esc(s.code)}</span><span class="dbc-badge" style="float:right">LOCKED</span>'
                                  f'<h4>{ui.esc(s.name)}</h4><p style="min-height:0">{note}</p></div>')
                    ui.call_stretch(st.button, "Take the exam", key=f"c_exam_{s.id}", on_click=_go_exam, args=(s.id,))
    ui.section_title("Verify a certificate")
    verify_box(db)
