"""Central configuration for Daily Brain Challenge."""
from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "Daily Brain Challenge"
APP_TAGLINE = "Practice unlimited questions. Earn subject certificates."
FOUNDER_NAME = "Ritesh Kumar Singh"
FOUNDER_TITLE = "Founder & CEO"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJECT_ROOT / "assets"
DB_PATH = Path(os.environ.get("DBC_DB", PROJECT_ROOT / "data" / "daily_brain_challenge.db"))
SPLASH_SECONDS = float(os.environ.get("DBC_SPLASH", "2.5"))

# Public address of the deployed app; used inside the certificate QR code so it can be verified online.
PUBLIC_URL = os.environ.get("DBC_PUBLIC_URL", "http://localhost:8501").rstrip("/")
# Signs certificate IDs. Set your own long random value in production (changing it invalidates old IDs).
CERT_SECRET = os.environ.get("DBC_CERT_SECRET", "dbc-dev-secret")

DIFFICULTIES = ("Easy", "Medium", "Hard")
XP_PER_CORRECT = {"Easy": 10, "Medium": 20, "Hard": 30}

# Certification exams
EXAM_QUESTIONS = 20
EXAM_MINUTES = 30
EXAM_BLUEPRINT = {"Easy": 7, "Medium": 9, "Hard": 4}      # sums to EXAM_QUESTIONS
PASS_PERCENT = 60.0
GRADES = (                                                 # (minimum percent, grade, remark)
    (90.0, "A+", "Outstanding"),
    (80.0, "A", "Excellent"),
    (70.0, "B+", "Very Good"),
    (60.0, "B", "Good"),
)

# Daily challenge
DAILY_QUESTIONS = 10

# Accounts
PASSWORD_MIN = 8
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 10

PAGES = ("Home", "Subjects", "Practice", "Exam", "Daily", "Progress", "Certificates", "Leaderboard")
