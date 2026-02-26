"""
Statistical Anomaly Detection Module.

Pure logic: computes z-score and anomaly flag from amount vs. user's historical
mean and std. No database or model dependencies.
"""

from typing import Optional, Dict, Any


def compute_anomaly(
    amount: float,
    avg_amount: Optional[float],
    std_amount: Optional[float],
) -> Dict[str, Any]:
    """
    Compute z-score and anomaly flag for a transaction amount given user's stats.

    If std_amount is None or 0, z_score is 0 (no anomaly by deviation).
    Otherwise: z_score = (amount - avg_amount) / std_amount.
    anomaly_flag = 1 if abs(z_score) > 3 else 0.

    Returns:
        dict with keys: "z_score" (float), "anomaly_flag" (0 or 1)
    """
    if std_amount is None or std_amount == 0:
        z_score = 0.0
    else:
        z_score = (amount - avg_amount) / std_amount

    anomaly_flag = 1 if abs(z_score) > 3 else 0

    return {
        "z_score": float(z_score),
        "anomaly_flag": anomaly_flag,
    }
