# Live Stage Demo Script — Fraud Detection System

## Pre-Demo Checklist

- [ ] Python environment activated
- [ ] No other process using port 5000 or 8501
- [ ] Run `run_backend.bat` first, wait for "Backend running at: http://localhost:5000"
- [ ] Run `run_validation.bat` to confirm all tests pass
- [ ] Run `run_dashboard.bat` second, wait for "Local URL: http://localhost:8501"

---

## Phase 1 — Starting the Backend

### Step 1: Start the Backend

**Command:** Double-click `run_backend.bat` or run:
```
cd flask-app
python serve_model.py
```

**What to say:**
> "We'll start our fraud detection API. The system loads a pre-trained XGBoost model and a feature preprocessor. The database initializes automatically for behavioral profiling."

**Wait for:**
```
============================================================
Backend running at: http://localhost:5000
============================================================
```

**Clickable URL:** [http://localhost:5000](http://localhost:5000)

**What to say:**
> "The API is live. You can test the root endpoint here — it returns a welcome message."

---

## Phase 2 — Running the Three Transaction Tests

### Step 2: Run Full Validation

**Command:** Double-click `run_validation.bat` or run:
```
cd flask-app
python run_demo_validation.py
```

---

### Test 1 — LOW RISK (Approved)

**What to say:**
> "First, a low-risk transaction: a user making a $50 purchase. The model outputs a fraud probability around 0.30. After rule-based adjustments, the risk score stays low — under 40. Decision: Approved."

**Expected output:**
- fraud_probability: ~0.30
- risk_score: 30
- decision: Approved
- transaction_id: (none)

**What to say:**
> "Normal, low-value transactions are approved automatically. No friction for legitimate users."

---

### Test 2 — OTP Required (Medium Risk)

**What to say:**
> "Now a $25,000 purchase. The rule engine adds risk for amounts over $20,000. Risk score lands in the 41–75 band. Decision: OTP Required. The system generates a one-time password and returns a transaction ID. The user must verify via OTP to proceed."

**Expected output:**
- fraud_probability: ~0.30
- risk_score: 45–50
- decision: OTP Required
- transaction_id: (UUID)
- otp_code: (6 digits)

**What to say:**
> "We verify OTP — first with a wrong code, then with the correct one. Wrong code returns 'Invalid or Expired'. Correct code returns 'Verified'. This is our step-up authentication for medium-risk transactions."

---

### Test 3 — HIGH RISK (Blocked)

**What to say:**
> "Finally, a $100,000 purchase. Our rule adds significant risk for amounts over $50,000. Risk score exceeds 75. Decision: Blocked. The transaction is denied to protect against fraud."

**Expected output:**
- fraud_probability: ~0.30
- risk_score: 80
- decision: Blocked
- transaction_id: (none)

**What to say:**
> "Extreme amounts are blocked. The hybrid approach — ML probability plus rule-based adjustments — gives us precise control over risk bands."

---

## Phase 3 — Explaining ML + Rule-Based Scoring

**What to say:**
> "The system uses a hybrid scoring approach. The XGBoost model predicts fraud probability from features like purchase value, time since signup, device reuse, and geolocation. We scale that to a 0–100 risk score. On top of that, we apply rules: high purchase amounts and behavioral anomalies add points. Risk score bands decide the outcome: under 40 approved, 41–75 OTP required, over 75 blocked. We do not retrain during demo — the model and rules are fixed for consistency."

---

## Phase 4 — Dashboard

### Step 4: Start the Dashboard

**Command:** Double-click `run_dashboard.bat` or run:
```
cd dashboard
streamlit run streamlit_dashboard.py
```

**Clickable URL:** [http://localhost:8501](http://localhost:8501)

**What to say:**
> "Our monitoring dashboard shows live prediction data. It reads from the same database the API writes to. You’ll see total predictions, fraud and OTP counts, risk distribution, and a table of recent transactions. Time filters use UTC to avoid timezone issues."

**Verify:**
- Dashboard loads without errors
- Prediction count matches transactions run
- Risk distribution and recent transactions update

---

## Quick Reference — Thresholds

| risk_score | Decision       |
|------------|----------------|
| ≤ 40       | Approved       |
| 41 – 75    | OTP Required   |
| > 75       | Blocked        |

---

## URLs (Clickable)

- **Backend API:** http://localhost:5000
- **Dashboard:**   http://localhost:8501

---

## Troubleshooting

1. **Backend not starting:** Ensure port 5000 is free. Check for other Python/Flask processes.
2. **Validation fails:** Ensure backend is running before `run_demo_validation.py`.
3. **Dashboard timezone error:** Should be fixed. Ensure `datetime.now(timezone.utc)` is used.
4. **OTP test order:** Invalid OTP is tested first, then valid OTP (same transaction).
