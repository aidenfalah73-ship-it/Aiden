"""Create the first AIDEN administrator once, using environment-only credentials."""
import os
import sys
import time
from pathlib import Path

from argon2 import PasswordHasher

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import main


def run():
    email = os.getenv("AIDEN_BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("AIDEN_BOOTSTRAP_ADMIN_PASSWORD", "")
    display_name = os.getenv("AIDEN_BOOTSTRAP_ADMIN_NAME", "AIDEN Administrator").strip()
    if not email or len(password) < 12:
        raise SystemExit("Set AIDEN_BOOTSTRAP_ADMIN_EMAIL and AIDEN_BOOTSTRAP_ADMIN_PASSWORD (12+ chars).")
    now = int(time.time())
    with main.db() as conn:
        existing_admin = conn.execute("SELECT user_id FROM app_users WHERE role='admin' LIMIT 1").fetchone()
        if existing_admin:
            print("An administrator already exists; no changes made.")
            return
        conn.execute(
            "INSERT INTO app_users(email_normalized,display_name,password_hash,role,account_status,created_at,updated_at) "
            "VALUES(?,?,?,'admin','active',?,?)",
            (email, display_name, main._password_hasher.hash(password), now, now),
        )
        print("Initial AIDEN administrator created. Store credentials in a password manager.")


if __name__ == "__main__":
    run()
