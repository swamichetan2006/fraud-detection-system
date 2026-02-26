from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import numpy as np
import shap
import pickle
import os
import sys
import uuid
import random
from datetime import datetime, timedelta

sys.path.append(os.path.join(os.path.dirname(__file__)))
from scripts.feature_engineering import FeatureEngineering
from scripts.inference_preprocessor import load_preprocessor
from user_profile import (
    initialize_database,
    get_user_profile,
    update_user_profile,
    log_transaction,
    store_otp_session,
    verify_otp_and_mark,
    log_prediction,
)
from anomaly_detector import compute_anomaly

app = Flask(__name__)
# Enable CORS so the React dashboard (different origin) can call /predict
CORS(app)

# Initialize behavioral profiling database on startup
initialize_database()

# Load model
with open('models/fraud_detection_xgb_model.pkl', 'rb') as f:
    model = pickle.load(f)

# Load inference preprocessor (fitted scaler from training - avoids constant output at inference)
_inference_preprocessor = load_preprocessor()
if _inference_preprocessor is None:
    print("[WARN] No inference_preprocessor.pkl found. Run model_evaluation.py with data to generate.")

@app.route('/')
def home():
    return ("Welcome to ML based fraud detction")


@app.route('/predict', methods=['POST'])
def detect():
    try:
        json_data = request.get_json()

        # Normalize to list for DataFrame and for behavioral extension
        if isinstance(json_data, dict):
            json_list = [json_data]
        else:
            json_list = list(json_data) if json_data else []

        df = pd.DataFrame(json_list)

        df['signup_time'] = pd.to_datetime(df['signup_time'])
        df['purchase_time'] = pd.to_datetime(df['purchase_time'])

        # --- Behavioral profiling & anomaly (extension only; does not change model features) ---
        amount_deviation = 0.0
        z_score = 0.0
        anomaly_flag = 0
        transaction_count = 0
        avg_amount_for_risk = None
        first_row = json_list[0] if json_list else {}
        try:
            user_id = first_row.get("user_id")
            amount = first_row.get("purchase_value")
            if user_id is not None and amount is not None:
                profile = get_user_profile(user_id)
                avg_amount = profile.get("avg_amount")
                std_amount = profile.get("std_amount") or 0.0
                transaction_count = profile.get("transaction_count") or 0
                if avg_amount is None:
                    avg_amount = amount  # First transaction: treat as no deviation
                avg_amount_for_risk = avg_amount
                amount_deviation = float(amount - avg_amount)
                anomaly_result = compute_anomaly(amount, avg_amount, std_amount)
                z_score = anomaly_result["z_score"]
                anomaly_flag = anomaly_result["anomaly_flag"]
        except (TypeError, ValueError, KeyError):
            pass  # Keep defaults if extraction fails

        # Feature Engineering - use preprocessor if available (avoids std=0 with single row)
        fg = FeatureEngineering(df)
        featured_df = fg.preprocess(preprocessor=_inference_preprocessor)
        if len(featured_df) > 0:
            # Ensure no NaN for model (inference-safe)
            featured_df = featured_df.fillna(0)

            # Align to preprocessor feature_columns order (must match training)
            if _inference_preprocessor and "feature_columns" in _inference_preprocessor:
                fc = _inference_preprocessor["feature_columns"]
                X_model = np.zeros((len(featured_df), len(fc)))
                for i, col in enumerate(fc):
                    if col in featured_df.columns:
                        X_model[:, i] = featured_df[col].values
                    # else: leave 0 (missing column)
                _feature_names = fc
            else:
                X_model = featured_df.values
                _feature_names = list(featured_df.columns)

            # Make detection
            result = model.predict(X_model).tolist()
            detection_results = ["Fraud" if res == 1 else "Not Fraud" for res in result]

            # Fraud probability (ensure float; predict_proba returns ndarray)
            proba = model.predict_proba(X_model)
            proba = np.asarray(proba, dtype=np.float64)
            fraud_proba_arr = proba[:, 1] if proba.ndim > 1 else proba.flatten()
            fraud_probability = float(fraud_proba_arr[0]) if len(fraud_proba_arr) > 0 else 0.0
            fraud_probability = max(0.0, min(1.0, fraud_probability))

            # Base risk_score from model probability (0-100 int)
            risk_score = int(min(100, max(0, round(fraud_probability * 100))))

            # Rule-based adjustments (single authoritative logic)
            if amount is not None:
                if amount > 50000:
                    risk_score = min(100, risk_score + 50)  # Extreme amounts → Blocked
                elif amount > 20000:
                    risk_score = min(100, risk_score + 15)  # High amounts → OTP
            if anomaly_flag == 1:
                risk_score = min(100, risk_score + 5)
            if avg_amount_for_risk and avg_amount_for_risk != 0 and abs(amount_deviation) > 2 * avg_amount_for_risk:
                risk_score = min(100, risk_score + 5)
            if transaction_count > 20 and detection_results and detection_results[0] == "Not Fraud":
                risk_score = max(0, risk_score - 5)
            risk_score = int(min(100, max(0, risk_score)))

            # Single authoritative decision (thresholds: <=40 Approved, 41-75 OTP, >75 Blocked)
            if risk_score <= 40:
                decision = "Approved"
            elif risk_score <= 75:
                decision = "OTP Required"
            else:
                decision = "Blocked"

            print(f"[Prediction] probability={fraud_probability:.4f} risk={risk_score} decision={decision}")

            # SHAP Explanation (ensure numeric ndarray; wrap in try-except)
            explanation = []
            shap_status = "Unavailable"
            try:
                X_shap = np.asarray(X_model, dtype=np.float64)
                if not np.isfinite(X_shap).all():
                    X_shap = np.nan_to_num(X_shap, nan=0.0, posinf=0.0, neginf=0.0)
                explainer = shap.TreeExplainer(model)
                shap_values = explainer.shap_values(X_shap)
                sv = shap_values[0] if isinstance(shap_values, list) else shap_values
                arr = np.asarray(sv, dtype=np.float64)
                if arr.ndim > 1:
                    arr = arr[0]
                impacts = arr.flatten()
                if len(impacts) == len(_feature_names):
                    top_k = min(3, len(impacts))
                    top_indices = np.argsort(np.abs(impacts))[-top_k:][::-1]
                    for i in top_indices:
                        explanation.append({"feature": str(_feature_names[i]), "impact": float(impacts[i])})
                    shap_status = "OK"
            except Exception as shap_error:
                print(f"[SHAP] Non-critical failure: {shap_error}")

            # OTP step-up when decision is OTP Required
            transaction_id = None
            otp_code = None
            if decision == "OTP Required":
                transaction_id = str(uuid.uuid4())
                otp_code = "".join(random.choices("0123456789", k=6))
                expires_at = (datetime.utcnow() + timedelta(minutes=2)).isoformat() + "Z"
                user_id_otp = first_row.get("user_id")
                store_otp_session(transaction_id, user_id_otp, otp_code, expires_at)
                print("OTP for demo (transaction_id={}): {}".format(transaction_id, otp_code))

            # Update behavioral profile and log transaction (first row only)
            try:
                user_id = first_row.get("user_id")
                amount = first_row.get("purchase_value")
                if user_id is not None and amount is not None:
                    update_user_profile(user_id, amount)
                    log_transaction(
                        user_id,
                        amount,
                        location=first_row.get("country"),
                        device_id=first_row.get("device_id"),
                        time=first_row.get("purchase_time") if first_row.get("purchase_time") is None else str(first_row.get("purchase_time")),
                    )
            except (TypeError, ValueError, KeyError):
                pass

            response_payload = {
                "fraud_probability": fraud_probability,
                "risk_score": risk_score,
                "decision": decision,
                "anomaly_flag": anomaly_flag,
                "amount_deviation": amount_deviation,
                "explanation": explanation,
                "SHAP_Explanation": shap_status,
            }
            if transaction_id is not None:
                response_payload["transaction_id"] = transaction_id
                # Demo mode: include OTP in response for validation/presentation (request must have "demo": true)
                if first_row.get("demo") is True:
                    response_payload["otp_code"] = otp_code
            
            # Phase 3: Log prediction for monitoring (non-blocking)
            try:
                log_prediction(
                    transaction_id=transaction_id,
                    user_id=first_row.get("user_id"),
                    fraud_probability=fraud_probability,
                    risk_score=risk_score,
                    decision=decision,
                )
            except Exception:
                pass  # Don't fail prediction if logging fails
            
            return jsonify(response_payload)
        else:
            return jsonify({'error': 'No data provided for detection'}), 400

    except KeyError as ke:
        return jsonify({'error': f"Missing key in the input data: {ke}"}), 400
    except Exception as e:
        import traceback
        print(f"ERROR in /predict: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 400


@app.route("/verify-otp", methods=["POST"])
def verify_otp():
    """
    Verify OTP for a transaction. Input JSON: {"transaction_id": "...", "otp": "123456"}.
    Returns {"otp_status": "Verified"} or {"otp_status": "Invalid or Expired"}.
    """
    try:
        data = request.get_json() or {}
        transaction_id = data.get("transaction_id")
        otp = data.get("otp")
        if not transaction_id or otp is None:
            return jsonify({"otp_status": "Invalid or Expired"}), 400
        status = verify_otp_and_mark(transaction_id, otp)
        return jsonify({"otp_status": status})
    except Exception:
        return jsonify({"otp_status": "Invalid or Expired"}), 400
    
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Backend running at: http://localhost:5000")
    print("=" * 60 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=True)    
