"""
Manual test script - Shows full JSON response from /predict endpoint.
"""

import requests
import json
import time
import sys

BASE_URL = "http://localhost:5000"

def wait_for_server(max_retries=30):
    """Wait for Flask server to be ready."""
    print("Waiting for Flask server to start...")
    for i in range(max_retries):
        try:
            response = requests.get(f"{BASE_URL}/", timeout=2)
            if response.status_code == 200:
                print(f"[OK] Server is ready! (attempt {i+1})")
                return True
        except requests.exceptions.ConnectionError:
            if i < max_retries - 1:
                print(f"  Waiting... (attempt {i+1}/{max_retries})")
                time.sleep(1)
            else:
                print("[ERROR] Server did not start in time")
                return False
        except Exception as e:
            print(f"  Error checking server: {e}")
            time.sleep(1)
    return False

def test_predict():
    """Test /predict endpoint and show full JSON response."""
    print("\n" + "="*80)
    print("TESTING /predict ENDPOINT")
    print("="*80)
    
    # Sample transaction data
    test_data = [{
        "user_id": 1,
        "signup_time": "2023-01-01 00:00:00",
        "purchase_time": "2023-01-15 14:30:00",
        "purchase_value": 150.50,
        "device_id": "device_123",
        "source": "SEO",
        "browser": "Chrome",
        "sex": "M",
        "age": 35,
        "ip_address": 732758368,
        "country": "US"
    }]
    
    print("\nRequest URL:", f"{BASE_URL}/predict")
    print("\nRequest JSON:")
    print(json.dumps(test_data, indent=2))
    
    try:
        print("\nSending POST request...")
        response = requests.post(
            f"{BASE_URL}/predict",
            json=test_data,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"\nResponse Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            print("\n" + "="*80)
            print("SUCCESS! Full JSON Response:")
            print("="*80)
            try:
                result = response.json()
                print(json.dumps(result, indent=2))
                
                # Extract key fields
                print("\n" + "="*80)
                print("Key Fields Extracted:")
                print("="*80)
                print(f"Fraud Probability: {result.get('fraud_probability', 'N/A')}")
                print(f"Risk Score: {result.get('risk_score', 'N/A')}")
                print(f"Decision: {result.get('decision', 'N/A')}")
                print(f"Anomaly Flag: {result.get('anomaly_flag', 'N/A')}")
                print(f"Z-Score: {result.get('z_score', 'N/A')}")
                print(f"Amount Deviation: {result.get('amount_deviation', 'N/A')}")
                if 'transaction_id' in result:
                    print(f"Transaction ID: {result.get('transaction_id', 'N/A')}")
                if 'explanation' in result:
                    print(f"SHAP Explanation Features: {len(result.get('explanation', []))} features")
                
                return True
            except json.JSONDecodeError as e:
                print(f"\n[ERROR] Error parsing JSON: {e}")
                print(f"Raw response: {response.text[:500]}")
                return False
        else:
            print("\n" + "="*80)
            print(f"ERROR! Status Code: {response.status_code}")
            print("="*80)
            print("Response Body:")
            print(response.text)
            return False
            
    except requests.exceptions.ConnectionError:
        print("\n[ERROR] Connection Error: Flask server is not running!")
        print("   Start the server with: python serve_model.py")
        return False
    except requests.exceptions.Timeout:
        print("\n[ERROR] Request Timeout: Server took too long to respond")
        return False
    except Exception as e:
        print(f"\n[ERROR] Unexpected Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main test function."""
    print("="*80)
    print("FRAUD DETECTION SYSTEM - MANUAL TEST")
    print("="*80)
    
    # Wait for server
    if not wait_for_server():
        print("\n❌ Cannot connect to Flask server. Make sure it's running!")
        sys.exit(1)
    
    # Test prediction
    success = test_predict()
    
    if success:
        print("\n" + "="*80)
        print("[SUCCESS] TEST PASSED - Status Code 200 Received!")
        print("="*80)
        sys.exit(0)
    else:
        print("\n" + "="*80)
        print("[FAILED] TEST FAILED")
        print("="*80)
        sys.exit(1)

if __name__ == "__main__":
    main()
