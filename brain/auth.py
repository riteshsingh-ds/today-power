"""Accounts: email + password (PBKDF2) with lock-out, plus an optional Google login adapter."""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from dataclasses import dataclass
from typing import Optional

from . import config
from .database import Database, DatabaseError, User

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_NAME_RE = re.compile(r"^[\w][\w .'\-]{1,39}$")
_ITER = 200_000


class AuthError(ValueError):
    """Message is safe to show to the user."""


def hash_password(password: str, salt: Optional[str] = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), _ITER).hex()
    return digest, salt


def verify_password(password: str, digest: str, salt: str) -> bool:
    return hmac.compare_digest(hash_password(password, salt)[0], digest)


def clean_name(raw: str) -> str:
    name = " ".join((raw or "").split())
    if not _NAME_RE.match(name):
        raise AuthError("Enter your full name (2-40 characters: letters, numbers, spaces, . ' -). It appears on your certificates.")
    return name


def clean_email(raw: str) -> str:
    email = (raw or "").strip().lower()
    if not _EMAIL_RE.match(email) or len(email) > 120:
        raise AuthError("Enter a valid email address.")
    return email


def register(db: Database, name: str, email: str, password: str, confirm: str) -> User:
    name, email = clean_name(name), clean_email(email)
    if len(password) < config.PASSWORD_MIN:
        raise AuthError(f"Use a password of at least {config.PASSWORD_MIN} characters.")
    if password != confirm:
        raise AuthError("The two passwords do not match.")
    digest, salt = hash_password(password)
    user = db.create_user(email, name, digest, salt)
    if user is None:
        raise AuthError("An account with this email already exists. Sign in instead.")
    return user


def login(db: Database, email: str, password: str) -> User:
    email = clean_email(email)
    if db.recent_failures(email) >= config.MAX_FAILED_LOGINS:
        raise AuthError(f"Too many failed attempts. Try again in {config.LOCKOUT_MINUTES} minutes.")
    found = db.get_user_by_email(email)
    ok = False
    if found and found[1] and found[2]:
        ok = verify_password(password, found[1], found[2])
    else:
        hash_password(password)                      # keep timing similar when the account does not exist
    if not ok:
        db.record_login_failure(email)
        if found and not found[1]:
            raise AuthError("This account uses Google sign-in. Use the Google button instead.")
        raise AuthError("Incorrect email or password.")
    db.clear_failures(email)
    db.touch_login(found[0].id)
    return found[0]


# ------------------------------------------------------------- optional Google
@dataclass(frozen=True)
class GoogleUser:
    email: str
    name: str
    verified: bool = True


def google_configured() -> bool:
    import streamlit as st
    if os.environ.get("DBC_AUTH", "").lower() in {"off", "0", "false", "local"}:
        return False
    try:
        section = st.secrets.get("auth")
        if not section:
            return False
        return bool(section.get("client_id")) or any(hasattr(v, "get") and v.get("client_id") for v in section.values())
    except Exception:
        return False


def google_user() -> Optional[GoogleUser]:
    import streamlit as st
    user = st.user
    if not getattr(user, "is_logged_in", False):
        return None
    email = str(user.get("email") or "").strip().lower()
    if not email:
        return None
    return GoogleUser(email, str(user.get("name") or email.split("@")[0]).strip(), bool(user.get("email_verified", True)))


def google_login() -> None:
    import streamlit as st
    st.login()


def google_logout() -> None:
    import streamlit as st
    st.logout()


def login_with_google(db: Database, gu: GoogleUser) -> User:
    found = db.get_user_by_email(gu.email)
    if found:
        db.touch_login(found[0].id)
        return found[0]
    name = " ".join(gu.name.split())[:40] or gu.email.split("@")[0]
    if not _NAME_RE.match(name):
        name = gu.email.split("@")[0][:40].replace(".", " ").title() or "Learner"
    user = db.create_user(gu.email, name, google=True)
    if user is None:
        raise DatabaseError("Could not create the account.")
    db.touch_login(user.id)
    return user
