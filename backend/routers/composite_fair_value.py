"""
Composite Fair Value Model API Router
=====================================
Reads pre-computed data from CSV file for fast response.
Data is updated daily via daily_update_composite_fv.py
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime
import pandas as pd
import numpy as np
import os

router = APIRouter()

CSV_FILENAME = "composite_fv_results.csv"


class ModelWeight(BaseModel):
    """Individual model weight info."""
    name: str
    weight: float
    r2: float
    fair_value: float


class CompositeFairValueResponse(BaseModel):
    """Composite fair value model response."""
    current_price: float
    composite_fair_value: float
    z_score: float
    valuation: str
    upper_band: float
    lower_band: float
    model_weights: List[ModelWeight]
    chart_data: List[dict]
    m2_chart_data: List[dict]
    spx_chart_data: List[dict]
    gold_chart_data: List[dict]
    future_projections: List[dict]
    last_updated: str


def load_composite_data() -> pd.DataFrame:
    """Load pre-computed composite data from CSV."""
    # Try multiple paths
    paths_to_try = [
        CSV_FILENAME,
        os.path.join("backend", CSV_FILENAME),
        os.path.join(os.path.dirname(__file__), "..", CSV_FILENAME),
        os.path.join(os.path.dirname(__file__), CSV_FILENAME),
    ]
    
    for path in paths_to_try:
        if os.path.exists(path):
            df = pd.read_csv(path, index_col=0, parse_dates=True)
            print(f"Loaded composite data from: {path}")
            return df
    
    raise FileNotFoundError(f"Could not find {CSV_FILENAME}. Run daily_update_composite_fv.py first.")


@router.get("/data", response_model=CompositeFairValueResponse)
async def get_composite_fair_value_data():
    """Get composite fair value model data from pre-computed CSV."""
    
    try:
        composite = load_composite_data()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    
    # Historical data (where we have BTC price)
    hist = composite[composite['BTC'].notna()]
    future = composite[composite['BTC'].isna()]
    
    if len(hist) == 0:
        raise HTTPException(status_code=503, detail="No historical data available")
    
    latest = hist.iloc[-1]
    z = latest['z_score'] if not pd.isna(latest['z_score']) else 0
    
    if z > 1.5:
        valuation = "OVERVALUED"
    elif z < -1.5:
        valuation = "UNDERVALUED"
    else:
        valuation = "FAIR"
    
    # Model weights
    total_r2 = latest['M2_r2'] + latest['SPX_r2'] + latest['GOLD_r2']
    model_weights = []
    if total_r2 > 0:
        model_weights = [
            ModelWeight(
                name="M2 Money Supply",
                weight=round(latest['M2_r2'] / total_r2 * 100, 1),
                r2=round(latest['M2_r2'], 3),
                fair_value=round(float(latest['M2_FV']), 2)
            ),
            ModelWeight(
                name="S&P 500 (80-day lead)",
                weight=round(latest['SPX_r2'] / total_r2 * 100, 1),
                r2=round(latest['SPX_r2'], 3),
                fair_value=round(float(latest['SPX_FV']), 2)
            ),
            ModelWeight(
                name="Gold (GLD)",
                weight=round(latest['GOLD_r2'] / total_r2 * 100, 1),
                r2=round(latest['GOLD_r2'], 3),
                fair_value=round(float(latest['GOLD_FV']), 2)
            ),
        ]
    
    # Chart data (last 5 years, max 400 points)
    df_chart = hist.last("5Y")
    step = max(1, len(df_chart) // 400)
    
    chart_data = []
    m2_chart_data = []
    spx_chart_data = []
    gold_chart_data = []
    
    for i in range(0, len(df_chart), step):
        row = df_chart.iloc[i]
        date_str = df_chart.index[i].strftime('%Y-%m-%d')
        
        chart_data.append({
            "date": date_str,
            "price": round(float(row['BTC']), 2),
            "fair_value": round(float(row['Composite_FV']), 2),
            "upper": round(float(row['upper_1']), 2),
            "lower": round(float(row['lower_1']), 2),
            "upper_2": round(float(row['upper_2']), 2),
            "lower_2": round(float(row['lower_2']), 2),
            "z_score": round(float(row['z_score']), 3) if not pd.isna(row['z_score']) else 0,
        })
        
        if pd.notna(row['M2_FV']):
            m2_chart_data.append({
                "date": date_str,
                "price": round(float(row['BTC']), 2),
                "fair_value": round(float(row['M2_FV']), 2),
            })
        
        if pd.notna(row['SPX_FV']):
            spx_chart_data.append({
                "date": date_str,
                "price": round(float(row['BTC']), 2),
                "fair_value": round(float(row['SPX_FV']), 2),
            })
        
        if pd.notna(row['GOLD_FV']):
            gold_chart_data.append({
                "date": date_str,
                "price": round(float(row['BTC']), 2),
                "fair_value": round(float(row['GOLD_FV']), 2),
            })
    
    # Future projections
    future_projections = []
    if len(future) > 0:
        future_step = max(1, len(future) // 20)
        for i in range(0, len(future), future_step):
            row = future.iloc[i]
            future_projections.append({
                "date": future.index[i].strftime('%Y-%m-%d'),
                "fair_value": round(float(row['Composite_FV']), 2),
                "upper_2": round(float(row['upper_2']), 2),
                "lower_2": round(float(row['lower_2']), 2),
            })
    
    return CompositeFairValueResponse(
        current_price=round(float(latest['BTC']), 2),
        composite_fair_value=round(float(latest['Composite_FV']), 2),
        z_score=round(float(z), 2),
        valuation=valuation,
        upper_band=round(float(latest['upper_2']), 2),
        lower_band=round(float(latest['lower_2']), 2),
        model_weights=model_weights,
        chart_data=chart_data,
        m2_chart_data=m2_chart_data,
        spx_chart_data=spx_chart_data,
        gold_chart_data=gold_chart_data,
        future_projections=future_projections,
        last_updated=datetime.utcnow().isoformat(),
    )
