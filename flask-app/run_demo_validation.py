"""
Full System Validation for Live Demo.
Run this AFTER starting the Flask backend (python serve_model.py).
"""
import requests
import sqlite3
import os

BASE = "http://localhost:5000"
DB_PATH = os.path.join(os.path.dirname(__file__), "database", "fraud.db")


def get_db_count():
    """Return prediction_logs row count."""
    try:
        if not os.path.exists(DB_PATH):
            return 0
        conn = sqlite3.connect(DB_PATH)
        cur = conn.execute("SELECT COUNT(*) FROM prediction_logs")
        n = cur.fetchone()[0]
        conn.close()
        return n
    except Exception:
        return -1


def run_transaction(name, payload, expected_decision):
    """Run one transaction and print results."""
    print(f"\n{'='*50}")
    print(f"===== {name} =====")
    print(f"{'='*50}")
    try:
        r = requests.post(f"{BASE}/predict", json=payload, timeout=30)
        if r.status_code != 200:
            print(f"FAIL: HTTP {r.status_code} - {r.text[:300]}")
            return False
        j = r.json()
        fp = j.get("fraud_probability", 0)
        rs = j.get("risk_score")
        dec = j.get("decision", "N/A")
        tid = j.get("transaction_id")
        otp = j.get("otp_code")
        print(f"  fraud_probability: {fp:.4f}")
        print(f"  risk_score:       {rs}")
        print(f"  decision:         {dec}")
        if tid:
            print(f"  transaction_id:   {tid}")
        if otp:
            print(f"  otp_code:         {otp}")
        print(f"  DB row count:     {get_db_count()}")
        ok = dec == expected_decision
        if ok:
            print(f"  [OK] Expected {expected_decision} -> Got {dec}")
        else:
            print(f"  [FAIL] Expected {expected_decision} -> Got {dec}")
        return ok, j
    except requests.exceptions.ConnectionError:
        print("  [FAIL] Backend not running. Start with: python serve_model.py")
        return False, None
    except Exception as e:
        print(f"  [FAIL] {e}")
        return False, None


def verify_otp(tid, otp, expected="Verified"):
    """Verify OTP and print result."""
    r = requests.post(f"{BASE}/verify-otp", json={"transaction_id": tid, "otp": otp}, timeout=5)
    j = r.json() if r.ok else {}
    status = j.get("otp_status", "N/A")
    print(f"  OTP verify ({otp}): {status}")
    return status == expected


def main():
    print("\n" + "=" * 60)
    print("PHASE 1 — FULL SYSTEM VALIDATION")
    print("=" * 60)
    print("\nStep 1: Ensure Flask backend is running at http://localhost:5000")
    print("Step 2: Running three transactions...\n")

    base = {
        "user_id": 1,
        "signup_time": "2023-01-01 00:00:00",
        "purchase_time": "2023-01-15 10:00:00",
        "device_id": "device_1",
        "source": "SEO",
        "browser": "Chrome",
        "sex": "M",
        "age": 30,
        "ip_address": 732758368,
        "country": "US",
    }

    # LOW RISK
    ok1, _ = run_transaction(
        "LOW RISK TEST (purchase_value=50)",
        [{**base, "purchase_value": 50.0}],
        "Approved",
    )

    # OTP TEST (demo=True to get otp in response)
    ok2, j2 = run_transaction(
        "OTP TEST (purchase_value=25000)",
        [{**base, "user_id": 2, "purchase_value": 25000.0, "demo": True}],
        "OTP Required",
    )
    if ok2 and j2 and j2.get("transaction_id") and j2.get("otp_code"):
        tid = j2["transaction_id"]
        otp = j2["otp_code"]
        print(f"\n  --- OTP Verification ---")
        print(f"  Generated OTP: {otp}")
        # Test INVALID first (before session is verified)
        v2 = verify_otp(tid, "999999", "Invalid or Expired")
        v1 = verify_otp(tid, otp, "Verified")
        print(f"  Invalid OTP: {'[OK]' if v2 else '[FAIL]'}")
        print(f"  Valid OTP:   {'[OK]' if v1 else '[FAIL]'}")

    # HIGH RISK
    ok3, _ = run_transaction(
        "HIGH RISK TEST (purchase_value=100000)",
        [{**base, "user_id": 3, "purchase_value": 100000.0}],
        "Blocked",
    )

    print("\n" + "=" * 60)
    if ok1 and ok2 and ok3:
        print("VALIDATION PASSED")
    else:
        print("VALIDATION FAILED - check output above")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
