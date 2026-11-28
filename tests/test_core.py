"""Grading, database, accounts, certificates."""
import random
from datetime import date, datetime, timedelta, timezone

import pytest

from brain import auth, certificates, config, engine, grading, progress, subjects
from brain.database import Database, DatabaseError


@pytest.fixture()
def db(tmp_path):
    return Database(tmp_path / "t.db")


@pytest.fixture()
def user(db):
    h, s = auth.hash_password("password123")
    return db.create_user("ana@example.com", "Ana Rao", h, s)


# ------------------------------------------------------------------- grading
@pytest.mark.parametrize("pct,grade", [(100, "A+"), (90, "A+"), (89.99, "A"), (80, "A"), (79, "B+"), (70, "B+"), (69, "B"), (60, "B"), (59.99, ""), (0, "")])
def test_grade_boundaries(pct, grade):
    assert grading.grade_for(pct)[0] == grade


def test_pass_criteria_is_sixty_percent():
    qs = engine.build_exam("python", random.Random(1), set())
    ans = lambda n: {i: (q.answer_index if i < n else (q.answer_index + 1) % 4) for i, q in enumerate(qs)}  # noqa: E731
    r = grading.evaluate(qs, ans(12))
    assert (r.correct, r.total, r.percent, r.passed, r.grade) == (12, 20, 60.0, True, "B")
    r = grading.evaluate(qs, ans(11))
    assert (r.percent, r.passed, r.grade) == (55.0, False, "")
    r = grading.evaluate(qs, ans(20))
    assert r.percent == 100.0 and r.grade == "A+" and sum(c for c, _ in r.per_topic.values()) == 20


def test_unanswered_score_zero_and_are_counted():
    qs = engine.build_exam("dsa", random.Random(2), set())
    r = grading.evaluate(qs, {0: qs[0].answer_index})
    assert r.correct == 1 and r.unanswered == 19 and not r.passed
    assert grading.evaluate(qs, {}).percent == 0.0


# ------------------------------------------------------------------ accounts
def test_register_login_roundtrip_and_validation(db):
    u = auth.register(db, "  Ravi   Kumar ", "Ravi@Example.com", "secret-pass", "secret-pass")
    assert u.name == "Ravi Kumar" and u.email == "ravi@example.com"
    assert auth.login(db, "RAVI@example.com", "secret-pass").id == u.id
    for bad in [("", "a@b.co", "secret-pass", "secret-pass"), ("Ravi", "not-an-email", "secret-pass", "secret-pass"),
                ("Ravi", "a@b.co", "short", "short"), ("Ravi", "a@b.co", "secret-pass", "different"), ("<b>", "a@b.co", "secret-pass", "secret-pass")]:
        with pytest.raises(auth.AuthError):
            auth.register(db, *bad)
    with pytest.raises(auth.AuthError, match="already exists"):
        auth.register(db, "Other", "ravi@example.com", "secret-pass", "secret-pass")


def test_passwords_are_hashed_not_stored(db):
    auth.register(db, "Ravi Kumar", "ravi@example.com", "secret-pass", "secret-pass")
    _, digest, salt = db.get_user_by_email("ravi@example.com")
    assert "secret-pass" not in digest and len(digest) == 64 and len(salt) == 32
    assert auth.hash_password("x")[0] != auth.hash_password("x")[0]            # random salt each time


def test_login_lockout_after_repeated_failures(db, user):
    for _ in range(config.MAX_FAILED_LOGINS):
        with pytest.raises(auth.AuthError, match="Incorrect"):
            auth.login(db, "ana@example.com", "wrong-password")
    with pytest.raises(auth.AuthError, match="Too many"):
        auth.login(db, "ana@example.com", "password123")                         # even the right password is blocked
    with db.connect() as c:                                                      # lockout expires
        c.execute("UPDATE login_failures SET at = ?", ((datetime.now(timezone.utc) - timedelta(minutes=config.LOCKOUT_MINUTES + 1)).isoformat(timespec="seconds"),))
    assert auth.login(db, "ana@example.com", "password123").id == user.id


def test_unknown_email_and_google_only_accounts(db):
    with pytest.raises(auth.AuthError, match="Incorrect"):
        auth.login(db, "nobody@example.com", "whatever123")
    g = auth.login_with_google(db, auth.GoogleUser("g@example.com", "Gita Rao"))
    assert g.name == "Gita Rao"
    with pytest.raises(auth.AuthError, match="Google"):
        auth.login(db, "g@example.com", "whatever123")
    assert auth.login_with_google(db, auth.GoogleUser("g@example.com", "Other")).id == g.id


def test_delete_account_cascades(db, user):
    db.log_questions(user.id, [{"qid": "q1", "subject": "python", "topic": "Basics", "difficulty": "Easy", "mode": "practice", "correct": True}])
    db.save_attempt(user.id, "exam", "python", 20, 15, 75.0, True, "B+", "2026-01-01T00:00:00+00:00", 600, [])
    db.delete_user(user.id)
    assert db.get_user(user.id) is None and db.seen_ids(user.id) == set() and db.attempts(user.id) == []


# ---------------------------------------------------------------- question log
def test_question_log_is_unique_per_user_and_drives_seen(db, user):
    row = {"qid": "abc", "subject": "python", "topic": "Basics", "difficulty": "Easy", "mode": "practice", "correct": True}
    db.log_questions(user.id, [row, row])                                        # duplicates ignored
    db.log_questions(user.id, [dict(row, correct=False)])
    assert db.seen_ids(user.id) == {"abc"} and db.seen_ids(user.id, "dsa") == set()
    assert db.subject_summary(user.id) == {"python": {"answered": 1, "correct": 1}}
    other = db.create_user("b@example.com", "Bo", None, None)
    assert db.seen_ids(other.id) == set()                                        # seen is per user


def test_skipped_questions_are_seen_but_not_counted(db, user):
    db.log_questions(user.id, [{"qid": "s1", "subject": "os", "topic": "Deadlocks", "difficulty": "Hard", "mode": "practice", "correct": False, "answered": False}])
    assert "s1" in db.seen_ids(user.id) and db.subject_summary(user.id) == {}


def test_xp_weights_and_levels(db, user):
    rows = [{"qid": f"x{i}", "subject": "python", "topic": "Basics", "difficulty": d, "mode": "practice", "correct": True} for i, d in enumerate(["Easy", "Medium", "Hard"])]
    rows.append({"qid": "w", "subject": "python", "topic": "Basics", "difficulty": "Hard", "mode": "practice", "correct": False})
    db.log_questions(user.id, rows)
    assert db.total_xp(user.id) == 10 + 20 + 30
    assert [progress.level_info(x).level for x in (0, 149, 150, 599, 600, 1350)] == [1, 1, 2, 2, 3, 4]


def test_streaks():
    t = date(2026, 11, 24); d = lambda n: t - timedelta(days=n)  # noqa: E731
    assert progress.streaks([], t) == (0, 0) and progress.streaks([d(0), d(1), d(2)], t) == (3, 3)
    assert progress.streaks([d(1), d(2)], t) == (2, 2) and progress.streaks([d(3), d(4)], t) == (0, 2)


# ------------------------------------------------------------------- attempts
def test_attempts_best_passed_and_leaderboards(db, user):
    other = db.create_user("b@example.com", "Bo", None, None)
    stamp = "2026-11-24T10:00:00+00:00"
    db.save_attempt(user.id, "exam", "python", 20, 10, 50.0, False, "", stamp, 900, [])
    a2 = db.save_attempt(user.id, "exam", "python", 20, 16, 80.0, True, "A", stamp, 900, [])
    db.save_attempt(other.id, "exam", "python", 20, 13, 65.0, True, "B", stamp, 900, [])
    assert db.best_exams(user.id)["python"]["percent"] == 80.0 and [p["id"] for p in db.passed_exams(user.id)] == [a2]
    board = db.subject_leaderboard("python")
    assert [b["name"] for b in board] == ["Ana Rao", "Bo"] and board[0]["attempts"] == 2
    assert db.platform_stats()["certificates"] == 2


def test_daily_only_first_attempt_counts_on_board(db, user):
    day = date.today().isoformat(); stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db.save_attempt(user.id, "daily", "mixed", 10, 4, 40.0, False, "", stamp, 300, [], day)
    db.save_attempt(user.id, "daily", "mixed", 10, 9, 90.0, False, "", stamp, 200, [], day)
    board = db.daily_leaderboard(day)
    assert len(board) == 1 and board[0]["correct"] == 4 and db.daily_attempt(user.id, day)["correct"] == 4


# --------------------------------------------------------------- certificates
def make_pass(db, user, subject="dsa", correct=17):
    return db.save_attempt(user.id, "exam", subject, 20, correct, correct / 20 * 100, True, "A", "2026-11-24T10:00:00+00:00", 800, [])


def test_certificate_code_verifies_and_rejects_tampering(db, user):
    aid = make_pass(db, user)
    code = certificates.certificate_code(aid, "dsa", 85.0)
    v = certificates.verify_certificate(db, code)
    assert v and v.holder == "Ana Rao" and v.subject == "Data Structures & Algorithms" and v.percent == 85.0 and v.grade == "A"
    assert certificates.verify_certificate(db, code.lower()) is not None
    for bad in [code[:-1] + ("0" if code[-1] != "0" else "1"), code.replace("-DSA-", "-PY-"), code.replace("-085-", "-099-"), "DBC-99999-DSA-085-ABCDEF", "garbage", "", None]:
        assert certificates.verify_certificate(db, bad) is None, bad


def test_failed_attempts_have_no_valid_certificate(db, user):
    aid = db.save_attempt(user.id, "exam", "dsa", 20, 8, 40.0, False, "", "2026-11-24T10:00:00+00:00", 800, [])
    assert certificates.verify_certificate(db, certificates.certificate_code(aid, "dsa", 40.0)) is None


def test_secret_changes_signature(monkeypatch):
    a = certificates.certificate_code(1, "dsa", 85.0)
    monkeypatch.setattr(config, "CERT_SECRET", "another")
    assert certificates.certificate_code(1, "dsa", 85.0) != a


@pytest.mark.parametrize("subject", [s.id for s in subjects.SUBJECTS])
def test_every_subject_certificate_renders_png_and_pdf(subject):
    import io
    from PIL import Image
    att = {"subject": subject, "percent": 72.5, "correct": 14, "total": 20, "grade": "B+", "finished_at": datetime.now(timezone.utc).isoformat(), "duration_sec": 1264}
    code = certificates.certificate_code(7, subject, 72.5)
    assert Image.open(io.BytesIO(certificates.certificate_png(att, "Aarav Sharma Venkataraman Iyer", code))).size == (1754, 1240)
    assert certificates.certificate_pdf(att, "Ana", code).startswith(b"%PDF")


def test_certificate_carries_signature_and_accent():
    import io
    from PIL import Image
    att = {"subject": "ml", "percent": 90.0, "correct": 18, "total": 20, "grade": "A+", "finished_at": datetime.now(timezone.utc).isoformat(), "duration_sec": 600}
    img = Image.open(io.BytesIO(certificates.certificate_png(att, "Ana", certificates.certificate_code(1, "ml", 90.0)))).convert("RGB")
    ink = sum(1 for r, g, b in img.crop((1234, 800, 1654, 1000)).getdata() if b > r + 35 and b > 70 and r < 120)
    assert ink > 300                                                              # real signature (blue ink) on the signature line
    accent = subjects.get("ml").color.lstrip("#"); ar, ag, ab = (int(accent[i:i + 2], 16) for i in (0, 2, 4))
    assert img.getpixel((900, 6)) == (ar, ag, ab)                                  # subject accent stripe


def test_signature_asset_is_transparent():
    from PIL import Image
    img = Image.open(config.ASSETS_DIR / "signature.png")
    assert img.mode == "RGBA" and img.getchannel("A").getpixel((2, 2)) == 0
