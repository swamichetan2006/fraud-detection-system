"""
Inference Preprocessor - Persists scaler and feature metadata for inference.

Root cause of constant fraud_probability: At inference with 1 row, StandardScaler.fit_transform()
produces std=0, causing (x-mean)/std = inf -> replaced with 0. All scaled features become 0,
so the model receives constant input regardless of purchase_value.

Fix: Fit scaler on training data, save it, and use transform (not fit_transform) at inference.
"""

import os
import pickle
from typing import Optional, Dict, Any, List


def get_preprocessor_path() -> str:
    """Return path to saved preprocessor."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    flask_app_dir = os.path.join(script_dir, "..")
    models_dir = os.path.join(flask_app_dir, "models")
    return os.path.join(models_dir, "inference_preprocessor.pkl")


def save_preprocessor(scaler, numeric_columns: List[str], feature_columns: List[str]) -> None:
    """Save fitted scaler and feature metadata for inference."""
    path = get_preprocessor_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    preprocessor = {
        "scaler": scaler,
        "numeric_columns": numeric_columns,
        "feature_columns": feature_columns,
    }
    with open(path, "wb") as f:
        pickle.dump(preprocessor, f)
    print(f"[Preprocessor] Saved to {path}")


def load_preprocessor() -> Optional[Dict[str, Any]]:
    """Load preprocessor if exists."""
    path = get_preprocessor_path()
    if not os.path.exists(path):
        return None
    try:
        with open(path, "rb") as f:
            return pickle.load(f)
    except Exception as e:
        print(f"[Preprocessor] Load failed: {e}")
        return None
