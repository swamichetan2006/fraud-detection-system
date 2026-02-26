"""
Behavioral Profiling Engine (SQLite-Based).

Manages user behavioral data (amount statistics, transaction logs) in SQLite.
This module does NOT interact with the ML model; it only manages behavioral data.
"""

import sqlite3
import os
from datetime import datetime
from typing import Optional, Dict, Any

# Database path: database/fraud.db relative to this module's directory.
# Creates database/ folder if it does not exist.
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_DB_DIR = os.path.join(_MODULE_DIR, "database")
_DB_PATH = os.path.join(_DB_DIR, "fraud.db")


def _get_connection() -> sqlite3.Connection:
    """Return a connection to the SQLite database."""
    return sqlite3.connect(_DB_PATH)


def initialize_database() -> None:
    """
    Create database directory and tables if they do not exist.
    Safe to call on every startup.
    """
    os.makedirs(_DB_DIR, exist_ok=True)
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                user_id INTEGER PRIMARY KEY,
                avg_amount REAL NOT NULL,
                std_amount REAL NOT NULL,
                transaction_count INTEGER NOT NULL,
                last_updated TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transaction_logs (
                transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                location TEXT,
                device_id TEXT,
                time TEXT,
                created_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS otp_sessions (
                transaction_id TEXT PRIMARY KEY,
                user_id INTEGER,
                otp_code TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                verified INTEGER NOT NULL DEFAULT 0
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS prediction_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                user_id INTEGER,
                fraud_probability REAL,
                risk_score REAL,
                decision TEXT,
                timestamp TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()


def get_user_profile(user_id: int) -> Dict[str, Any]:
    """
    Return the behavioral profile for the given user.

    If the user does not exist, return a default profile suitable for
    first transaction: avg_amount = amount is not set here (caller uses
    current amount), std_amount = 0, transaction_count = 1.

    Returns:
        dict with keys: avg_amount (float), std_amount (float), transaction_count (int)
    """
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT avg_amount, std_amount, transaction_count FROM user_profiles WHERE user_id = ?",
            (user_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return {
                "avg_amount": None,
                "std_amount": 0.0,
                "transaction_count": 0,
            }
        return {
            "avg_amount": row[0],
            "std_amount": row[1] if row[1] is not None else 0.0,
            "transaction_count": row[2],
        }
    finally:
        conn.close()


def update_user_profile(user_id: int, amount: float) -> None:
    """
    Update the user's running mean and std with a new transaction amount.
    Uses Welford's online algorithm for numerically stable mean and variance.
    """
    profile = get_user_profile(user_id)
    n = profile["transaction_count"]
    avg = profile["avg_amount"]
    std = profile["std_amount"]

    if n == 0:
        new_avg = amount
        new_std = 0.0
        new_count = 1
    else:
        # Running mean: new_avg = old_avg + (amount - old_avg) / (n+1)
        new_count = n + 1
        new_avg = avg + (amount - avg) / new_count
        # Running variance (M2): M2_new = M2_old + (amount - old_avg) * (amount - new_avg)
        # std = sqrt(variance). We store std; variance = std^2, M2 = variance * n
        var_old = (std ** 2) * n if n else 0.0
        m2 = var_old + (amount - avg) * (amount - new_avg)
        new_var = m2 / new_count if new_count else 0.0
        new_std = (new_var ** 0.5) if new_var >= 0 else 0.0

    now = datetime.utcnow().isoformat() + "Z"
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO user_profiles (user_id, avg_amount, std_amount, transaction_count, last_updated)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                avg_amount = excluded.avg_amount,
                std_amount = excluded.std_amount,
                transaction_count = excluded.transaction_count,
                last_updated = excluded.last_updated
            """,
            (user_id, new_avg, new_std, new_count, now),
        )
        conn.commit()
    finally:
        conn.close()


def log_transaction(
    user_id: int,
    amount: float,
    location: Optional[str] = None,
    device_id: Optional[str] = None,
    time: Optional[str] = None,
) -> None:
    """
    Append a row to transaction_logs for the given transaction.
    """
    now = datetime.utcnow().isoformat() + "Z"
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO transaction_logs (user_id, amount, location, device_id, time, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, amount, location or "", device_id or "", time or "", now),
        )
        conn.commit()
    finally:
        conn.close()


def store_otp_session(transaction_id: str, user_id: Optional[int], otp_code: str, expires_at: str) -> None:
    """
    Store an OTP session in otp_sessions table.
    expires_at should be ISO format string (e.g. from datetime.utcnow().isoformat()).
    """
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO otp_sessions (transaction_id, user_id, otp_code, expires_at, verified)
            VALUES (?, ?, ?, ?, 0)
            """,
            (transaction_id, user_id, otp_code, expires_at),
        )
        conn.commit()
    finally:
        conn.close()


def get_otp_session(transaction_id: str) -> Optional[Dict[str, Any]]:
    """Return otp_sessions row as dict or None if not found."""
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT user_id, otp_code, expires_at, verified FROM otp_sessions WHERE transaction_id = ?",
            (transaction_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return {
            "user_id": row[0],
            "otp_code": row[1],
            "expires_at": row[2],
            "verified": row[3],
        }
    finally:
        conn.close()


def verify_otp_and_mark(transaction_id: str, otp: str) -> str:
    """
    Check if transaction exists, not expired, OTP matches. If valid, mark verified.
    Returns "Verified" or "Invalid or Expired".
    """
    session = get_otp_session(transaction_id)
    if session is None:
        return "Invalid or Expired"
    if session["verified"] == 1:
        return "Verified"
    # Expiry: compare ISO strings (UTC) for simplicity
    now_iso = datetime.utcnow().isoformat() + "Z"
    if session["expires_at"] < now_iso:
        return "Invalid or Expired"
    if session["otp_code"] != str(otp).strip():
        return "Invalid or Expired"
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE otp_sessions SET verified = 1 WHERE transaction_id = ?",
            (transaction_id,),
        )
        conn.commit()
    finally:
        conn.close()
    return "Verified"


def log_prediction(
    transaction_id: Optional[str],
    user_id: Optional[int],
    fraud_probability: float,
    risk_score: float,
    decision: str,
) -> None:
    """
    Log a prediction result to prediction_logs table.
    Called after each prediction in serve_model.py for monitoring.
    """
    now = datetime.utcnow().isoformat() + "Z"
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO prediction_logs (transaction_id, user_id, fraud_probability, risk_score, decision, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (transaction_id or "", user_id, fraud_probability, risk_score, decision, now),
        )
        conn.commit()
    finally:
        conn.close()


def get_recent_predictions(limit: int = 100) -> list:
    """
    Retrieve recent predictions from prediction_logs.
    Returns list of dicts for dashboard display.
    """
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT transaction_id, user_id, fraud_probability, risk_score, decision, timestamp
            FROM prediction_logs
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = cursor.fetchall()
        return [
            {
                "transaction_id": row[0],
                "user_id": row[1],
                "fraud_probability": row[2],
                "risk_score": row[3],
                "decision": row[4],
                "timestamp": row[5],
            }
            for row in rows
        ]
    finally:
        conn.close()
