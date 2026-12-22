
import sqlite3
import hashlib
import secrets
import hmac
import re

from pathlib import Path
from datetime import datetime, timedelta, timezone


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "formsaathi_auth.db"

HASH_ITERATIONS = 600_000
SESSION_DAYS = 7
PASSWORD_MIN_LENGTH = 8

OTP_VALIDITY_MINUTES = 5
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_SECONDS = 60


class AuthError(Exception):
    pass


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def now_utc():
    return datetime.now(timezone.utc)


def init_db():
    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_token
            ON sessions(token_hash)
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS pending_signups (
                email TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                otp_hash TEXT NOT NULL,
                otp_salt TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                last_sent_at TEXT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0
            )
        """)

        # Google and Apple account identities
        connection.execute("""
            CREATE TABLE IF NOT EXISTS oauth_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT NOT NULL,
                provider_user_id TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                provider_email TEXT NOT NULL,
                created_at TEXT NOT NULL,

                FOREIGN KEY (user_id) REFERENCES users(id)
                    ON DELETE CASCADE,

                UNIQUE(provider, provider_user_id)
            )
        """)

        connection.commit()


def normalize_email(email):
    if not isinstance(email, str):
        raise AuthError("Please enter a valid email address.")

    email = email.strip().lower()

    if len(email) > 254 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
    ):
        raise AuthError("Please enter a valid email address.")

    return email


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        HASH_ITERATIONS
    )

    return password_hash.hex(), salt.hex()


def verify_password(password, stored_hash, stored_salt):
    salt = bytes.fromhex(stored_salt)

    calculated_hash, _ = hash_password(password, salt)

    return hmac.compare_digest(calculated_hash, stored_hash)


def hash_otp(otp, salt):
    return hashlib.sha256(
        salt + otp.encode("utf-8")
    ).hexdigest()


def validate_signup(name, email, password):
    if not isinstance(name, str) or not name.strip():
        raise AuthError("Please enter your full name.")

    name = name.strip()

    if len(name) > 100:
        raise AuthError("Name must be 100 characters or fewer.")

    email = normalize_email(email)

    if not isinstance(password, str) or len(password) < PASSWORD_MIN_LENGTH:
        raise AuthError(
            f"Password must contain at least {PASSWORD_MIN_LENGTH} characters."
        )

    if len(password) > 128:
        raise AuthError("Password must be 128 characters or fewer.")

    return name, email


def start_signup(name, email, password):
    """Create a pending signup and generate an email OTP."""

    name, email = validate_signup(name, email, password)

    with get_connection() as connection:

        existing = connection.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing:
            raise AuthError("An account with this email already exists.")

        pending = connection.execute(
            "SELECT last_sent_at FROM pending_signups WHERE email = ?",
            (email,)
        ).fetchone()

        if pending:
            last_sent = datetime.fromisoformat(pending["last_sent_at"])

            if (now_utc() - last_sent).total_seconds() < OTP_RESEND_SECONDS:
                raise AuthError(
                    "Please wait 60 seconds before requesting another OTP."
                )

        password_hash, password_salt = hash_password(password)

        otp = f"{secrets.randbelow(900000) + 100000:06d}"
        otp_salt = secrets.token_bytes(16)
        otp_digest = hash_otp(otp, otp_salt)

        current_time = now_utc()

        expires_at = (
            current_time + timedelta(minutes=OTP_VALIDITY_MINUTES)
        ).isoformat()

        connection.execute("""
            INSERT INTO pending_signups (
                email, name, password_hash, password_salt,
                otp_hash, otp_salt, expires_at, last_sent_at, attempts
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
            ON CONFLICT(email) DO UPDATE SET
                name = excluded.name,
                password_hash = excluded.password_hash,
                password_salt = excluded.password_salt,
                otp_hash = excluded.otp_hash,
                otp_salt = excluded.otp_salt,
                expires_at = excluded.expires_at,
                last_sent_at = excluded.last_sent_at,
                attempts = 0
        """, (
            email,
            name,
            password_hash,
            password_salt,
            otp_digest,
            otp_salt.hex(),
            expires_at,
            current_time.isoformat()
        ))

        connection.commit()

    return {"email": email, "otp": otp}


def resend_signup_otp(email):
    """Generate a new OTP for an existing pending signup."""

    email = normalize_email(email)

    with get_connection() as connection:

        pending = connection.execute(
            "SELECT * FROM pending_signups WHERE email = ?",
            (email,)
        ).fetchone()

        if pending is None:
            raise AuthError("No pending signup found. Please sign up again.")

        last_sent = datetime.fromisoformat(pending["last_sent_at"])

        if (now_utc() - last_sent).total_seconds() < OTP_RESEND_SECONDS:
            raise AuthError(
                "Please wait 60 seconds before requesting another OTP."
            )

        otp = f"{secrets.randbelow(900000) + 100000:06d}"
        otp_salt = secrets.token_bytes(16)
        otp_digest = hash_otp(otp, otp_salt)

        current_time = now_utc()

        expires_at = (
            current_time + timedelta(minutes=OTP_VALIDITY_MINUTES)
        ).isoformat()

        connection.execute("""
            UPDATE pending_signups
            SET otp_hash = ?,
                otp_salt = ?,
                expires_at = ?,
                last_sent_at = ?,
                attempts = 0
            WHERE email = ?
        """, (
            otp_digest,
            otp_salt.hex(),
            expires_at,
            current_time.isoformat(),
            email
        ))

        connection.commit()

    return {"email": email, "otp": otp}


def verify_signup_otp(email, otp):
    """Verify OTP and create the actual user account."""

    email = normalize_email(email)

    if not isinstance(otp, str) or not re.fullmatch(r"\d{6}", otp):
        raise AuthError("Please enter a valid six-digit OTP.")

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        pending = connection.execute(
            "SELECT * FROM pending_signups WHERE email = ?",
            (email,)
        ).fetchone()

        if pending is None:
            raise AuthError("No pending signup found. Please sign up again.")

        if pending["attempts"] >= OTP_MAX_ATTEMPTS:
            connection.execute(
                "DELETE FROM pending_signups WHERE email = ?",
                (email,)
            )
            connection.commit()

            raise AuthError(
                "Too many incorrect attempts. Please sign up again."
            )

        expiry = datetime.fromisoformat(pending["expires_at"])

        if expiry <= now_utc():
            connection.execute(
                "DELETE FROM pending_signups WHERE email = ?",
                (email,)
            )
            connection.commit()

            raise AuthError("Your OTP has expired. Please sign up again.")

        salt = bytes.fromhex(pending["otp_salt"])
        calculated_hash = hash_otp(otp, salt)

        if not hmac.compare_digest(
            calculated_hash,
            pending["otp_hash"]
        ):
            connection.execute("""
                UPDATE pending_signups
                SET attempts = attempts + 1
                WHERE email = ?
            """, (email,))

            connection.commit()

            raise AuthError("Incorrect OTP. Please try again.")

        created_at = now_utc().isoformat()

        try:
            cursor = connection.execute("""
                INSERT INTO users (
                    name, email, password_hash,
                    password_salt, created_at
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                pending["name"],
                pending["email"],
                pending["password_hash"],
                pending["password_salt"],
                created_at
            ))

        except sqlite3.IntegrityError:
            connection.execute(
                "DELETE FROM pending_signups WHERE email = ?",
                (email,)
            )
            connection.commit()

            raise AuthError("An account with this email already exists.")

        user = {
            "id": cursor.lastrowid,
            "name": pending["name"],
            "email": pending["email"]
        }

        connection.execute(
            "DELETE FROM pending_signups WHERE email = ?",
            (email,)
        )

        connection.commit()

    return user


def register_user(name, email, password):
    """Retained for compatibility with existing code."""

    name, email = validate_signup(name, email, password)

    password_hash, password_salt = hash_password(password)
    created_at = now_utc().isoformat()

    try:
        with get_connection() as connection:

            cursor = connection.execute("""
                INSERT INTO users (
                    name, email, password_hash,
                    password_salt, created_at
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                name,
                email,
                password_hash,
                password_salt,
                created_at
            ))

            connection.commit()

            return {
                "id": cursor.lastrowid,
                "name": name,
                "email": email
            }

    except sqlite3.IntegrityError:
        raise AuthError("An account with this email already exists.")


def authenticate_user(email, password):
    email = normalize_email(email)

    if not isinstance(password, str):
        return None

    with get_connection() as connection:

        user = connection.execute("""
            SELECT id, name, email, password_hash, password_salt
            FROM users
            WHERE email = ?
        """, (email,)).fetchone()

    if user is None:
        return None

    if not verify_password(
        password,
        user["password_hash"],
        user["password_salt"]
    ):
        return None

    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"]
    }


def get_or_create_oauth_user(
    provider,
    provider_user_id,
    email,
    name,
    email_verified
):
    """
    Find or create a user for a verified Google or Apple identity.

    Existing provider identities are matched using the provider's
    stable user ID, not just the email address.
    """

    provider = str(provider).strip().lower()

    if provider not in ("google", "apple"):
        raise AuthError("Unsupported login provider.")

    if not isinstance(provider_user_id, str) or not provider_user_id.strip():
        raise AuthError("The provider did not return a valid account ID.")

    provider_user_id = provider_user_id.strip()

    if len(provider_user_id) > 255:
        raise AuthError("Invalid provider account ID.")

    # Accept boolean True or the string "true".
    verified = (
        email_verified is True
        or (
            isinstance(email_verified, str)
            and email_verified.strip().lower() == "true"
        )
    )

    email = normalize_email(email)

    if not isinstance(name, str) or not name.strip():
        name = email.split("@")[0]

    name = name.strip()[:100]

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        # 1. Check whether this provider identity is already linked.
        existing_identity = connection.execute("""
            SELECT users.id, users.name, users.email
            FROM oauth_accounts
            JOIN users ON users.id = oauth_accounts.user_id
            WHERE oauth_accounts.provider = ?
              AND oauth_accounts.provider_user_id = ?
        """, (provider, provider_user_id)).fetchone()

        if existing_identity:
            return {
                "id": existing_identity["id"],
                "name": existing_identity["name"],
                "email": existing_identity["email"]
            }

        # 2. A new identity must have a verified email.
        if not verified:
            raise AuthError(
                "Your email address must be verified by the provider."
            )

        # 3. Find an existing account with the same verified email.
        existing_user = connection.execute("""
            SELECT id, name, email
            FROM users
            WHERE email = ?
        """, (email,)).fetchone()

        if existing_user:
            user = {
                "id": existing_user["id"],
                "name": existing_user["name"],
                "email": existing_user["email"]
            }

        else:
            # 4. Create a new account with a random, unknown password.
            random_password = secrets.token_urlsafe(48)

            password_hash, password_salt = hash_password(
                random_password
            )

            cursor = connection.execute("""
                INSERT INTO users (
                    name, email, password_hash,
                    password_salt, created_at
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                name,
                email,
                password_hash,
                password_salt,
                now_utc().isoformat()
            ))

            user = {
                "id": cursor.lastrowid,
                "name": name,
                "email": email
            }

        # 5. Link the provider identity to the user account.
        connection.execute("""
            INSERT INTO oauth_accounts (
                provider,
                provider_user_id,
                user_id,
                provider_email,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            provider,
            provider_user_id,
            user["id"],
            email,
            now_utc().isoformat()
        ))

        connection.commit()

    return user


def create_session(user_id):
    token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    expires_at = (
        now_utc() + timedelta(days=SESSION_DAYS)
    ).isoformat()

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO sessions (user_id, token_hash, expires_at)
            VALUES (?, ?, ?)
        """, (user_id, token_hash, expires_at))

        connection.commit()

    return token


def get_current_user(token):
    if not token:
        return None

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    with get_connection() as connection:

        session = connection.execute("""
            SELECT
                users.id,
                users.name,
                users.email,
                sessions.expires_at,
                sessions.id AS session_id
            FROM sessions
            JOIN users ON users.id = sessions.user_id
            WHERE sessions.token_hash = ?
        """, (token_hash,)).fetchone()

        if session is None:
            return None

        expiry = datetime.fromisoformat(session["expires_at"])

        if expiry <= now_utc():
            connection.execute(
                "DELETE FROM sessions WHERE id = ?",
                (session["session_id"],)
            )
            connection.commit()
            return None

        return {
            "id": session["id"],
            "name": session["name"],
            "email": session["email"]
        }


def delete_session(token):
    if not token:
        return

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    with get_connection() as connection:

        connection.execute(
            "DELETE FROM sessions WHERE token_hash = ?",
            (token_hash,)
        )

        connection.commit()


init_db()
