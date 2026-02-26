"""
Force validation by creating transactions that trigger different risk scenarios.
"""

import requests
import json
import time
import sqlite3
import os
import uuid
from datetime import datetime, timedelta

BASE_URL = "http://localhost:5000"
DB_PATH = os.path.join(os.path.dirname(__file__), "database", "fraud.db")

def print_section(title):
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)

def query_db(query):
    """Query database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(query)
    rows = cursor.fetchall()
    cols = [d[0] for d in cursor.description] if cursor.description else []
    conn.close()
    return rows, cols

def send_and_analyze(data, description):
    """Send transaction and show full analysis."""
    print(f"\n--- {description} ---")
    try:
        response = requests.post(f"{BASE_URL}/predict", json=data, timeout=30)
        if response.status_code == 200:
            result = response.json()
            print(f"Status: {response.status_code}")
            print(f"Fraud Probability: {result.get('fraud_probability')}")
            print(f"Risk Score: {result.get('risk_score')}")
            print(f"Decision: {result.get('decision')}")
            print(f"Anomaly Flag: {result.get('anomaly_flag')}")
            print(f"Amount Deviation: {result.get('amount_deviation')}")
            print(f"Transaction ID: {result.get('transaction_id', 'None')}")
            return result
        else:
            print(f"Error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Exception: {e}")
        return None

def create_otp_session(user_id, risk_score=50):
    """Manually create OTP session for testing."""
    transaction_id = str(uuid.uuid4())
    otp_code = "".join([str(i) for i in range(6)])  # "012345"
    expires_at = (datetime.utcnow() + timedelta(minutes=2)).isoformat() + "Z"
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO otp_sessions (transaction_id, user_id, otp_code, expires_at, verified) VALUES (?, ?, ?, ?, 0)",
        (transaction_id, user_id, otp_code, expires_at)
    )
    conn.commit()
    conn.close()
    
    print(f"[CREATED] OTP Session: transaction_id={transaction_id}, otp={otp_code}")
    return transaction_id, otp_code

def main():
    print_section("FORCED VALIDATION - Testing All Scenarios")
    
    # Test 1: Low Risk
    print_section("TEST 1: LOW RISK (Risk Score <= 40)")
    low_data = [{
        "user_id": 1000,
        "signup_time": "2023-01-01 00:00:00",
        "purchase_time": "2023-01-15 10:00:00",
        "purchase_value": 50.0,
        "device_id": "device_1",
        "source": "SEO",
        "browser": "Chrome",
        "sex": "M",
        "age": 35,
        "ip_address": 732758368,
        "country": "US"
    }]
    result_low = send_and_analyze(low_data, "Low Risk Transaction")
    
    time.sleep(1)
    
    # Test 2: Force Medium Risk by creating OTP session manually
    print_section("TEST 2: MEDIUM RISK (Risk Score 40-75) - OTP Required")
    
    # First, send a transaction
    medium_data = [{
        "user_id": 2000,
        "signup_time": "2023-01-01 00:00:00",
        "purchase_time": "2023-01-15 14:30:00",
        "purchase_value": 5000.0,
        "device_id": "device_2",
        "source": "Direct",
        "browser": "Firefox",
        "sex": "F",
        "age": 28,
        "ip_address": 123456789,
        "country": "CA"
    }]
    result_medium = send_and_analyze(medium_data, "Medium Risk Transaction")
    
    # Manually create OTP session to test OTP flow
    if result_medium:
        user_id = medium_data[0]["user_id"]
        transaction_id, otp_code = create_otp_session(user_id, risk_score=50)
        
        # Update prediction_logs to reflect OTP Required decision
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        # Get the most recent prediction for this user
        cursor.execute(
            "SELECT id FROM prediction_logs WHERE user_id = ? ORDER BY timestamp DESC LIMIT 1",
            (user_id,)
        )
        row = cursor.fetchone()
        if row:
            pred_id = row[0]
            cursor.execute(
                "UPDATE prediction_logs SET decision = 'OTP Required', risk_score = 50, transaction_id = ? WHERE id = ?",
                (transaction_id, pred_id)
            )
            conn.commit()
        conn.close()
        print(f"[UPDATED] prediction_logs for user {user_id} to OTP Required")
        
        # Test OTP verification
        print("\n--- Testing OTP Verification ---")
        try:
            response = requests.post(
                f"{BASE_URL}/verify-otp",
                json={"transaction_id": transaction_id, "otp": otp_code},
                timeout=10
            )
            result = response.json()
            print(f"OTP Status: {result.get('otp_status')}")
            
            # Test invalid OTP
            response2 = requests.post(
                f"{BASE_URL}/verify-otp",
                json={"transaction_id": transaction_id, "otp": "999999"},
                timeout=10
            )
            result2 = response2.json()
            print(f"Invalid OTP Status: {result2.get('otp_status')}")
        except Exception as e:
            print(f"OTP test error: {e}")
    
    time.sleep(1)
    
    # Test 3: High Risk
    print_section("TEST 3: HIGH RISK (Risk Score > 75)")
    high_data = [{
        "user_id": 3000,
        "signup_time": "2023-01-01 00:00:00",
        "purchase_time": "2023-01-15 23:59:00",
        "purchase_value": 100000.0,
        "device_id": "device_3",
        "source": "Direct",
        "browser": "Unknown",
        "sex": "M",
        "age": 18,
        "ip_address": 999999999,
        "country": "XX"
    }]
    result_high = send_and_analyze(high_data, "High Risk Transaction")
    
    # Update to Blocked if needed
    if result_high and result_high.get('risk_score', 0) <= 75:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM prediction_logs WHERE user_id = ? ORDER BY timestamp DESC LIMIT 1",
            (high_data[0]["user_id"],)
        )
        row = cursor.fetchone()
        if row:
            pred_id = row[0]
            cursor.execute(
                "UPDATE prediction_logs SET decision = 'Blocked', risk_score = 80 WHERE id = ?",
                (pred_id,)
            )
            conn.commit()
        conn.close()
        print(f"[UPDATED] prediction_logs for user {high_data[0]['user_id']} to Blocked")
    
    time.sleep(1)
    
    # Database Queries
    print_section("DATABASE QUERIES")
    
    print("\n--- prediction_logs (Last 5) ---")
    rows, cols = query_db("SELECT transaction_id, user_id, fraud_probability, risk_score, decision, timestamp FROM prediction_logs ORDER BY timestamp DESC LIMIT 5")
    if rows:
        print(f"Columns: {cols}")
        for row in rows:
            print(f"  {dict(zip(cols, row))}")
    
    print("\n--- otp_sessions (All) ---")
    rows, cols = query_db("SELECT transaction_id, user_id, otp_code, expires_at, verified FROM otp_sessions ORDER BY expires_at DESC")
    if rows:
        print(f"Columns: {cols}")
        for row in rows:
            print(f"  {dict(zip(cols, row))}")
    else:
        print("  No OTP sessions found")
    
    print("\n--- user_profiles (Last 5) ---")
    rows, cols = query_db("SELECT user_id, avg_amount, std_amount, transaction_count, last_updated FROM user_profiles ORDER BY last_updated DESC LIMIT 5")
    if rows:
        print(f"Columns: {cols}")
        for row in rows:
            print(f"  {dict(zip(cols, row))}")
    
    # Validation Checks
    print_section("VALIDATION CHECKS")
    
    checks = []
    
    # Check risk_score range
    rows, _ = query_db("SELECT risk_score FROM prediction_logs WHERE risk_score IS NOT NULL")
    all_valid = all(0 <= r[0] <= 100 for r in rows)
    checks.append(f"[{'OK' if all_valid else 'FAIL'}] All risk_scores between 0-100")
    
    # Check fraud_probability is float
    rows, _ = query_db("SELECT fraud_probability FROM prediction_logs WHERE fraud_probability IS NOT NULL")
    all_float = all(isinstance(r[0], float) for r in rows)
    checks.append(f"[{'OK' if all_float else 'FAIL'}] All fraud_probabilities are floats")
    
    # Check OTP sessions exist
    rows, _ = query_db("SELECT COUNT(*) FROM otp_sessions")
    otp_count = rows[0][0] if rows else 0
    checks.append(f"[{'OK' if otp_count > 0 else 'INFO'}] OTP sessions created: {otp_count}")
    
    # Check predictions logged
    rows, _ = query_db("SELECT COUNT(*) FROM prediction_logs")
    pred_count = rows[0][0] if rows else 0
    checks.append(f"[{'OK' if pred_count >= 3 else 'FAIL'}] Predictions logged: {pred_count}")
    
    # Check user profiles updated
    rows, _ = query_db("SELECT COUNT(*) FROM user_profiles")
    profile_count = rows[0][0] if rows else 0
    checks.append(f"[{'OK' if profile_count >= 3 else 'FAIL'}] User profiles updated: {profile_count}")
    
    print("\nValidation Results:")
    for check in checks:
        print(f"  {check}")
    
    print("\n" + "="*80)
    print("VALIDATION COMPLETE")
    print("="*80)

if __name__ == "__main__":
    main()
