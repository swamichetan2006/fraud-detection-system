"""
Quick test script for the fraud detection system.
Tests prediction endpoint and OTP flow.
"""

import requests
import json
import time
import sys

BASE_URL = "http://localhost:5000"


def test_home():
    """Test home endpoint."""
    print("\n1. Testing home endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"   [OK] Status: {response.status_code}")
        print(f"   [OK] Response: {response.text}")
        return True
    except requests.exceptions.ConnectionError:
        print("   ✗ Error: Flask API is not running!")
        print("   → Start Flask API: cd flask-app && python serve_model.py")
        return False


def test_predict():
    """Test prediction endpoint."""
    print("\n2. Testing /predict endpoint...")
    
    # Test case 1: Normal transaction (should be Approved)
    data_low_risk = [{
        "user_id": 1,
        "signup_time": "2023-01-01 00:00:00",
        "purchase_time": "2023-01-15 10:00:00",
        "purchase_value": 50.0,
        "device_id": "device_1",
        "source": "SEO",
        "browser": "Chrome",
        "sex": "M",
        "age": 30,
        "ip_address": 732758368,
        "country": "US"
    }]
    
    # Test case 2: Medium risk (should trigger OTP; 20k-50k adds +15 risk)
    data_medium_risk = [{
        "user_id": 2,
        "signup_time": "2023-01-01 00:00:00",
        "purchase_time": "2023-01-15 14:30:00",
        "purchase_value": 25000.0,
        "device_id": "device_new",
        "source": "Direct",
        "browser": "Firefox",
        "sex": "F",
        "age": 28,
        "ip_address": 123456789,
        "country": "CA"
    }]
    
    try:
        # Test low risk
        print("   Testing low-risk transaction...")
        response = requests.post(f"{BASE_URL}/predict", json=data_low_risk)
        if response.status_code == 200:
            result = response.json()
            print(f"   [OK] Status: {response.status_code}")
            print(f"   [OK] Decision: {result.get('decision', 'N/A')}")
            print(f"   [OK] Risk Score: {result.get('risk_score', 'N/A')}")
            print(f"   [OK] Fraud Probability: {result.get('fraud_probability', 'N/A'):.4f}")
        else:
            print(f"   ✗ Error: Status {response.status_code}")
            print(f"   Response: {response.text}")
            return None
        
        # Test medium risk (should get OTP)
        print("\n   Testing medium-risk transaction (should trigger OTP)...")
        response = requests.post(f"{BASE_URL}/predict", json=data_medium_risk)
        if response.status_code == 200:
            result = response.json()
            print(f"   [OK] Status: {response.status_code}")
            print(f"   [OK] Decision: {result.get('decision', 'N/A')}")
            print(f"   [OK] Risk Score: {result.get('risk_score', 'N/A')}")
            transaction_id = result.get('transaction_id')
            if transaction_id:
                print(f"   [OK] Transaction ID: {transaction_id}")
                print(f"   -> Check Flask console for OTP code!")
                return transaction_id
            else:
                print("   [WARN] No transaction_id (decision might not be 'OTP Required')")
        else:
            print(f"   [ERROR] Status {response.status_code}")
            print(f"   Response: {response.text}")
        
        return None
        
    except requests.exceptions.ConnectionError:
        print("   [ERROR] Flask API is not running!")
        return None
    except Exception as e:
        print(f"   [ERROR] {e}")
        return None


def test_otp_verify(transaction_id, otp_code):
    """Test OTP verification."""
    print("\n3. Testing /verify-otp endpoint...")
    
    if not transaction_id:
        print("   [WARN] Skipping: No transaction_id available")
        return
    
    if not otp_code:
        print("   [INFO] Please enter OTP code from Flask console:")
        otp_code = input("   OTP: ").strip()
    
    data = {
        "transaction_id": transaction_id,
        "otp": otp_code
    }
    
    try:
        response = requests.post(f"{BASE_URL}/verify-otp", json=data)
        result = response.json()
        print(f"   [OK] Status: {response.status_code}")
        print(f"   [OK] OTP Status: {result.get('otp_status', 'N/A')}")
        
        # Test invalid OTP
        print("\n   Testing invalid OTP...")
        data_invalid = {"transaction_id": transaction_id, "otp": "999999"}
        response_invalid = requests.post(f"{BASE_URL}/verify-otp", json=data_invalid)
        result_invalid = response_invalid.json()
        print(f"   [OK] Status: {response_invalid.status_code}")
        print(f"   [OK] OTP Status: {result_invalid.get('otp_status', 'N/A')}")
        
    except Exception as e:
        print(f"   [ERROR] {e}")


def main():
    """Run all tests."""
    print("=" * 60)
    print("Fraud Detection System - Quick Test")
    print("=" * 60)
    
    # Test 1: Home endpoint
    if not test_home():
        print("\n[FAILED] Cannot proceed: Flask API is not running.")
        print("\nTo start Flask API:")
        print("  cd flask-app")
        print("  python serve_model.py")
        sys.exit(1)
    
    # Test 2: Prediction endpoint
    transaction_id = test_predict()
    
    # Test 3: OTP verification (if OTP was generated)
    if transaction_id:
        print("\n" + "=" * 60)
        print("OTP Verification Test")
        print("=" * 60)
        print("\n[INFO] Check Flask console for the OTP code!")
        print("   Look for: 'OTP for demo (transaction_id=...): XXXXXX'")
        test_otp_verify(transaction_id, None)
    else:
        print("\n[WARN] OTP test skipped (no transaction_id generated)")
        print("   Try a transaction with higher risk_score (40-75) to trigger OTP")
    
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print("[OK] Home endpoint tested")
    print("[OK] Prediction endpoint tested")
    if transaction_id:
        print("[OK] OTP verification tested")
    print("\nNext steps:")
    print("  1. Check database: sqlite3 flask-app/database/fraud.db")
    print("  2. Run model evaluation: cd scripts && python model_evaluation.py")
    print("  3. Launch dashboard: cd dashboard && streamlit run streamlit_dashboard.py")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user.")
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
