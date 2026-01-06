"""
Composite Fair Value Model API Router
=====================================
Reads pre-computed data from CSV file for fast response.
Data is updated daily via daily_update_composite_fv.py
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime, timezone
import pandas as pd
import numpy as np
import os
import logging

log = logging.getLogger(__name__)

router = APIRouter()

CSV_FILENAME = "composite_fv_results.csv"


class ModelWeight(BaseModel):
    """Individual model weight info."""
    name: str
    weight: float
    r2: float
    fair_value: float
    z_score: float
    upper_1: float
    lower_1: float
    upper_2: float
    lower_2: float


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
            log.info(f"Loaded composite data from: {path}")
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
    
    # Model weights with individual stats
    total_r2 = latest.get('M2_r2', 0) + latest.get('SPX_r2', 0) + latest.get('GOLD_r2', 0)
    if total_r2 == 0:
        total_r2 = 1  # Avoid division by zero, use equal weights
    
    def safe_float(val, default=0.0):
        if pd.isna(val):
            return default
        return round(float(val), 2)
    
    model_weights = [
        ModelWeight(
            name="M2 Money Supply",
            weight=round(latest.get('M2_r2', 0.33) / total_r2 * 100, 1),
            r2=round(latest.get('M2_r2', 0.33), 3),
            fair_value=safe_float(latest['M2_FV']),
            z_score=safe_float(latest.get('M2_z', 0)),
            upper_1=safe_float(latest.get('M2_upper_1', latest['M2_FV'] * 1.3)),
            lower_1=safe_float(latest.get('M2_lower_1', latest['M2_FV'] * 0.7)),
            upper_2=safe_float(latest.get('M2_upper_2', latest['M2_FV'] * 1.6)),
            lower_2=safe_float(latest.get('M2_lower_2', latest['M2_FV'] * 0.5)),
        ),
        ModelWeight(
            name="S&P 500 (80-day lead)",
            weight=round(latest.get('SPX_r2', 0.33) / total_r2 * 100, 1),
            r2=round(latest.get('SPX_r2', 0.33), 3),
            fair_value=safe_float(latest['SPX_FV']),
            z_score=safe_float(latest.get('SPX_z', 0)),
            upper_1=safe_float(latest.get('SPX_upper_1', latest['SPX_FV'] * 1.3)),
            lower_1=safe_float(latest.get('SPX_lower_1', latest['SPX_FV'] * 0.7)),
            upper_2=safe_float(latest.get('SPX_upper_2', latest['SPX_FV'] * 1.6)),
            lower_2=safe_float(latest.get('SPX_lower_2', latest['SPX_FV'] * 0.5)),
        ),
        ModelWeight(
            name="Gold (GC=F)",
            weight=round(latest.get('GOLD_r2', 0.33) / total_r2 * 100, 1),
            r2=round(latest.get('GOLD_r2', 0.33), 3),
            fair_value=safe_float(latest['GOLD_FV']),
            z_score=safe_float(latest.get('GOLD_z', 0)),
            upper_1=safe_float(latest.get('GOLD_upper_1', latest['GOLD_FV'] * 1.3)),
            lower_1=safe_float(latest.get('GOLD_lower_1', latest['GOLD_FV'] * 0.7)),
            upper_2=safe_float(latest.get('GOLD_upper_2', latest['GOLD_FV'] * 1.6)),
            lower_2=safe_float(latest.get('GOLD_lower_2', latest['GOLD_FV'] * 0.5)),
        ),
    ]
    
    # Chart data (last 5 years, all daily points)
    df_chart = hist.last("5Y")
    step = 1  # Return all daily data points
    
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
                "upper": safe_float(row.get('M2_upper_1', row['M2_FV'] * 1.3)),
                "lower": safe_float(row.get('M2_lower_1', row['M2_FV'] * 0.7)),
                "upper_2": safe_float(row.get('M2_upper_2', row['M2_FV'] * 1.6)),
                "lower_2": safe_float(row.get('M2_lower_2', row['M2_FV'] * 0.5)),
            })
        
        if pd.notna(row['SPX_FV']):
            spx_chart_data.append({
                "date": date_str,
                "price": round(float(row['BTC']), 2),
                "fair_value": round(float(row['SPX_FV']), 2),
                "upper": safe_float(row.get('SPX_upper_1', row['SPX_FV'] * 1.3)),
                "lower": safe_float(row.get('SPX_lower_1', row['SPX_FV'] * 0.7)),
                "upper_2": safe_float(row.get('SPX_upper_2', row['SPX_FV'] * 1.6)),
                "lower_2": safe_float(row.get('SPX_lower_2', row['SPX_FV'] * 0.5)),
            })
        
        if pd.notna(row['GOLD_FV']):
            gold_chart_data.append({
                "date": date_str,
                "price": round(float(row['BTC']), 2),
                "fair_value": round(float(row['GOLD_FV']), 2),
                "upper": safe_float(row.get('GOLD_upper_1', row['GOLD_FV'] * 1.3)),
                "lower": safe_float(row.get('GOLD_lower_1', row['GOLD_FV'] * 0.7)),
                "upper_2": safe_float(row.get('GOLD_upper_2', row['GOLD_FV'] * 1.6)),
                "lower_2": safe_float(row.get('GOLD_lower_2', row['GOLD_FV'] * 0.5)),
            })
    
    # Future projections
    future_projections = []
    if len(future) > 0:
        future_step = 1  # Return all future projection points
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
        last_updated=datetime.now(timezone.utc).isoformat(),
    )
