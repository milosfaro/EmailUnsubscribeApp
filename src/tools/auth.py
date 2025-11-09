"""Secure credential helpers (moved into library package).

This is a copy of the previous top-level `auth.py` moved into the
`email_unsubscribe_app` package.
"""
from __future__ import annotations

import os
import re
import getpass
from typing import Optional


def _sanitize_email_for_env(email: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "_", email).upper()


def get_password(email: str, service: str = "EmailUnsubscribeApp") -> Optional[str]:
    per_account_var = f"EMAIL_PASSWORD_{_sanitize_email_for_env(email)}"
    pw = os.getenv(per_account_var)
    if pw:
        return pw

    pw = os.getenv("EMAIL_PASSWORD")
    if pw:
        return pw

    try:
        import keyring  # imported lazily so keyring is optional

        pw = keyring.get_password(service, email)
        if pw:
            return pw
    except Exception:
        pass

    try:
        return getpass.getpass(f"Enter password for {email}: ")
    except (KeyboardInterrupt, EOFError):
        return None


def store_password_in_keyring(email: str, password: str, service: str = "EmailUnsubscribeApp") -> bool:
    try:
        import keyring

        keyring.set_password(service, email, password)
        return True
    except Exception:
        return False


def get_smtp_password(username: str, service: str = "EmailUnsubscribeApp-smtp") -> Optional[str]:
    pw = os.getenv('SMTP_PASSWORD')
    if pw:
        return pw

    try:
        import keyring

        pw = keyring.get_password(service, username)
        if pw:
            return pw
    except Exception:
        pass

    return None


def store_smtp_password(username: str, password: str, service: str = "EmailUnsubscribeApp-smtp") -> bool:
    try:
        import keyring

        keyring.set_password(service, username, password)
        return True
    except Exception:
        return False
