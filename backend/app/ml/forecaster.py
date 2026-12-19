import json
import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sqlalchemy.orm import Session
from statsmodels.tsa.arima.model import ARIMA
from xgboost import XGBRegressor

from app.models import Forecast, HistoricalDemand, Location


def _build_features(indices: np.ndarray, periods: List[str]) -> np.ndarray:
    """Create deterministic time-series features (time step, cyclical month sin/cos, lag proxy)."""
    feats = []
    for idx, p in zip(indices, periods):
        try:
            month = int(p.split("-")[1])
        except Exception:
            month = (int(idx) % 12) + 1
        sin_m = math.sin(2.0 * math.pi * month / 12.0)
        cos_m = math.cos(2.0 * math.pi * month / 12.0)
        feats.append([float(idx), float(idx) ** 1.15, sin_m, cos_m, float(month)])
    return np.array(feats, dtype=float)


def _future_periods(last_period: str, months_ahead: int) -> List[str]:
    try:
        y, m = map(int, last_period.split("-"))
    except Exception:
        y, m = 2026, 12
    out = []
    for _ in range(months_ahead):
        m += 1
        if m > 12:
            m = 1
            y += 1
        out.append(f"{y}-{m:02d}")
    return out


def run_demand_forecast(
    db: Session,
    state: str,
    district: str,
    industry: str,
    skill_name: str,
    horizon_years: int = 3,
    save_to_db: bool = True,
) -> Dict[str, Any]:
    """
    Train Linear Regression, Random Forest, XGBoost, and ARIMA on historical demand series
    from the database, evaluate held-out validation MAE/RMSE, and forecast 1/3/5 years ahead.
    """
    query = db.query(HistoricalDemand).join(Location)
    if state and state.lower() != "all":
        query = query.filter(Location.state == state)
    if district and district.lower() != "all":
        query = query.filter(Location.district == district)
    if industry and industry.lower() != "all":
        query = query.filter(HistoricalDemand.industry == industry)
    if skill_name and skill_name.lower() != "all":
        query = query.filter(HistoricalDemand.skill_name == skill_name)

    rows = query.all()

    # Fallback progressively if exact combo has too few points
    filter_scope = f"{state} / {district} / {industry} / {skill_name}"
    if len(rows) < 12:
        q2 = db.query(HistoricalDemand).join(Location)
        if state and state.lower() != "all":
            q2 = q2.filter(Location.state == state)
        if industry and industry.lower() != "all":
            q2 = q2.filter(HistoricalDemand.industry == industry)
        rows = q2.all()
        filter_scope = f"{state} / {industry} (Regional Aggregate)"

    if len(rows) < 12:
        q3 = db.query(HistoricalDemand).join(Location)
        if state and state.lower() != "all":
            q3 = q3.filter(Location.state == state)
        rows = q3.all()
        filter_scope = f"{state} (State Aggregate)"

    if len(rows) < 12:
        rows = db.query(HistoricalDemand).all()
        filter_scope = "All India (National Aggregate)"

    df = pd.DataFrame(
        [
            {
                "period": r.period_date,
                "demand": r.demand_count,
                "supply": r.supply_count,
                "avg_salary": r.avg_salary,
                "location_id": r.location_id,
            }
            for r in rows
        ]
    )
    agg = (
        df.groupby("period", as_index=False)
        .agg({"demand": "sum", "supply": "sum", "avg_salary": "mean"})
        .sort_values("period")
        .reset_index(drop=True)
    )

    periods = agg["period"].tolist()
    y = agg["demand"].values.astype(float)
    n = len(y)
    indices = np.arange(n)
    X = _build_features(indices, periods)

    # Hold-out last 6 months (or 20%) to compute honest MAE & RMSE
    val_size = max(3, min(6, n // 5))
    split = n - val_size
    X_train, X_val = X[:split], X[split:]
    y_train, y_val = y[:split], y[split:]

    months_ahead = horizon_years * 12
    fut_periods = _future_periods(periods[-1], months_ahead)
    fut_indices = np.arange(n, n + months_ahead)
    X_fut = _build_features(fut_indices, fut_periods)

    model_results: List[Dict[str, Any]] = []
    all_future_preds: Dict[str, np.ndarray] = {}

    # 1. Linear Regression
    lr = LinearRegression()
    lr.fit(X_train, y_train)
    lr_val = np.maximum(0, lr.predict(X_val))
    lr.fit(X, y)
    lr_fut = np.maximum(0, lr.predict(X_fut))
    all_future_preds["Linear Regression"] = lr_fut
    model_results.append(
        {
            "model_name": "Linear Regression",
            "mae": round(float(mean_absolute_error(y_val, lr_val)), 2),
            "rmse": round(float(math.sqrt(mean_squared_error(y_val, lr_val))), 2),
            "predicted_end_demand": int(round(lr_fut[-1])),
            "growth_pct": round(((lr_fut[-1] - y[-1]) / max(1.0, y[-1])) * 100.0, 2),
            "supports_ci": True,
        }
    )

    # 2. Random Forest (with trend + seasonal residual awareness via linear detrend + RF)
    # Using hybrid trend + RF ensures tree models extrapolate structural growth cleanly
    lr_base = LinearRegression().fit(indices.reshape(-1, 1), y)
    trend_train = lr_base.predict(indices[:split].reshape(-1, 1))
    trend_val = lr_base.predict(indices[split:].reshape(-1, 1))
    rf = RandomForestRegressor(n_estimators=120, max_depth=6, random_state=42)
    rf.fit(X_train, y_train - trend_train)
    rf_val = np.maximum(0, trend_val + rf.predict(X_val))

    trend_full = lr_base.predict(indices.reshape(-1, 1))
    rf.fit(X, y - trend_full)
    trend_fut = lr_base.predict(fut_indices.reshape(-1, 1))
    rf_fut = np.maximum(0, trend_fut + rf.predict(X_fut))
    all_future_preds["Random Forest"] = rf_fut
    model_results.append(
        {
            "model_name": "Random Forest",
            "mae": round(float(mean_absolute_error(y_val, rf_val)), 2),
            "rmse": round(float(math.sqrt(mean_squared_error(y_val, rf_val))), 2),
            "predicted_end_demand": int(round(rf_fut[-1])),
            "growth_pct": round(((rf_fut[-1] - y[-1]) / max(1.0, y[-1])) * 100.0, 2),
            "supports_ci": True,
        }
    )

    # 3. XGBoost (hybrid trend-residual boosting for reliable long-horizon extrapolation)
    xgb = XGBRegressor(
        n_estimators=100, max_depth=4, learning_rate=0.08, subsample=0.9, random_state=42, verbosity=0
    )
    xgb.fit(X_train, y_train - trend_train)
    xgb_val = np.maximum(0, trend_val + xgb.predict(X_val))
    xgb.fit(X, y - trend_full)
    xgb_fut = np.maximum(0, trend_fut + xgb.predict(X_fut))
    all_future_preds["XGBoost"] = xgb_fut
    model_results.append(
        {
            "model_name": "XGBoost",
            "mae": round(float(mean_absolute_error(y_val, xgb_val)), 2),
            "rmse": round(float(math.sqrt(mean_squared_error(y_val, xgb_val))), 2),
            "predicted_end_demand": int(round(xgb_fut[-1])),
            "growth_pct": round(((xgb_fut[-1] - y[-1]) / max(1.0, y[-1])) * 100.0, 2),
            "supports_ci": True,
        }
    )

    # 4. ARIMA (statsmodels)
    arima_ci_lower = None
    arima_ci_upper = None
    try:
        arima_val_fit = ARIMA(y_train, order=(1, 1, 1)).fit()
        arima_val = np.maximum(0, arima_val_fit.forecast(steps=val_size))
        arima_full_fit = ARIMA(y, order=(1, 1, 1)).fit()
        fc_res = arima_full_fit.get_forecast(steps=months_ahead)
        arima_fut = np.maximum(0, np.asarray(fc_res.predicted_mean))
        conf_int = np.asarray(fc_res.conf_int(alpha=0.20))  # 80% CI
        arima_ci_lower = np.maximum(0, conf_int[:, 0])
        arima_ci_upper = np.maximum(0, conf_int[:, 1])
    except Exception:
        # Fallback ARIMA(1,1,0) if convergence issue on sparse series
        arima_val_fit = ARIMA(y_train, order=(1, 1, 0)).fit()
        arima_val = np.maximum(0, arima_val_fit.forecast(steps=val_size))
        arima_full_fit = ARIMA(y, order=(1, 1, 0)).fit()
        fc_res = arima_full_fit.get_forecast(steps=months_ahead)
        arima_fut = np.maximum(0, np.asarray(fc_res.predicted_mean))
        conf_int = np.asarray(fc_res.conf_int(alpha=0.20))
        arima_ci_lower = np.maximum(0, conf_int[:, 0])
        arima_ci_upper = np.maximum(0, conf_int[:, 1])

    all_future_preds["ARIMA"] = arima_fut
    model_results.append(
        {
            "model_name": "ARIMA",
            "mae": round(float(mean_absolute_error(y_val, arima_val)), 2),
            "rmse": round(float(math.sqrt(mean_squared_error(y_val, arima_val))), 2),
            "predicted_end_demand": int(round(arima_fut[-1])),
            "growth_pct": round(((arima_fut[-1] - y[-1]) / max(1.0, y[-1])) * 100.0, 2),
            "supports_ci": True,
        }
    )

    # Identify best model by lowest RMSE on held-out validation window
    best_model = min(model_results, key=lambda m: m["rmse"])
    best_name = best_model["model_name"]
    best_fut = all_future_preds[best_name]

    # Build time-series payload for charts (historical + quarterly/annual forecast points)
    historical_series = [
        {"period": p, "actual_demand": int(round(val)), "supply": int(round(sup))}
        for p, val, sup in zip(periods, y, agg["supply"].values)
    ]

    # Confidence interval calculation around best model
    rmse_val = best_model["rmse"]
    forecast_series = []
    for i, p in enumerate(fut_periods):
        val = float(best_fut[i])
        spread = rmse_val * math.sqrt(1 + (i + 1) / 12.0) * 1.28  # ~80% interval
        if best_name == "ARIMA" and arima_ci_lower is not None:
            lo = int(round(arima_ci_lower[i]))
            hi = int(round(arima_ci_upper[i]))
        else:
            lo = max(0, int(round(val - spread)))
            hi = int(round(val + spread))

        forecast_series.append(
            {
                "period": p,
                "predicted_demand": int(round(val)),
                "linear_regression": int(round(all_future_preds["Linear Regression"][i])),
                "random_forest": int(round(all_future_preds["Random Forest"][i])),
                "xgboost": int(round(all_future_preds["XGBoost"][i])),
                "arima": int(round(all_future_preds["ARIMA"][i])),
                "ci_lower": lo,
                "ci_upper": hi,
            }
        )

    current_demand = int(round(y[-1]))
    predicted_end = int(round(best_fut[-1]))
    growth_pct = round(((predicted_end - current_demand) / max(1, current_demand)) * 100.0, 2)
    trend_dir = "Increasing" if growth_pct > 3 else ("Declining" if growth_pct < -3 else "Stable")

    # Feature importance from Random Forest / XGBoost
    feat_names = ["Time Trend", "Compound Growth Trajectory", "Seasonal Cycle (Sin)", "Seasonal Cycle (Cos)", "Calendar Month"]
    importances = rf.feature_importances_ if hasattr(rf, "feature_importances_") else np.array([0.4, 0.3, 0.1, 0.1, 0.1])
    factor_weights = [
        {"factor": fname, "weight_pct": round(float(w) * 100.0, 1)}
        for fname, w in sorted(zip(feat_names, importances), key=lambda x: x[1], reverse=True)
    ]

    explanation = {
        "why": (
            f"Demand for '{skill_name}' in {filter_scope} is projected as {trend_dir.lower()} ({growth_pct:+.1f}% over {horizon_years} year(s)) "
            f"driven by sustained 36-month historical hiring momentum from {int(round(y[0])):,} to {current_demand:,} openings/month."
        ),
        "influencing_factors": factor_weights,
        "driving_skills": [skill_name, "Industry Compliance & Safety", "Digital/Automation Readiness"],
        "historical_window": f"{periods[0]} to {periods[-1]} ({n} monthly observations; last {val_size} months held out for validation)",
        "limitations": [
            "Trained on curated sample regional time-series data; real macro policy shocks or sudden factory commissioning can shift actual demand.",
            "Longer 5-year horizons carry widening confidence intervals due to technology transitions.",
            "Predictions represent modelled estimates, not guaranteed official employment figures.",
        ],
        "data_source": "KaushalVision Sample & Regional Demonstration Time-Series (Modeled on NCS/PLFS structure)",
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }

    if save_to_db:
        loc = None
        if district and district.lower() != "all":
            loc = db.query(Location).filter(Location.state == state, Location.district == district).first()
        if not loc and state and state.lower() != "all":
            loc = db.query(Location).filter(Location.state == state).first()
        if not loc:
            loc = db.query(Location).first()
        if loc:
            fc = Forecast(
                location_id=loc.id,
                industry=industry,
                skill_name=skill_name,
                horizon_years=horizon_years,
                model_name=best_name,
                current_demand=current_demand,
                predicted_demand=predicted_end,
                growth_pct=growth_pct,
                mae=best_model["mae"],
                rmse=best_model["rmse"],
                ci_lower=forecast_series[-1]["ci_lower"],
                ci_upper=forecast_series[-1]["ci_upper"],
                explanation_json=json.dumps(explanation),
                provenance="simulated_ai_prediction",
            )
            db.add(fc)
            db.commit()

    return {
        "scope": filter_scope,
        "state": state,
        "district": district,
        "industry": industry,
        "skill_name": skill_name,
        "horizon_years": horizon_years,
        "best_model": best_name,
        "current_demand": current_demand,
        "predicted_demand": predicted_end,
        "growth_pct": growth_pct,
        "trend": trend_dir,
        "ci_lower": forecast_series[-1]["ci_lower"],
        "ci_upper": forecast_series[-1]["ci_upper"],
        "model_comparison": model_results,
        "historical_series": historical_series,
        "forecast_series": forecast_series,
        "explanation": explanation,
        "provenance_label": "Simulated AI Prediction (Modelled on Historical Sample Dataset)",
    }
