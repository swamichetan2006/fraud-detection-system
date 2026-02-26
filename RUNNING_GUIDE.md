# Complete Guide: Running the Fraud Detection System Locally

This guide walks you through running the entire fraud detection system step-by-step.

---

## Prerequisites

1. **Python 3.8+** installed
2. **Required packages** installed:
   ```bash
   pip install flask flask-cors pandas numpy scikit-learn xgboost shap lime joblib plotly streamlit
   ```

3. **Project structure** should include:
   - `flask-app/` - Flask API server
   - `scripts/` - Model evaluation scripts
   - `dashboard/` - Streamlit dashboard
   - `flask-app/models/` - Model files directory
   - `data/model_input/` - Training data directory

---

## Step 1: Start Flask API

### 1.1 Navigate to Flask App Directory

```bash
cd flask-app
```

### 1.2 Verify Model File Exists

Ensure `models/fraud_detection_xgb_model.pkl` exists. If not, you may need to train the model first.

### 1.3 Start the Flask Server

```bash
python serve_model.py
```

**Expected Output:**
```
 * Running on http://127.0.0.1:5000
 * Running on http://[your-ip]:5000
```

**Note:** The database (`database/fraud.db`) will be automatically created on first run.

### 1.4 Verify API is Running

Open a browser and visit: `http://localhost:5000/`

**Expected Response:**
```
Welcome to ML based fraud detction
```

---

## Step 2: Test /predict Endpoint

### 2.1 Prepare Sample JSON

Create a file `test_predict.json` with the following content:

```json
[
  {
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
  }
]
```

### 2.2 Test Using cURL (Command Line)

```bash
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d @test_predict.json
```

### 2.3 Test Using Python Script

Create `test_api.py`:

```python
import requests
import json

url = "http://localhost:5000/predict"
data = [{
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

response = requests.post(url, json=data)
print(json.dumps(response.json(), indent=2))
```

Run:
```bash
python test_api.py
```

### 2.4 Expected Response Structure

```json
{
  "Detection": ["Not Fraud"],
  "risk_score": [45],
  "decision": ["VERIFY"],
  "alert_message": ["Additional verification required."],
  "SHAP_Explanation": "SHAP bar plot generated (matplotlib object not included in JSON)",
  "LIME_Explanation": "<html>...</html>",
  "fraud_probability": 0.45,
  "risk_score": 50,
  "decision": "OTP Required",
  "amount_deviation": 0.0,
  "z_score": 0.0,
  "anomaly_flag": 0,
  "explanation": [
    {"feature": "purchase_value_log", "impact": 0.15},
    {"feature": "hour_of_day", "impact": -0.08}
  ],
  "risk_scores": [45],
  "decisions": ["VERIFY"],
  "transaction_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
}
```

**Key Fields Explained:**
- `fraud_probability`: 0-1 probability of fraud
- `risk_score`: 0-100 adaptive risk score
- `decision`: "Approved", "OTP Required", or "Blocked"
- `transaction_id`: Only present if decision is "OTP Required"
- `explanation`: Top SHAP features contributing to prediction

---

## Step 3: Test OTP Flow

### 3.1 Trigger OTP Required Decision

Send a transaction that results in `decision: "OTP Required"` (risk_score between 40-75):

```json
[
  {
    "user_id": 2,
    "signup_time": "2023-01-01 00:00:00",
    "purchase_time": "2023-01-15 14:30:00",
    "purchase_value": 5000.00,
    "device_id": "device_new",
    "source": "Direct",
    "browser": "Firefox",
    "sex": "F",
    "age": 28,
    "ip_address": 123456789,
    "country": "CA"
  }
]
```

**Check Console Output:**
You should see:
```
OTP for demo (transaction_id=...): 123456
```

**Note the `transaction_id` from the response.**

### 3.2 Verify OTP

Create `test_otp.py`:

```python
import requests
import json

# Use the transaction_id from Step 3.1
transaction_id = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
otp_code = "123456"  # From console output

url = "http://localhost:5000/verify-otp"
data = {
    "transaction_id": transaction_id,
    "otp": otp_code
}

response = requests.post(url, json=data)
print(json.dumps(response.json(), indent=2))
```

**Expected Response (Valid OTP):**
```json
{
  "otp_status": "Verified"
}
```

**Expected Response (Invalid/Expired OTP):**
```json
{
  "otp_status": "Invalid or Expired"
}
```

### 3.3 Test Invalid OTP

```python
data = {
    "transaction_id": transaction_id,
    "otp": "999999"  # Wrong OTP
}
```

**Expected:** `{"otp_status": "Invalid or Expired"}`

### 3.4 Test Expired OTP

Wait 2+ minutes after OTP generation, then try to verify. Should return "Invalid or Expired".

---

## Step 4: Run Model Evaluation

### 4.1 Navigate to Scripts Directory

```bash
cd scripts
```

### 4.2 Run Evaluation Script

```bash
python model_evaluation.py
```

### 4.3 Expected Output

```
Starting model evaluation...
Loading data...
Applying feature engineering...
Loading models...
Evaluating XGBoost model...
Evaluating Logistic Regression model...

Metrics saved to ../flask-app/models/model_metrics.json

=== Model Comparison ===
XGBoost - Accuracy: 0.9234, F1: 0.9123, ROC-AUC: 0.9876
Logistic - Accuracy: 0.8567, F1: 0.8432, ROC-AUC: 0.9234
```

### 4.4 Verify Output File

Check that `flask-app/models/model_metrics.json` was created:

```bash
cat ../flask-app/models/model_metrics.json
```

**Expected Structure:**
```json
{
  "XGBoost": {
    "accuracy": 0.9234,
    "precision": 0.9123,
    "recall": 0.9345,
    "f1": 0.9234,
    "roc_auc": 0.9876,
    "confusion_matrix": {
      "tn": 500,
      "fp": 20,
      "fn": 15,
      "tp": 465
    },
    "roc_curve": {
      "fpr": [0.0, 0.01, ...],
      "tpr": [0.0, 0.05, ...]
    }
  },
  "Logistic": {
    ...
  }
}
```

---

## Step 5: Launch Streamlit Dashboard

### 5.1 Install Streamlit (if not already installed)

```bash
pip install streamlit plotly
```

### 5.2 Navigate to Dashboard Directory

```bash
cd dashboard
```

### 5.3 Launch Dashboard

```bash
streamlit run streamlit_dashboard.py
```

### 5.4 Expected Output

```
You can now view your Streamlit app in your browser.

Local URL: http://localhost:8501
Network URL: http://[your-ip]:8501
```

### 5.5 Dashboard Features

The dashboard should display:

1. **Key Metrics Cards** (top row):
   - Total Predictions
   - Fraud Detected
   - OTP Required
   - Avg Risk Score

2. **Fraud vs Legitimate Pie Chart**: Distribution of decisions

3. **Risk Score Distribution**: Histogram of risk scores

4. **Confusion Matrix**: Model performance visualization

5. **ROC Curve**: Comparison of XGBoost vs Logistic

6. **Model Comparison Table**: Side-by-side metrics

7. **False Positive Rate**: Analysis table

8. **Recent Transactions Table**: Last 50 predictions

9. **Fraud Heatmap**: Geographic fraud patterns

### 5.6 Dashboard Updates

- Data refreshes automatically every 10 seconds
- Use sidebar filters to adjust time range
- Model metrics require running `model_evaluation.py` to update

---

## Step 6: Verify Database Updates

### 6.1 Check Database Location

The database is located at: `flask-app/database/fraud.db`

### 6.2 Using SQLite Command Line

```bash
cd flask-app
sqlite3 database/fraud.db
```

### 6.3 View Tables

```sql
.tables
```

**Expected Tables:**
- `user_profiles`
- `transaction_logs`
- `otp_sessions`
- `prediction_logs`

### 6.4 Query User Profiles

```sql
SELECT * FROM user_profiles LIMIT 5;
```

**Expected Output:**
```
user_id | avg_amount | std_amount | transaction_count | last_updated
--------|------------|------------|-------------------|------------------
1       | 150.50     | 0.0        | 1                 | 2024-01-15T14:30:00Z
```

### 6.5 Query Prediction Logs

```sql
SELECT transaction_id, user_id, fraud_probability, risk_score, decision, timestamp 
FROM prediction_logs 
ORDER BY timestamp DESC 
LIMIT 5;
```

**Expected Output:**
```
transaction_id | user_id | fraud_probability | risk_score | decision      | timestamp
---------------|---------|-------------------|------------|---------------|------------------
abc123...      | 1       | 0.45              | 50         | OTP Required  | 2024-01-15T14:30:00Z
```

### 6.6 Query OTP Sessions

```sql
SELECT transaction_id, user_id, otp_code, expires_at, verified 
FROM otp_sessions 
ORDER BY expires_at DESC 
LIMIT 5;
```

### 6.7 Query Transaction Logs

```sql
SELECT user_id, amount, location, device_id, time, created_at 
FROM transaction_logs 
ORDER BY created_at DESC 
LIMIT 5;
```

### 6.8 Exit SQLite

```sql
.quit
```

### 6.9 Using Python to Query Database

Create `check_database.py`:

```python
import sqlite3
import pandas as pd

conn = sqlite3.connect('flask-app/database/fraud.db')

# Check prediction logs
df = pd.read_sql_query("SELECT * FROM prediction_logs ORDER BY timestamp DESC LIMIT 10", conn)
print("Recent Predictions:")
print(df)

# Check user profiles
df_profiles = pd.read_sql_query("SELECT * FROM user_profiles LIMIT 10", conn)
print("\nUser Profiles:")
print(df_profiles)

conn.close()
```

Run:
```bash
python check_database.py
```

---

## Troubleshooting

### Issue: Model file not found

**Error:** `FileNotFoundError: models/fraud_detection_xgb_model.pkl`

**Solution:**
- Ensure you're running from `flask-app/` directory
- Check that `models/fraud_detection_xgb_model.pkl` exists
- If missing, you may need to train the model first

### Issue: Database errors

**Error:** `sqlite3.OperationalError: no such table`

**Solution:**
- Ensure Flask API has been started at least once (creates tables)
- Check `flask-app/database/fraud.db` exists
- Verify `initialize_database()` is called in `serve_model.py`

### Issue: Dashboard shows no data

**Solution:**
- Make some predictions via API first
- Check database has data: `sqlite3 flask-app/database/fraud.db "SELECT COUNT(*) FROM prediction_logs;"`
- Ensure `model_metrics.json` exists (run `model_evaluation.py`)

### Issue: OTP not appearing in console

**Solution:**
- Ensure decision is "OTP Required" (risk_score 40-75)
- Check Flask server console output (not browser console)
- Verify `transaction_id` is in API response

### Issue: Import errors

**Error:** `ModuleNotFoundError`

**Solution:**
```bash
pip install flask flask-cors pandas numpy scikit-learn xgboost shap lime joblib plotly streamlit
```

---

## Quick Reference: All Commands

```bash
# 1. Start Flask API
cd flask-app
python serve_model.py

# 2. Test Prediction (in another terminal)
curl -X POST http://localhost:5000/predict -H "Content-Type: application/json" -d @test_predict.json

# 3. Test OTP Verification
curl -X POST http://localhost:5000/verify-otp -H "Content-Type: application/json" -d '{"transaction_id":"...","otp":"123456"}'

# 4. Run Model Evaluation
cd scripts
python model_evaluation.py

# 5. Launch Dashboard
cd dashboard
streamlit run streamlit_dashboard.py

# 6. Check Database
sqlite3 flask-app/database/fraud.db
```

---

## Expected System Flow

1. **User sends transaction** → Flask API receives JSON
2. **Feature engineering** → Applies transformations
3. **Model prediction** → XGBoost predicts fraud probability
4. **Behavioral profiling** → Checks user history from SQLite
5. **Anomaly detection** → Computes z-score and anomaly flag
6. **Risk scoring** → Calculates adaptive risk score
7. **Decision** → Returns "Approved", "OTP Required", or "Blocked"
8. **OTP generation** → If OTP Required, generates and stores OTP
9. **Logging** → Saves to `prediction_logs` and `transaction_logs`
10. **Dashboard** → Displays real-time data from database

---

## Next Steps

- Monitor dashboard for fraud trends
- Review model metrics periodically
- Adjust risk score thresholds if needed
- Export prediction logs for analysis
- Integrate with external systems via API

---

**System Status Check:**

✅ Flask API running on port 5000  
✅ Database initialized with tables  
✅ Predictions being logged  
✅ OTP flow working  
✅ Model metrics generated  
✅ Dashboard displaying data  

Your fraud detection system is fully operational! 🎉
