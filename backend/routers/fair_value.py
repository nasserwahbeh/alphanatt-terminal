"""Fair Value Model - M2 Money Supply regression."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from coingecko_client import get_db

router = APIRouter()

class FairValueResponse(BaseModel):
    current_price: float
    fair_value: float
    z_score: float
    valuation: str
    upper_band: float
    lower_band: float
    chart_data: List[dict]
    last_updated: str


def get_data() -> pd.DataFrame:
    """Fetch BTC from CoinGecko and M2 from Google Sheets."""
    # BTC from unified database (10 years available)
    btc = get_db().get_ohlc("bitcoin", "daily", 3650)
    if btc.empty:
        raise HTTPException(status_code=500, detail="No BTC data")
    
    # M2 from Google Sheet
    try:
        m2_url = "https://docs.google.com/spreadsheets/d/1QkEUXSVxPqBgEhNxtoKY7sra5yc1515WqydeFSg7ibQ/export?format=csv"
        m2_df = pd.read_csv(m2_url)
        m2_df.columns = m2_df.columns.str.strip().str.lower()
        m2_df["time"] = pd.to_datetime(m2_df["time"], unit="s")
        m2_series = m2_df.set_index("time")["lag 0"].sort_index()
    except Exception:
        m2_series = None
    
    df = pd.DataFrame(index=btc.index)
    df["close"] = btc["close"]
    df["m2"] = m2_series.reindex(df.index, method="ffill") if m2_series is not None else 21000 * np.exp(np.arange(len(df)) * 0.00015)
    return df.ffill().dropna()


def run_model(df: pd.DataFrame) -> pd.DataFrame:
    """Polynomial regression: M2 → BTC fair value."""
    df = df.copy()
    df["log_BTC"], df["log_M2"] = np.log(df["close"]), np.log(df["m2"])
    
    poly = PolynomialFeatures(degree=2)
    df["fair_value"] = df["residual_std"] = np.nan
    
    for i in range(365, len(df), 7):
        X = poly.fit_transform(df.iloc[:i][["log_M2"]])
        y = df.iloc[:i]["log_BTC"].values
        model = LinearRegression().fit(X, y)
        res_std = (y - model.predict(X)).std()
        
        end = min(i + 7, len(df))
        pred = model.predict(poly.transform(df.iloc[i:end][["log_M2"]]))
        df.iloc[i:end, df.columns.get_loc("fair_value")] = np.exp(pred)
        df.iloc[i:end, df.columns.get_loc("residual_std")] = res_std
    
    df.ffill(inplace=True)
    df["fair_log"] = np.log(df["fair_value"])
    df["upper_1"] = np.exp(df["fair_log"] + df["residual_std"])
    df["lower_1"] = np.exp(df["fair_log"] - df["residual_std"])
    df["upper_2"] = np.exp(df["fair_log"] + 2 * df["residual_std"])
    df["lower_2"] = np.exp(df["fair_log"] - 2 * df["residual_std"])
    df["z_score"] = (df["log_BTC"] - df["fair_log"]) / df["residual_std"]
    return df.dropna(subset=["fair_value"])


@router.get("/data", response_model=FairValueResponse)
async def get_fair_value_data():
    df = run_model(get_data())

    if df.empty:
        raise HTTPException(status_code=500, detail="No data available")

    latest = df.iloc[-1]
    z = float(latest["z_score"])
    valuation = "OVERVALUED" if z > 1.5 else "UNDERVALUED" if z < -1.5 else "FAIR"
    
    # Chart (max 400 points, last 5 years)
    chart_df = df.last("5Y")
    step = max(1, len(chart_df) // 400)
    chart_data = [
        {"date": idx.strftime("%Y-%m-%d"), "price": round(float(r["close"]), 2), "fair_value": round(float(r["fair_value"]), 2),
         "upper": round(float(r["upper_1"]), 2), "lower": round(float(r["lower_1"]), 2),
         "upper_2": round(float(r["upper_2"]), 2), "lower_2": round(float(r["lower_2"]), 2), "z_score": round(float(r["z_score"]), 3)}
        for idx, r in chart_df.iloc[::step].iterrows()
    ]
    
    return FairValueResponse(
        current_price=round(float(latest["close"]), 2), fair_value=round(float(latest["fair_value"]), 2),
        z_score=round(z, 2), valuation=valuation, upper_band=round(float(latest["upper_2"]), 2),
        lower_band=round(float(latest["lower_2"]), 2), chart_data=chart_data, last_updated=datetime.now(timezone.utc).isoformat(),
    )
