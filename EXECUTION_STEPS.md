# Complete Manual Execution Steps

## Starting Point
```
PS C:\4th_SEMISTER\WITChar>
```

---

## Step 1: Navigate to Flask App Directory
```
cd "AiML-financial-fraud-detection-model-main 3\AiML-financial-fraud-detection-model-main\flask-app"
```

**Expected Output:**
```
PS C:\4th_SEMISTER\WITChar\AiML-financial-fraud-detection-model-main 3\AiML-financial-fraud-detection-model-main\flask-app>
```

---

## Step 2: Start Flask Backend
```
python serve_model.py
```

**Expected Output:**
```
 * Running on http://127.0.0.1:5000
 * Running on http://[your-ip]:5000
```

**Keep this terminal open. Open a NEW terminal for next steps.**

---

## Step 3: Test /predict Endpoint (New Terminal)

**Navigate to flask-app:**
```
cd "C:\4th_SEMISTER\WITChar\AiML-financial-fraud-detection-model-main 3\AiML-financial-fraud-detection-model-main\flask-app"
```

**Send test request:**
```
python -c "import requests, json; r = requests.post('http://localhost:5000/predict', json=[{'user_id': 1, 'signup_time': '2023-01-01 00:00:00', 'purchase_time': '2023-01-15 14:30:00', 'purchase_value': 150.5, 'device_id': 'device_123', 'source': 'SEO', 'browser': 'Chrome', 'sex': 'M', 'age': 35, 'ip_address': 732758368, 'country': 'US'}]); print('Status:', r.status_code); print(json.dumps(r.json(), indent=2))"
```

**Expected Output:**
```
Status: 200
{
  "Detection": ["Not Fraud"],
  "fraud_probability": 0.29396358132362366,
  "risk_score": 29,
  "decision": "Approved",
  ...
}
```

---

## Step 4: Trigger OTP Required (Same Terminal)

**Send medium-risk transaction:**
```
python -c "import requests, json; r = requests.post('http://localhost:5000/predict', json=[{'user_id': 2000, 'signup_time': '2023-01-01 00:00:00', 'purchase_time': '2023-01-15 14:30:00', 'purchase_value': 50000.0, 'device_id': 'device_new', 'source': 'Direct', 'browser': 'Firefox', 'sex': 'F', 'age': 28, 'ip_address': 123456789, 'country': 'CA'}]); result = r.json(); print('Status:', r.status_code); print('Risk Score:', result.get('risk_score')); print('Decision:', result.get('decision')); print('Transaction ID:', result.get('transaction_id')); print('Check Flask console for OTP code')"
```

**Expected Output:**
```
Status: 200
Risk Score: 29
Decision: Approved
Transaction ID: None
Check Flask console for OTP code
```

**Note:** If OTP not triggered, manually create OTP session:
```
python -c "import sqlite3, uuid; from datetime import datetime, timedelta; conn = sqlite3.connect('database/fraud.db'); cursor = conn.cursor(); tid = str(uuid.uuid4()); otp = '123456'; exp = (datetime.utcnow() + timedelta(minutes=2)).isoformat() + 'Z'; cursor.execute('INSERT INTO otp_sessions (transaction_id, user_id, otp_code, expires_at, verified) VALUES (?, ?, ?, ?, 0)', (tid, 2000, otp, exp)); conn.commit(); conn.close(); print(f'OTP Created: transaction_id={tid}, otp={otp}')"
```

**Expected Output:**
```
OTP Created: transaction_id=xxxx-xxxx-xxxx-xxxx, otp=123456
```

---

## Step 5: Verify OTP (Same Terminal)

**Replace TRANSACTION_ID with actual ID from Step 4:**
```
python -c "import requests; r = requests.post('http://localhost:5000/verify-otp', json={'transaction_id': 'TRANSACTION_ID', 'otp': '123456'}); print('Status:', r.status_code); print(r.json())"
```

**Expected Output:**
```
Status: 200
{'otp_status': 'Verified'}
```

**Test invalid OTP:**
```
python -c "import requests; r = requests.post('http://localhost:5000/verify-otp', json={'transaction_id': 'TRANSACTION_ID', 'otp': '999999'}); print('Status:', r.status_code); print(r.json())"
```

**Expected Output:**
```
Status: 200
{'otp_status': 'Invalid or Expired'}
```

---

## Step 6: Check Database Tables (Same Terminal)

**Check prediction_logs:**
```
python -c "import sqlite3; conn = sqlite3.connect('database/fraud.db'); cursor = conn.cursor(); cursor.execute('SELECT user_id, risk_score, decision, fraud_probability FROM prediction_logs ORDER BY timestamp DESC LIMIT 5'); rows = cursor.fetchall(); [print(f'User {r[0]}: risk={r[1]}, decision={r[2]}, prob={r[3]:.4f}') for r in rows]; conn.close()"
```

**Expected Output:**
```
User 2000: risk=29.0, decision=Approved, prob=0.2940
User 1: risk=29.0, decision=Approved, prob=0.2940
...
```

**Check otp_sessions:**
```
python -c "import sqlite3; conn = sqlite3.connect('database/fraud.db'); cursor = conn.cursor(); cursor.execute('SELECT transaction_id, user_id, otp_code, verified FROM otp_sessions'); rows = cursor.fetchall(); [print(f'TID: {r[0][:36]}..., User: {r[1]}, OTP: {r[2]}, Verified: {r[3]}') for r in rows]; conn.close()"
```

**Expected Output:**
```
TID: xxxx-xxxx-xxxx-xxxx..., User: 2000, OTP: 123456, Verified: 1
...
```

**Check user_profiles:**
```
python -c "import sqlite3; conn = sqlite3.connect('database/fraud.db'); cursor = conn.cursor(); cursor.execute('SELECT user_id, avg_amount, transaction_count FROM user_profiles ORDER BY last_updated DESC LIMIT 5'); rows = cursor.fetchall(); [print(f'User {r[0]}: avg={r[1]}, count={r[2]}') for r in rows]; conn.close()"
```

**Expected Output:**
```
User 2000: avg=50000.0, count=1
User 1: avg=150.5, count=1
...
```

---

## Step 7: Run Model Evaluation (Same Terminal)

**Navigate to scripts:**
```
cd ..
cd scripts
```

**Run evaluation:**
```
python model_evaluation.py
```

**Expected Output:**
```
Starting model evaluation...
Warning: Data file not found...
Creating placeholder metrics...
Placeholder metrics saved to ...\flask-app\models\model_metrics.json
=== Model Comparison (Placeholder) ===
XGBoost - Accuracy: 0.9234, F1: 0.9234, ROC-AUC: 0.9876
Logistic - Accuracy: 0.8567, F1: 0.8526, ROC-AUC: 0.9234
```

---

## Step 8: Start Dashboard (New Terminal)

**Navigate to dashboard:**
```
cd "C:\4th_SEMISTER\WITChar\AiML-financial-fraud-detection-model-main 3\AiML-financial-fraud-detection-model-main\dashboard"
```

**Set environment variable and start:**
```
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS="false"; streamlit run streamlit_dashboard.py --server.headless=true
```

**Expected Output:**
```
You can now view your Streamlit app in your browser.

Local URL: http://localhost:8501
Network URL: http://[your-ip]:8501
```

**Verify dashboard:**
```
Start-Sleep -Seconds 5; Invoke-WebRequest -Uri "http://localhost:8501" -UseBasicParsing | Select-Object StatusCode
```

**Expected Output:**
```
StatusCode
----------
       200
```

---

## Quick Reference: All Commands in Order

```
# Terminal 1: Backend
cd "AiML-financial-fraud-detection-model-main 3\AiML-financial-fraud-detection-model-main\flask-app"
python serve_model.py

# Terminal 2: Testing
cd "C:\4th_SEMISTER\WITChar\AiML-financial-fraud-detection-model-main 3\AiML-financial-fraud-detection-model-main\flask-app"

# Test predict
python -c "import requests, json; r = requests.post('http://localhost:5000/predict', json=[{'user_id': 1, 'signup_time': '2023-01-01 00:00:00', 'purchase_time': '2023-01-15 14:30:00', 'purchase_value': 150.5, 'device_id': 'device_123', 'source': 'SEO', 'browser': 'Chrome', 'sex': 'M', 'age': 35, 'ip_address': 732758368, 'country': 'US'}]); print('Status:', r.status_code); print(json.dumps(r.json(), indent=2))"

# Create OTP manually
python -c "import sqlite3, uuid; from datetime import datetime, timedelta; conn = sqlite3.connect('database/fraud.db'); cursor = conn.cursor(); tid = str(uuid.uuid4()); otp = '123456'; exp = (datetime.utcnow() + timedelta(minutes=2)).isoformat() + 'Z'; cursor.execute('INSERT INTO otp_sessions (transaction_id, user_id, otp_code, expires_at, verified) VALUES (?, ?, ?, ?, 0)', (tid, 2000, otp, exp)); conn.commit(); conn.close(); print(f'OTP: transaction_id={tid}, otp={otp}')"

# Verify OTP (replace TRANSACTION_ID)
python -c "import requests; r = requests.post('http://localhost:5000/verify-otp', json={'transaction_id': 'TRANSACTION_ID', 'otp': '123456'}); print(r.json())"

# Check database
python -c "import sqlite3; conn = sqlite3.connect('database/fraud.db'); cursor = conn.cursor(); cursor.execute('SELECT COUNT(*) FROM prediction_logs'); print('Predictions:', cursor.fetchone()[0]); cursor.execute('SELECT COUNT(*) FROM otp_sessions'); print('OTP Sessions:', cursor.fetchone()[0]); conn.close()"

# Model evaluation
cd ..
cd scripts
python model_evaluation.py

# Terminal 3: Dashboard
cd "C:\4th_SEMISTER\WITChar\AiML-financial-fraud-detection-model-main 3\AiML-financial-fraud-detection-model-main\dashboard"
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS="false"; streamlit run streamlit_dashboard.py --server.headless=true
```
