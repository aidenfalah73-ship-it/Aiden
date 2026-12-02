"""Create the first AIDEN administrator once, using environment-only credentials."""
import os
import re
import sys
import time
from pathlib import Path

from argon2 import PasswordHasher

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import main


def run():
    email = os.getenv("AIDEN_BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
    username = os.getenv("AIDEN_BOOTSTRAP_ADMIN_USERNAME", "aiden admin").strip().lower()
    password = os.getenv("AIDEN_BOOTSTRAP_ADMIN_PASSWORD", "")
    display_name = os.getenv("AIDEN_BOOTSTRAP_ADMIN_NAME", "aiden admin").strip()

    if not email or not re.fullmatch(r"[^@\\s]+@[^@\\s]+\\.[^@\\s]+", email):
        raise SystemExit("Set a valid AIDEN_BOOTSTRAP_ADMIN_EMAIL.")
    if not re.fullmatch(r"[a-z0-9_.-]+(?: [a-z0-9_.-]+)*", username) or not 3 <= len(username) <= 32:
        raise SystemExit("Set AIDEN_BOOTSTRAP_ADMIN_USERNAME (3-32 chars; letters, digits, dot, underscore, hyphen, and internal spaces).")
    if len(password) < 12:
        raise SystemExit("Set AIDEN_BOOTSTRAP_ADMIN_PASSWORD (12+ chars).")
    if not display_name:
        raise SystemExit("AIDEN_BOOTSTRAP_ADMIN_NAME cannot be blank.")

    now = int(time.time())
    with main.db() as conn:
        existing_admin = conn.execute("SELECT user_id FROM app_users WHERE role='admin' LIMIT 1").fetchone()
        if existing_admin:
            print("An administrator already exists; no changes made.")
            return
        try:
            conn.execute(
                "INSERT INTO app_users(email_normalized,username_normalized,display_name,password_hash,role,account_status,created_at,updated_at) "
                "VALUES(?,?,?,?, 'admin','active',?,?)",
                (email, username, display_name, main._password_hasher.hash(password), now, now),
            )
        except Exception as exc:
            # Do not print credentials or SQL parameters in deployment logs.
            raise SystemExit(f"Could not create the initial administrator ({type(exc).__name__}).") from None
        print("Initial AIDEN administrator created. Remove bootstrap secrets from the runtime environment.")


if __name__ == "__main__":
    run()
