# Quick Start Guide

## 🚀 Fastest Way to Run Everything

### 1. Start Flask API (Terminal 1)
```bash
cd flask-app
python serve_model.py
```
**Wait for:** `Running on http://127.0.0.1:5000`

### 2. Test System (Terminal 2)
```bash
cd flask-app
python test_system.py
```

### 3. Run Model Evaluation (Terminal 2)
```bash
cd scripts
python model_evaluation.py
```

### 4. Launch Dashboard (Terminal 3)
```bash
cd dashboard
streamlit run streamlit_dashboard.py
```

---

## 📋 Manual Testing

### Test Prediction
```bash
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d '[{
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
  }]'
```

### Test OTP (after getting transaction_id from above)
```bash
curl -X POST http://localhost:5000/verify-otp \
  -H "Content-Type: application/json" \
  -d '{"transaction_id":"YOUR_TRANSACTION_ID","otp":"123456"}'
```

---

## 📊 Check Database

```bash
sqlite3 flask-app/database/fraud.db "SELECT COUNT(*) FROM prediction_logs;"
```

---

## 📖 Full Documentation

See `RUNNING_GUIDE.md` for detailed instructions.
