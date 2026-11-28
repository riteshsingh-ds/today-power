"""End-to-end UI flows driven by Streamlit's AppTest."""
import itertools
import time
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from brain import certificates, config
from brain.database import Database

APP = str(Path(__file__).resolve().parent.parent / "app.py")
_counter = itertools.count(1)


def fresh() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    return at


def html(at) -> str:
    return " ".join(m.value for m in at.markdown)


def btn(at, key=None, label=None):
    return next(b for b in at.button if (key and b.key == key) or (label and b.label == label))


def register(name="Test Learner"):
    at = fresh()
    email = f"learner{next(_counter)}@example.com"
    at.text_input(key="reg_name").set_value(name)
    at.text_input(key="reg_email").set_value(email)
    at.text_input(key="reg_pw").set_value("password123")
    at = btn(at, label="Create my free account").click().run()
    return at, email


def goto(at, page):
    at.radio(key="nav").set_value(page)
    return at.run()


def db() -> Database:
    return Database(config.DB_PATH)


def answer_all(at, correct=20):
    """Fill answers directly in the running test (the widget path is covered separately)."""
    t = at.session_state["test"]
    for i, q in enumerate(t["questions"]):
        t["answers"][i] = q.answer_index if i < correct else (q.answer_index + 1) % 4


def test_landing_shows_signup_and_hides_app():
    at = fresh()
    assert not at.exception
    text = html(at)
    assert "Practise unlimited" in text and "Ritesh Kumar Singh" in text and "Eleven subjects" in text
    assert [t.label for t in at.tabs] == ["Create account", "Sign in"]
    assert not any(r.key == "nav" for r in at.radio) and at.session_state["user"] is None


def test_register_lands_on_home_with_all_pages():
    at, email = register("Asha Verma")
    assert not at.exception and at.session_state["user"].email == email and at.session_state["user"].name == "Asha Verma"
    assert at.radio(key="nav").options == list(config.PAGES) and "Welcome back, Asha" in html(at)


def test_registration_validation_and_duplicate_email():
    at = fresh()
    at.text_input(key="reg_name").set_value("<b>")
    at.text_input(key="reg_email").set_value("nope")
    at.text_input(key="reg_pw").set_value("short")
    at = btn(at, label="Create my free account").click().run()
    assert at.error and at.session_state["user"] is None
    at2, email = register()
    at3 = fresh()
    at3.text_input(key="reg_name").set_value("Dup Learner"); at3.text_input(key="reg_email").set_value(email); at3.text_input(key="reg_pw").set_value("password123")
    at3 = btn(at3, label="Create my free account").click().run()
    assert any("already exists" in e.value for e in at3.error)


def test_login_wrong_and_right_password():
    at, email = register()
    at = fresh()
    at.text_input(key="login_email").set_value(email); at.text_input(key="login_pw").set_value("wrong-pass-1")
    at = btn(at, label="Sign in").click().run()
    assert any("Incorrect" in e.value for e in at.error) and at.session_state["user"] is None
    at.text_input(key="login_email").set_value(email); at.text_input(key="login_pw").set_value("password123")
    at = btn(at, label="Sign in").click().run()
    assert at.session_state["user"].email == email


def test_every_page_renders_for_new_user():
    at, _ = register()
    for page in config.PAGES:
        at = goto(at, page)
        assert not at.exception, (page, at.exception)


def test_practice_flow_records_answers_and_never_repeats():
    at, _ = register("Practice Pat")
    uid = at.session_state["user"].id
    at = goto(at, "Practice")
    at.selectbox(key="prac_subject").set_value("dsa")
    at = btn(at, key="prac_start").click().run()
    assert not at.exception and at.session_state["practice"]["subject"] == "dsa"
    seen_ids, correct = [], 0
    for i in range(25):
        q = at.session_state["practice"]["q"]
        seen_ids.append(q.qid)
        choice = q.answer_index if i % 3 else (q.answer_index + 1) % 4
        at.radio(key=f"opt_{q.qid}").set_value(choice)
        at = at.run()                                                     # picking an option reruns the page (enables the button)
        at = btn(at, key="prac_check").click().run()
        assert not at.exception
        correct += choice == q.answer_index
        assert ("Correct!" in html(at)) == (choice == q.answer_index)
        at = btn(at, key="prac_next").click().run()
    assert len(set(seen_ids)) == 25
    d = db()
    assert d.seen_ids(uid, "dsa") == set(seen_ids)
    assert d.subject_summary(uid)["dsa"] == {"answered": 25, "correct": correct}
    # a brand-new session for the same user never serves an already-seen question
    at = btn(at, key="prac_end").click().run()
    at = btn(at, key="prac_start").click().run()
    for _ in range(10):
        q = at.session_state["practice"]["q"]
        assert q.qid not in seen_ids
        at.radio(key=f"opt_{q.qid}").set_value(q.answer_index); at = at.run()
        at = btn(at, key="prac_check").click().run()
        at = btn(at, key="prac_next").click().run()


def test_practice_skip_marks_question_seen_without_scoring():
    at, _ = register()
    uid = at.session_state["user"].id
    at = goto(at, "Practice"); at = btn(at, key="prac_start").click().run()
    q = at.session_state["practice"]["q"]
    at = btn(at, key="prac_skip").click().run()
    assert q.qid in db().seen_ids(uid) and db().subject_summary(uid) == {}
    assert at.session_state["practice"]["q"].qid != q.qid


def test_exam_pass_issues_verifiable_certificate():
    at, _ = register("Exam Ace")
    user = at.session_state["user"]
    at = goto(at, "Exam"); at.selectbox(key="exam_subject").set_value("python")
    at = btn(at, key="exam_start").click().run()
    assert not at.exception and len(at.session_state["test"]["questions"]) == config.EXAM_QUESTIONS
    first = at.session_state["test"]["questions"][0]                     # exercise the real widget path once
    at.radio(key=f"ex_0_{first.qid}").set_value(first.answer_index)
    at = at.run()
    assert at.session_state["test"]["answers"][0] == first.answer_index
    answer_all(at, correct=18)
    at = btn(at, key="ex_submit").click().run()
    assert not at.exception and at.session_state["test"] is None
    res = at.session_state["test_result"]
    assert res["result"].passed and res["result"].percent == 90.0 and res["result"].grade == "A+"
    assert "Passed with Grade A+" in html(at) and len(at.get("download_button")) == 2
    d = db(); passed = d.passed_exams(user.id)
    assert len(passed) == 1 and passed[0]["percent"] == 90.0
    code = certificates.certificate_code(passed[0]["id"], "python", 90.0)
    assert certificates.verify_certificate(d, code).holder == "Exam Ace"
    assert len(d.seen_ids(user.id, "python")) == config.EXAM_QUESTIONS
    at = goto(at, "Certificates")
    assert not at.exception and "CERTIFIED" in html(at) and code in html(at)


def test_exam_fail_then_retake_uses_entirely_new_questions():
    at, _ = register("Retake Ria")
    user = at.session_state["user"]
    at = goto(at, "Exam"); at.selectbox(key="exam_subject").set_value("stats")
    at = btn(at, key="exam_start").click().run()
    first_ids = {q.qid for q in at.session_state["test"]["questions"]}
    answer_all(at, correct=11)                                            # 55% -> fail
    at = btn(at, key="ex_submit").click().run()
    assert not at.session_state["test_result"]["result"].passed and "Not passed this time" in html(at)
    assert len(at.get("download_button")) == 0
    at = btn(at, key="res_retake").click().run()
    second_ids = {q.qid for q in at.session_state["test"]["questions"]}
    assert first_ids.isdisjoint(second_ids) and len(second_ids) == config.EXAM_QUESTIONS
    answer_all(at, correct=12)                                            # exactly 60% -> pass
    at = btn(at, key="ex_submit").click().run()
    assert at.session_state["test_result"]["result"].passed and at.session_state["test_result"]["result"].grade == "B"
    assert db().best_exams(user.id)["stats"]["percent"] == 60.0


def test_submit_with_unanswered_asks_for_confirmation():
    at, _ = register()
    at = goto(at, "Exam"); at = btn(at, key="exam_start").click().run()
    t = at.session_state["test"]; t["answers"][0] = t["questions"][0].answer_index
    at = btn(at, key="ex_submit").click().run()
    assert at.session_state["test"] is not None and any("unanswered" in w.value for w in at.warning)
    at = btn(at, key="ex_yes").click().run()
    assert at.session_state["test"] is None and at.session_state["test_result"]["result"].unanswered == config.EXAM_QUESTIONS - 1


def test_time_up_auto_submits():
    at, _ = register()
    uid = at.session_state["user"].id
    at = goto(at, "Exam"); at = btn(at, key="exam_start").click().run()
    answer_all(at, correct=15)
    at.session_state["test"]["deadline"] = time.time() - 1
    at = at.run()
    res = at.session_state["test_result"]
    assert at.session_state["test"] is None and res["auto"] and res["result"].correct == 15
    assert "submitted automatically" in html(at) and db().attempts(uid)[0]["correct"] == 15


def test_exam_in_progress_banner_on_other_pages():
    at, _ = register()
    at = goto(at, "Exam"); at = btn(at, key="exam_start").click().run()
    at = goto(at, "Subjects")
    assert any("in progress" in i.value for i in at.info) and not at.exception
    at = btn(at, key="return_test").click().run()
    assert at.radio(key="nav").value == "Exam"


def test_daily_challenge_one_scored_attempt():
    at, _ = register("Daily Dev")
    user = at.session_state["user"]
    at = goto(at, "Daily"); at = btn(at, key="daily_start").click().run()
    qs = at.session_state["test"]["questions"]
    assert len(qs) == config.DAILY_QUESTIONS and at.session_state["test"]["deadline"] is None
    answer_all(at, correct=7)
    at = btn(at, key="ex_submit").click().run()
    res = at.session_state["test_result"]
    assert res["result"].correct == 7 and res["rank"] == (1, 1) and "Daily Challenge complete" in html(at)
    at = btn(at, key="res_done").click().run()
    assert any(r["correct"] == 7 for r in db().daily_leaderboard(time.strftime("%Y-%m-%d")))
    assert not any(b.key == "daily_start" for b in at.button) and "completed" in html(at)


def test_public_verify_page_works_without_login():
    at, _ = register("Verify Vee")
    user = at.session_state["user"]
    aid = db().save_attempt(user.id, "exam", "os", 20, 18, 90.0, True, "A+", "2026-11-24T10:00:00+00:00", 700, [])
    code = certificates.certificate_code(aid, "os", 90.0)
    public = AppTest.from_file(APP, default_timeout=60)
    public.query_params["verify"] = code
    public.run()
    assert not public.exception and any("Genuine certificate" in s.value for s in public.success)
    bad = AppTest.from_file(APP, default_timeout=60)
    bad.query_params["verify"] = code[:-1] + ("0" if code[-1] != "0" else "1")
    bad.run()
    assert any("could not be verified" in e.value for e in bad.error)


def test_rename_and_sign_out():
    at, _ = register("Old Name")
    uid = at.session_state["user"].id
    at.text_input[-1] if False else None
    box = next(t for t in at.text_input if t.label.startswith("Full name (printed on certificates)"))
    box.set_value("New Name")
    at = btn(at, label="Save name").click().run()
    assert db().get_user(uid).name == "New Name"
    at = btn(at, key="signout_btn").click().run()
    assert at.session_state["user"] is None and "Practise unlimited" in html(at)


def test_progress_and_leaderboard_with_data():
    at, _ = register("Board Bea")
    at = goto(at, "Practice"); at = btn(at, key="prac_start").click().run()
    for _ in range(6):
        q = at.session_state["practice"]["q"]
        at.radio(key=f"opt_{q.qid}").set_value(q.answer_index); at = at.run()
        at = btn(at, key="prac_check").click().run(); at = btn(at, key="prac_next").click().run()
    at = goto(at, "Progress"); assert not at.exception and "Topic mastery" in html(at)
    at = goto(at, "Leaderboard"); assert not at.exception and len(at.dataframe) >= 1
    at = goto(at, "Home"); assert not at.exception and "Questions solved" in html(at)
