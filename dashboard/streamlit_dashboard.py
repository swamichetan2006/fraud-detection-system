"""
Fraud Detection System Dashboard — Stage Demo Ready.
Clean, professional layout for college/inter-college competition.
"""

import streamlit as st
import pandas as pd
import numpy as np
import json
import os
import sys
import requests
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timezone

# Add flask-app to path for imports
script_dir = os.path.dirname(os.path.abspath(__file__))
flask_app_dir = os.path.join(script_dir, "..", "flask-app")
sys.path.append(flask_app_dir)

from user_profile import get_recent_predictions
import sqlite3

# Page config — light theme
st.set_page_config(
    page_title="Fraud Detection System",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# High-contrast styling for stage demo (readable from 10 ft)
st.markdown("""
<style>
    .metric-card { padding: 1rem 1.25rem; border-radius: 8px; margin-bottom: 0.5rem; text-align: center; }
    .metric-total { background-color: #1e3a5f; color: white; }
    .metric-approved { background-color: #0B6623; color: white; }
    .metric-otp { background-color: #C28E00; color: black; }
    .metric-blocked { background-color: #8B0000; color: white; }
    .metric-avg { background-color: #374151; color: white; }
    .metric-card strong { font-size: 0.9rem; display: block; margin-bottom: 0.25rem; }
    .metric-card .metric-num { font-size: 1.75rem; font-weight: 700; }
    .decision-banner { padding: 2rem 2.5rem; border-radius: 12px; text-align: center; font-size: 2rem; font-weight: 700; margin: 1.5rem 0; }
    .decision-banner-approved { background-color: #0B6623; color: white; }
    .decision-banner-otp { background-color: #C28E00; color: black; }
    .decision-banner-blocked { background-color: #8B0000; color: white; }
    .flow-step { padding: 0.75rem 1.25rem; margin: 0.35rem 0; border-radius: 8px; text-align: center; font-weight: 600; font-size: 1rem; }
    .flow-step-1 { background-color: #1E3A8A; color: white; }
    .flow-step-2 { background-color: #6B21A8; color: white; }
    .flow-step-3 { background-color: #EAB308; color: black; }
    .flow-step-4 { background-color: #EA580C; color: white; }
    .flow-step-5-approved { background-color: #0B6623; color: white; font-size: 1.2rem; }
    .flow-step-5-otp { background-color: #C28E00; color: black; font-size: 1.2rem; }
    .flow-step-5-blocked { background-color: #8B0000; color: white; font-size: 1.2rem; }
    .flow-step-5-neutral { background-color: #4b5563; color: white; font-size: 1.1rem; }
    .alert-banner { padding: 1rem 1.5rem; border-radius: 8px; margin: 1rem 0; font-weight: 600; }
    .alert-red { background-color: #8B0000; color: white; }
    .alert-yellow { background-color: #C28E00; color: black; }
    .section-header { font-size: 1.25rem; font-weight: 600; color: #37474f; margin: 1.5rem 0 0.75rem 0; }
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=10)
def load_model_metrics():
    """Load model metrics from JSON file."""
    metrics_path = os.path.join(flask_app_dir, "models", "model_metrics.json")
    if os.path.exists(metrics_path):
        with open(metrics_path, "r") as f:
            return json.load(f)
    return None


@st.cache_data(ttl=10)
def get_predictions_data():
    """Get recent predictions from database."""
    try:
        return get_recent_predictions(limit=1000)
    except Exception:
        return []


@st.cache_data(ttl=10)
def get_transaction_logs():
    """Get transaction logs with location data."""
    try:
        db_path = os.path.join(flask_app_dir, "database", "fraud.db")
        if not os.path.exists(db_path):
            return []
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(
            """SELECT user_id, amount, location, created_at FROM transaction_logs
               WHERE location IS NOT NULL AND location != '' ORDER BY created_at DESC LIMIT 1000"""
        )
        rows = cursor.fetchall()
        conn.close()
        return [{"user_id": row[0], "amount": row[1], "location": row[2], "created_at": row[3]} for row in rows]
    except Exception:
        return []


def call_predict_api(payload):
    """Call /predict API. Returns (response_dict, error_message or None)."""
    try:
        r = requests.post("http://localhost:5000/predict", json=payload, timeout=30)
        r.raise_for_status()
        return r.json(), None
    except requests.exceptions.ConnectionError:
        return None, "Backend not running. Start the Flask API first."
    except requests.exceptions.Timeout:
        return None, "Request timed out."
    except Exception as e:
        return None, str(e)


# Load data
metrics_data = load_model_metrics()
predictions = get_predictions_data()
transactions = get_transaction_logs()

# Build df_predictions for metrics (handle timezone)
df_predictions = pd.DataFrame(predictions) if predictions else pd.DataFrame()
time_range = st.sidebar.selectbox("Time Range", ["All Time", "Last Hour", "Last 24 Hours", "Last Week"])
if len(df_predictions) > 0:
    df_predictions["timestamp"] = pd.to_datetime(df_predictions["timestamp"], utc=True)
    now_utc = datetime.now(timezone.utc)
    if time_range == "Last Hour":
        df_predictions = df_predictions[df_predictions["timestamp"] >= now_utc - pd.Timedelta(hours=1)]
    elif time_range == "Last 24 Hours":
        df_predictions = df_predictions[df_predictions["timestamp"] >= now_utc - pd.Timedelta(days=1)]
    elif time_range == "Last Week":
        df_predictions = df_predictions[df_predictions["timestamp"] >= now_utc - pd.Timedelta(days=7)]

# Sidebar
st.sidebar.header("Filters")
st.sidebar.markdown("---")

# Title
st.title("🔒 Fraud Detection System")
st.markdown("Professional fraud decision platform for real-time transaction analysis.")
st.markdown("---")

# ==================== 1) SYSTEM ALERT SUMMARY ====================
st.markdown('<p class="section-header">1. System Alert Summary</p>', unsafe_allow_html=True)

total = len(df_predictions)
approved_count = len(df_predictions[df_predictions["decision"] == "Approved"]) if len(df_predictions) > 0 else 0
otp_count = len(df_predictions[df_predictions["decision"] == "OTP Required"]) if len(df_predictions) > 0 else 0
blocked_count = len(df_predictions[df_predictions["decision"] == "Blocked"]) if len(df_predictions) > 0 else 0
avg_risk = df_predictions["risk_score"].mean() if len(df_predictions) > 0 else 0

col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.markdown(f'<div class="metric-card metric-total"><strong>Total Predictions</strong><span class="metric-num">{total}</span></div>', unsafe_allow_html=True)
with col2:
    st.markdown(f'<div class="metric-card metric-approved"><strong>Approved</strong><span class="metric-num">{approved_count}</span></div>', unsafe_allow_html=True)
with col3:
    st.markdown(f'<div class="metric-card metric-otp"><strong>OTP Required</strong><span class="metric-num">{otp_count}</span></div>', unsafe_allow_html=True)
with col4:
    st.markdown(f'<div class="metric-card metric-blocked"><strong>Blocked</strong><span class="metric-num">{blocked_count}</span></div>', unsafe_allow_html=True)
with col5:
    st.markdown(f'<div class="metric-card metric-avg"><strong>Avg Risk Score</strong><span class="metric-num">{avg_risk:.1f}</span></div>', unsafe_allow_html=True)

if blocked_count > 0:
    st.markdown('<div class="alert-banner alert-red">⚠ High-Risk Transactions Detected</div>', unsafe_allow_html=True)
if otp_count > 0:
    st.markdown('<div class="alert-banner alert-yellow">⚠ Transactions Awaiting Verification</div>', unsafe_allow_html=True)

st.markdown("---")

# ==================== 2) LIVE TRANSACTION SIMULATOR ====================
st.markdown('<p class="section-header">2. Live Transaction Simulator</p>', unsafe_allow_html=True)

with st.form("simulator_form"):
    c1, c2, c3 = st.columns(3)
    with c1:
        user_id = st.number_input("User ID", min_value=1, value=1, step=1)
        purchase_value = st.number_input("Purchase Value", min_value=0.0, value=50.0, step=10.0)
        country = st.selectbox("Country", ["US", "CA", "UK", "XX", "IN", "AU", "DE", "FR"])
    with c2:
        device_id = st.text_input("Device ID", value="device_1")
        age = st.number_input("Age", min_value=1, max_value=120, value=30)
        source = st.selectbox("Source", ["SEO", "Direct", "Ads", "Referral", "Organic"])
    with c3:
        browser = st.selectbox("Browser", ["Chrome", "Firefox", "Safari", "Edge", "Opera"])
    demo_mode = st.checkbox("Demo mode (include OTP in response for OTP Required)", value=True)
    submitted = st.form_submit_button("Simulate Transaction")

if submitted:
    payload = [{
        "user_id": int(user_id),
        "signup_time": "2023-01-01 00:00:00",
        "purchase_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "purchase_value": float(purchase_value),
        "device_id": device_id,
        "source": source,
        "browser": browser,
        "sex": "M",
        "age": int(age),
        "ip_address": 732758368,
        "country": country,
    }]
    if demo_mode:
        payload[0]["demo"] = True

    result, err = call_predict_api(payload)
    if err:
        st.error(err)
    else:
        fp = result.get("fraud_probability", 0)
        risk = result.get("risk_score", 0)
        decision = result.get("decision", "N/A")
        expl = result.get("explanation", [])
        tid = result.get("transaction_id")
        otp_code = result.get("otp_code")

        # Store for risk bar and flow
        st.session_state["last_risk"] = risk
        st.session_state["last_decision"] = decision

        # Fraud probability and risk score
        st.markdown("**Fraud Probability:** {:.2f}%".format(fp * 100))
        st.markdown("**Risk Score:** {} / 100".format(risk))

        # FIX 3: Large dominant decision banner
        if decision == "Approved":
            st.markdown('<div class="decision-banner decision-banner-approved">Transaction Approved – Low Risk</div>', unsafe_allow_html=True)
        elif decision == "OTP Required":
            st.markdown('<div class="decision-banner decision-banner-otp">Verification Required – Medium Risk</div>', unsafe_allow_html=True)
        elif decision == "Blocked":
            st.markdown('<div class="decision-banner decision-banner-blocked">Transaction Blocked – High Risk</div>', unsafe_allow_html=True)

        if tid:
            st.markdown(f"**Transaction ID:** `{tid}`")
        if otp_code:
            st.markdown(f"**OTP Code:** `{otp_code}`")

        if expl:
            st.markdown("**Explanation (top features):**")
            for e in expl[:3]:
                st.markdown(f"- {e.get('feature', '')}: {e.get('impact', 0):.4f}")

st.markdown("---")

# ==================== 3) RISK ZONE VISUALIZATION ====================
st.markdown('<p class="section-header">3. Risk Zone Visualization</p>', unsafe_allow_html=True)

risk_value = st.session_state.get("last_risk", 0)

fig_bar = go.Figure()
fig_bar.add_vrect(x0=0, x1=40, fillcolor="rgba(76, 175, 80, 0.3)", line_width=0)
fig_bar.add_vrect(x0=41, x1=75, fillcolor="rgba(255, 193, 7, 0.3)", line_width=0)
fig_bar.add_vrect(x0=76, x1=100, fillcolor="rgba(244, 67, 54, 0.3)", line_width=0)
fig_bar.add_vline(x=risk_value, line_dash="dash", line_color="black", line_width=2,
                  annotation_text=f"Current: {risk_value}")
fig_bar.update_layout(
    xaxis=dict(range=[0, 100], title="Risk Score"),
    yaxis=dict(visible=False),
    height=80,
    margin=dict(l=20, r=20, t=20, b=40),
    showlegend=False,
)
st.plotly_chart(fig_bar, use_container_width=True)

st.markdown("**Decision Threshold Logic:** 0–40 Approved | 41–75 OTP Required | 76–100 Blocked")
st.markdown("---")

# ==================== 4) DECISION FLOW VISUAL BLOCK ====================
st.markdown('<p class="section-header">4. Decision Flow</p>', unsafe_allow_html=True)

last_dec = st.session_state.get("last_decision", "")
step5_cls = "flow-step-5-neutral"
step5_text = "Final Decision"
if last_dec == "Approved":
    step5_cls = "flow-step-5-approved"
    step5_text = "Final Decision: Approved"
elif last_dec == "OTP Required":
    step5_cls = "flow-step-5-otp"
    step5_text = "Final Decision: OTP Required"
elif last_dec == "Blocked":
    step5_cls = "flow-step-5-blocked"
    step5_text = "Final Decision: Blocked"

flow = f"""
<div style="margin:0;">
  <div class="flow-step flow-step-1">Step 1: Transaction Input</div>
  <div style="text-align:center;font-size:1.5rem;margin:0.2rem 0;">↓</div>
  <div class="flow-step flow-step-2">Step 2: ML Model → Fraud Probability</div>
  <div style="text-align:center;font-size:1.5rem;margin:0.2rem 0;">↓</div>
  <div class="flow-step flow-step-3">Step 3: Risk Score Calculation (0–100)</div>
  <div style="text-align:center;font-size:1.5rem;margin:0.2rem 0;">↓</div>
  <div class="flow-step flow-step-4">Step 4: Rule-Based Adjustments (amount, anomaly)</div>
  <div style="text-align:center;font-size:1.5rem;margin:0.2rem 0;">↓</div>
  <div class="flow-step {step5_cls}">Step 5: {step5_text}</div>
</div>
"""
st.markdown(flow, unsafe_allow_html=True)
st.markdown("---")

# ==================== 5) RECENT TRANSACTIONS TABLE ====================
st.markdown('<p class="section-header">5. Recent Transactions</p>', unsafe_allow_html=True)

if len(df_predictions) > 0:
    recent = df_predictions[["timestamp", "user_id", "fraud_probability", "risk_score", "decision", "transaction_id"]].head(10)
    recent = recent.sort_values("timestamp", ascending=False)
    recent["timestamp"] = recent["timestamp"].astype(str).str[:19]
    recent["fraud_probability"] = recent["fraud_probability"].apply(lambda x: f"{x:.2%}")
    recent.columns = ["Timestamp", "User ID", "Fraud Prob.", "Risk Score", "Decision", "Transaction ID"]

    def color_decision(val):
        if val == "Approved":
            return "background-color: #e8f5e9; color: #2e7d32; font-weight: 600;"
        if val == "OTP Required":
            return "background-color: #fff8e1; color: #f9a825; font-weight: 600;"
        if val == "Blocked":
            return "background-color: #ffebee; color: #c62828; font-weight: 600;"
        return ""

    try:
        styled = recent.style.map(color_decision, subset=["Decision"])
    except Exception:
        styled = recent
    st.dataframe(styled, use_container_width=True, hide_index=True)
else:
    st.info("No predictions yet. Use the Live Transaction Simulator or call the API.")
st.markdown("---")

# ==================== 6) SYSTEM ANALYTICS (Collapsible) ====================
st.markdown('<p class="section-header">6. Model Performance (For Technical Review)</p>', unsafe_allow_html=True)

with st.expander("Confusion Matrix, ROC Curve, and Metrics", expanded=False):
    if metrics_data:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Confusion Matrix")
            for model_name in ["XGBoost", "Logistic"]:
                if model_name in metrics_data:
                    cm = metrics_data[model_name].get("confusion_matrix", {})
                    if cm:
                        cm_matrix = np.array([[cm.get("tn", 0), cm.get("fp", 0)], [cm.get("fn", 0), cm.get("tp", 0)]])
                        fig_cm = px.imshow(cm_matrix, x=["Not Fraud", "Fraud"], y=["Not Fraud", "Fraud"],
                                           text_auto=True, aspect="auto", title=f"{model_name}",
                                           color_continuous_scale="Blues")
                        st.plotly_chart(fig_cm, use_container_width=True)
        with col2:
            st.subheader("ROC Curve")
            fig_roc = go.Figure()
            for model_name in ["XGBoost", "Logistic"]:
                if model_name in metrics_data:
                    roc = metrics_data[model_name].get("roc_curve", {})
                    if roc and "fpr" in roc and "tpr" in roc:
                        auc = metrics_data[model_name].get("roc_auc", 0)
                        fig_roc.add_trace(go.Scatter(x=roc["fpr"], y=roc["tpr"], mode="lines", name=f"{model_name} (AUC={auc:.3f})"))
            fig_roc.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Random", line=dict(dash="dash", color="gray")))
            fig_roc.update_layout(xaxis_title="FPR", yaxis_title="TPR", title="ROC Curve")
            st.plotly_chart(fig_roc, use_container_width=True)

        st.subheader("Model Metrics Table")
        comp = []
        for mn in ["XGBoost", "Logistic"]:
            if mn in metrics_data:
                m = metrics_data[mn]
                comp.append({"Model": mn, "Accuracy": f"{m.get('accuracy', 0):.4f}", "Precision": f"{m.get('precision', 0):.4f}",
                             "Recall": f"{m.get('recall', 0):.4f}", "F1": f"{m.get('f1', 0):.4f}", "ROC-AUC": f"{m.get('roc_auc', 0):.4f}"})
        if comp:
            st.dataframe(pd.DataFrame(comp), use_container_width=True, hide_index=True)
    else:
        st.info("Run model_evaluation.py to load metrics.")
st.markdown("---")

# ==================== 7) FRAUD BY LOCATION ====================
st.markdown('<p class="section-header">7. Top 5 Countries by Fraud Count</p>', unsafe_allow_html=True)

if len(df_predictions) > 0 and "user_id" in df_predictions.columns:
    blocked = df_predictions[df_predictions["decision"] == "Blocked"]
    if len(blocked) > 0 and "user_id" in blocked.columns and transactions:
        df_tx = pd.DataFrame(transactions)
        df_tx["created_at"] = pd.to_datetime(df_tx["created_at"])
        user_decisions = df_predictions.groupby("user_id")["decision"].last().to_dict()
        df_tx["decision"] = df_tx["user_id"].map(user_decisions).fillna("")
        fraud_by_loc = df_tx[df_tx["decision"] == "Blocked"].groupby("location").size().reset_index(name="fraud_count")
        fraud_by_loc = fraud_by_loc.sort_values("fraud_count", ascending=False).head(5)
        if len(fraud_by_loc) > 0:
            fig_loc = px.bar(fraud_by_loc, x="fraud_count", y="location", orientation="h",
                             title="", labels={"fraud_count": "Fraud Count", "location": "Country"},
                             color="fraud_count", color_continuous_scale="Reds")
            fig_loc.update_layout(showlegend=False, xaxis_title="Fraud Count", yaxis_title="Country", height=250)
            st.plotly_chart(fig_loc, use_container_width=True)
        else:
            st.info("No fraud by location in current data.")
    else:
        st.info("No blocked transactions or location data to display.")
else:
    st.info("No prediction data. Make predictions to see fraud by location.")

st.markdown("---")
st.caption("Dashboard updates every 10 seconds. Ensure Flask API is running at http://localhost:5000")
