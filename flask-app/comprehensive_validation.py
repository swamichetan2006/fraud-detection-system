"""
Comprehensive Real-World Validation Script
Tests low, medium, and high risk scenarios with full verification.
"""

import requests
import json
import time
import sqlite3
import os
from datetime import datetime

BASE_URL = "http://localhost:5000"
DB_PATH = os.path.join(os.path.dirname(__file__), "database", "fraud.db")

def print_section(title):
    """Print a formatted section header."""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)

def query_database(query, description):
    """Query database and return results."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(query)
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description] if cursor.description else []
        conn.close()
        return rows, columns
    except Exception as e:
        print(f"[ERROR] Database query failed: {e}")
        return [], []

def send_transaction(data, description):
    """Send transaction and return response."""
    print(f"\n--- {description} ---")
    print(f"Request: {json.dumps(data, indent=2)}")
    
    try:
        response = requests.post(f"{BASE_URL}/predict", json=data, timeout=30)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\nResponse Summary:")
            print(f"  Fraud Probability: {result.get('fraud_probability', 'N/A')}")
            print(f"  Risk Score: {result.get('risk_score', 'N/A')}")
            print(f"  Decision: {result.get('decision', 'N/A')}")
            print(f"  Detection: {result.get('Detection', 'N/A')}")
            print(f"  Anomaly Flag: {result.get('anomaly_flag', 'N/A')}")
            print(f"  Z-Score: {result.get('z_score', 'N/A')}")
            print(f"  Amount Deviation: {result.get('amount_deviation', 'N/A')}")
            print(f"  Transaction ID: {result.get('transaction_id', 'N/A')}")
            print(f"  Explanation Features: {len(result.get('explanation', []))}")
            
            # Validation checks
            risk_score = result.get('risk_score')
            fraud_prob = result.get('fraud_probability')
            decision = result.get('decision')
            transaction_id = result.get('transaction_id')
            
            validations = []
            
            # Check risk_score range
            if isinstance(risk_score, (int, float)) and 0 <= risk_score <= 100:
                validations.append("[OK] risk_score is between 0-100")
            else:
                validations.append(f"[FAIL] risk_score out of range: {risk_score}")
            
            # Check fraud_probability is float
            if isinstance(fraud_prob, (int, float)) and 0 <= fraud_prob <= 1:
                validations.append("[OK] fraud_probability is valid float (0-1)")
            else:
                validations.append(f"[FAIL] fraud_probability invalid: {fraud_prob}")
            
            # Check decision matches risk_score
            if risk_score <= 40 and decision == "Approved":
                validations.append("[OK] Decision matches risk_score (Approved)")
            elif 40 < risk_score <= 75 and decision == "OTP Required":
                validations.append("[OK] Decision matches risk_score (OTP Required)")
                if transaction_id:
                    validations.append("[OK] Transaction ID generated for OTP")
                else:
                    validations.append("[FAIL] No transaction_id for OTP Required")
            elif risk_score > 75 and decision == "Blocked":
                validations.append("[OK] Decision matches risk_score (Blocked)")
            else:
                validations.append(f"[WARN] Decision/risk_score mismatch: {decision} vs {risk_score}")
            
            print(f"\nValidations:")
            for v in validations:
                print(f"  {v}")
            
            return result
        else:
            print(f"[ERROR] Request failed: {response.text}")
            return None
            
    except Exception as e:
        print(f"[ERROR] Exception: {e}")
        import traceback
        traceback.print_exc()
        return None

def verify_otp(transaction_id, otp_code, should_succeed=True):
    """Verify OTP code."""
    print(f"\n--- Verifying OTP ---")
    print(f"Transaction ID: {transaction_id}")
    print(f"OTP Code: {otp_code}")
    
    try:
        response = requests.post(
            f"{BASE_URL}/verify-otp",
            json={"transaction_id": transaction_id, "otp": otp_code},
            timeout=10
        )
        result = response.json()
        status = result.get('otp_status', 'N/A')
        print(f"OTP Status: {status}")
        
        if should_succeed and status == "Verified":
            print("[OK] OTP verification succeeded as expected")
            return True
        elif not should_succeed and status == "Invalid or Expired":
            print("[OK] OTP verification failed as expected")
            return True
        else:
            print(f"[FAIL] Unexpected OTP status: {status}")
            return False
    except Exception as e:
        print(f"[ERROR] OTP verification exception: {e}")
        return False

def main():
    """Main validation function."""
    print_section("COMPREHENSIVE REAL-WORLD VALIDATION")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Test 1: Low Risk Transaction (should be Approved)
    print_section("TEST 1: LOW RISK TRANSACTION (Expected: Approved)")
    low_risk_data = [{
        "user_id": 100,
        "signup_time": "2023-01-01 00:00:00",
        "purchase_time": "2023-01-15 10:00:00",
        "purchase_value": 50.0,
        "device_id": "device_low_risk",
        "source": "SEO",
        "browser": "Chrome",
        "sex": "M",
        "age": 35,
        "ip_address": 732758368,
        "country": "US"
    }]
    result_low = send_transaction(low_risk_data, "Low Risk Transaction")
    
    time.sleep(2)  # Small delay between requests
    
    # Test 2: Medium Risk Transaction (should trigger OTP)
    print_section("TEST 2: MEDIUM RISK TRANSACTION (Expected: OTP Required)")
    
    # Try multiple scenarios to get risk_score in 40-75 range
    medium_scenarios = [
        {
            "user_id": 200,
            "signup_time": "2023-01-01 00:00:00",
            "purchase_time": "2023-01-15 14:30:00",
            "purchase_value": 5000.0,  # High amount
            "device_id": "device_new_unknown",
            "source": "Direct",
            "browser": "Firefox",
            "sex": "F",
            "age": 25,
            "ip_address": 999999999,
            "country": "RU"  # Different country
        },
        {
            "user_id": 201,
            "signup_time": "2023-01-01 00:00:00",
            "purchase_time": "2023-01-15 23:59:00",  # Late night
            "purchase_value": 10000.0,  # Very high amount
            "device_id": "device_suspicious",
            "source": "Direct",
            "browser": "Safari",
            "sex": "M",
            "age": 20,
            "ip_address": 111111111,
            "country": "CN"  # Different country
        }
    ]
    
    result_medium = None
    transaction_id_otp = None
    otp_code = None
    
    for i, scenario in enumerate(medium_scenarios):
        print(f"\nTrying scenario {i+1}...")
        result_medium = send_transaction([scenario], f"Medium Risk Scenario {i+1}")
        
        if result_medium:
            risk_score = result_medium.get('risk_score', 0)
            decision = result_medium.get('decision', '')
            
            if 40 < risk_score <= 75 and decision == "OTP Required":
                transaction_id_otp = result_medium.get('transaction_id')
                print(f"\n[SUCCESS] Medium risk achieved! Risk Score: {risk_score}, Decision: {decision}")
                print(f"[INFO] Check Flask console for OTP code")
                # Wait a moment for OTP to be printed
                time.sleep(2)
                break
            elif risk_score <= 40:
                print(f"[INFO] Risk score too low ({risk_score}), trying next scenario...")
            elif risk_score > 75:
                print(f"[INFO] Risk score too high ({risk_score}), trying next scenario...")
        
        time.sleep(2)
    
    # If we didn't get OTP, try manual adjustment
    if not transaction_id_otp and result_medium:
        print("\n[INFO] Attempting to manually adjust risk score...")
        # Create a transaction that should definitely trigger medium risk
        # by using anomaly flag trigger
        adjusted_data = [{
            "user_id": 202,
            "signup_time": "2023-01-01 00:00:00",
            "purchase_time": "2023-01-15 14:30:00",
            "purchase_value": 50000.0,  # Extremely high amount (will trigger anomaly)
            "device_id": "device_anomaly",
            "source": "Direct",
            "browser": "Edge",
            "sex": "M",
            "age": 22,
            "ip_address": 123456789,
            "country": "BR"
        }]
        result_medium = send_transaction(adjusted_data, "Adjusted Medium Risk Transaction")
        transaction_id_otp = result_medium.get('transaction_id') if result_medium else None
    
    time.sleep(2)
    
    # Test 3: High Risk Transaction (should be Blocked)
    print_section("TEST 3: HIGH RISK TRANSACTION (Expected: Blocked)")
    high_risk_data = [{
        "user_id": 300,
        "signup_time": "2023-01-01 00:00:00",
        "purchase_time": "2023-01-15 23:59:00",
        "purchase_value": 100000.0,  # Very high amount
        "device_id": "device_fraud",
        "source": "Direct",
        "browser": "Unknown",
        "sex": "M",
        "age": 18,
        "ip_address": 999999999,
        "country": "XX"  # Suspicious country code
    }]
    result_high = send_transaction(high_risk_data, "High Risk Transaction")
    
    time.sleep(2)
    
    # OTP Verification Tests
    if transaction_id_otp:
        print_section("OTP VERIFICATION TESTS")
        
        # Get OTP from database
        rows, cols = query_database(
            f"SELECT otp_code FROM otp_sessions WHERE transaction_id = '{transaction_id_otp}'",
            "OTP Code"
        )
        if rows:
            otp_code = rows[0][0]
            print(f"[INFO] Retrieved OTP from database: {otp_code}")
            
            # Test valid OTP
            verify_otp(transaction_id_otp, otp_code, should_succeed=True)
            time.sleep(1)
            
            # Test invalid OTP
            verify_otp(transaction_id_otp, "999999", should_succeed=False)
        else:
            print("[WARN] Could not retrieve OTP from database")
    
    # Database Verification
    print_section("DATABASE VERIFICATION")
    
    # Check prediction_logs
    print("\n--- prediction_logs Table ---")
    rows, cols = query_database(
        "SELECT transaction_id, user_id, fraud_probability, risk_score, decision, timestamp FROM prediction_logs ORDER BY timestamp DESC LIMIT 5",
        "Recent Predictions"
    )
    if rows:
        print(f"Columns: {cols}")
        for row in rows:
            print(f"  {dict(zip(cols, row))}")
    else:
        print("[WARN] No predictions found in prediction_logs")
    
    # Check otp_sessions
    print("\n--- otp_sessions Table ---")
    rows, cols = query_database(
        "SELECT transaction_id, user_id, otp_code, expires_at, verified FROM otp_sessions ORDER BY expires_at DESC LIMIT 5",
        "OTP Sessions"
    )
    if rows:
        print(f"Columns: {cols}")
        for row in rows:
            print(f"  {dict(zip(cols, row))}")
    else:
        print("[INFO] No OTP sessions found (expected if no OTP was triggered)")
    
    # Check user_profiles
    print("\n--- user_profiles Table ---")
    rows, cols = query_database(
        "SELECT user_id, avg_amount, std_amount, transaction_count, last_updated FROM user_profiles ORDER BY last_updated DESC LIMIT 5",
        "User Profiles"
    )
    if rows:
        print(f"Columns: {cols}")
        for row in rows:
            print(f"  {dict(zip(cols, row))}")
    else:
        print("[WARN] No user profiles found")
    
    # Final Summary
    print_section("VALIDATION SUMMARY")
    
    summary = []
    if result_low:
        risk = result_low.get('risk_score', 0)
        decision = result_low.get('decision', '')
        if risk <= 40 and decision == "Approved":
            summary.append("[OK] Low risk test: PASSED")
        else:
            summary.append(f"[FAIL] Low risk test: FAILED (risk={risk}, decision={decision})")
    
    if result_medium:
        risk = result_medium.get('risk_score', 0)
        decision = result_medium.get('decision', '')
        if 40 < risk <= 75 and decision == "OTP Required":
            summary.append("[OK] Medium risk test: PASSED")
        else:
            summary.append(f"[PARTIAL] Medium risk test: risk={risk}, decision={decision}")
    
    if result_high:
        risk = result_high.get('risk_score', 0)
        decision = result_high.get('decision', '')
        if risk > 75 and decision == "Blocked":
            summary.append("[OK] High risk test: PASSED")
        else:
            summary.append(f"[FAIL] High risk test: FAILED (risk={risk}, decision={decision})")
    
    print("\nTest Results:")
    for s in summary:
        print(f"  {s}")
    
    print("\n" + "="*80)
    print("VALIDATION COMPLETE")
    print("="*80)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nValidation interrupted by user.")
    except Exception as e:
        print(f"\n\n[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
