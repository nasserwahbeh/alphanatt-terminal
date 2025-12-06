"""
Fair Value Model API Router
===========================
M2 Money Supply regression model.
Uses Google Sheets data for up-to-date BTC prices.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime
import pandas as pd
import numpy as np
import requests
from io import StringIO
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures

router = APIRouter()


class FairValueResponse(BaseModel):
    """Fair value model response."""
    current_price: float
    fair_value: float
    z_score: float
    valuation: str  # OVERVALUED, UNDERVALUED, FAIR
    upper_band: float
    lower_band: float
    chart_data: List[dict]
    last_updated: str


def get_hybrid_data() -> pd.DataFrame:
    """Fetch BTC price and M2 money supply data from Google Sheets."""
    try:
        # M2 from Google Sheet
        m2_url = "https://docs.google.com/spreadsheets/d/1QkEUXSVxPqBgEhNxtoKY7sra5yc1515WqydeFSg7ibQ/export?format=csv"
        m2_response = requests.get(m2_url, timeout=30)
        m2_response.raise_for_status()
        
        m2_df = pd.read_csv(StringIO(m2_response.text))
        m2_df.columns = m2_df.columns.str.strip().str.lower()
        m2_df["time"] = pd.to_datetime(m2_df["time"], unit="s")
        m2_df = m2_df.set_index("time").sort_index()
        m2_series = m2_df["lag 0"].rename("m2")
    except Exception:
        m2_series = None

    try:
        # BTC price from Google Sheets (same source as EMRS)
        btc_url = "https://docs.google.com/spreadsheets/d/1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0IKuDPiIhH0-S0/export?format=csv&gid=0"
        btc_response = requests.get(btc_url, timeout=30)
        btc_response.raise_for_status()
        
        btc_raw = pd.read_csv(StringIO(btc_response.text))
        btc_raw['time'] = pd.to_datetime(btc_raw['time'])
        btc_raw = btc_raw.set_index('time').sort_index()
        
        df = pd.DataFrame(index=btc_raw.index)
        df["close"] = btc_raw["BTC_close"]
        df = df.dropna()
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch BTC data: {str(e)}")
    
    if m2_series is not None:
        df["m2"] = m2_series.reindex(df.index, method='ffill')
        df["m2"] = df["m2"].ffill()
    else:
        # Synthetic M2 proxy (exponential growth)
        df["m2"] = 21000 * np.exp(np.arange(len(df)) * 0.00015)
    
    return df.dropna()


def run_regression_model(df: pd.DataFrame) -> pd.DataFrame:
    """Run polynomial regression on M2 vs BTC price."""
    df = df.copy()
    df["log_BTC"] = np.log(df["close"])
    df["log_M2"] = np.log(df["m2"])
    
    min_training = 365
    poly = PolynomialFeatures(degree=2)
    
    df["fair_value"] = np.nan
    df["residual_std"] = np.nan
    
    n = len(df)
    for i in range(min_training, n, 7):
        train = df.iloc[:i]
        X_poly = poly.fit_transform(train[["log_M2"]].values)
        y_train = train["log_BTC"].values
        
        model = LinearRegression().fit(X_poly, y_train)
        preds = model.predict(X_poly)
        residual_std = (y_train - preds).std()
        
        end = min(i + 7, n)
        window_poly = poly.transform(df.iloc[i:end][["log_M2"]].values)
        pred_log = model.predict(window_poly)
        
        df.iloc[i:end, df.columns.get_loc("fair_value")] = np.exp(pred_log)
        df.iloc[i:end, df.columns.get_loc("residual_std")] = residual_std
    
    df["fair_value"] = df["fair_value"].ffill()
    df["residual_std"] = df["residual_std"].ffill()
    
    df["fair_log"] = np.log(df["fair_value"])
    df["upper_1"] = np.exp(df["fair_log"] + df["residual_std"])
    df["lower_1"] = np.exp(df["fair_log"] - df["residual_std"])
    df["upper_2"] = np.exp(df["fair_log"] + 2 * df["residual_std"])
    df["lower_2"] = np.exp(df["fair_log"] - 2 * df["residual_std"])
    df["z_score"] = (df["log_BTC"] - df["fair_log"]) / df["residual_std"]
    
    return df[df["fair_value"].notna()]


@router.get("/data", response_model=FairValueResponse)
async def get_fair_value_data():
    """Get fair value model data."""
    
    raw_df = get_hybrid_data()
    df = run_regression_model(raw_df)
    
    latest = df.iloc[-1]
    z = latest["z_score"]
    
    if z > 1.5:
        valuation = "OVERVALUED"
    elif z < -1.5:
        valuation = "UNDERVALUED"
    else:
        valuation = "FAIR"
    
    # Chart data (last 5 years)
    df_chart = df.last("5Y")
    max_points = 400
    step = len(df_chart) // max_points if len(df_chart) > max_points else 1
    
    chart_data = []
    for i in range(0, len(df_chart), step):
        row = df_chart.iloc[i]
        chart_data.append({
            "date": df_chart.index[i].strftime('%Y-%m-%d'),
            "price": round(float(row["close"]), 2),
            "fair_value": round(float(row["fair_value"]), 2),
            "upper": round(float(row["upper_1"]), 2),
            "lower": round(float(row["lower_1"]), 2),
            "z_score": round(float(row["z_score"]), 3),
        })
    
    return FairValueResponse(
        current_price=round(float(latest["close"]), 2),
        fair_value=round(float(latest["fair_value"]), 2),
        z_score=round(float(z), 2),
        valuation=valuation,
        upper_band=round(float(latest["upper_2"]), 2),
        lower_band=round(float(latest["lower_2"]), 2),
        chart_data=chart_data,
        last_updated=datetime.utcnow().isoformat(),
    )
