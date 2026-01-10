"""
Composite Fair Value Model API Router
=====================================
On-demand updates: Checks if data is stale, computes new values if needed.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone, timedelta
import pandas as pd
import numpy as np
import os
import logging
import pickle

log = logging.getLogger(__name__)

router = APIRouter()

CSV_FILENAME = "composite_fv_results.csv"
MODEL_CACHE_FILE = "composite_fv_models.pkl"

# In-memory cache
_fv_cache: Optional[pd.DataFrame] = None
_cache_date: Optional[str] = None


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


def load_cached_models():
    """Load previously trained ML models if available."""
    paths_to_try = [
        MODEL_CACHE_FILE,
        os.path.join("backend", MODEL_CACHE_FILE),
        os.path.join(os.path.dirname(__file__), "..", MODEL_CACHE_FILE),
    ]

    for path in paths_to_try:
        if os.path.exists(path):
            try:
                with open(path, 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                log.warning(f"Could not load model cache from {path}: {e}")
    return None


def fetch_latest_data() -> pd.DataFrame:
    """Fetch latest BTC, SPX, GOLD, M2 data for incremental update."""
    import yfinance as yf
    from coingecko_client import get_db

    db = get_db()

    # BTC from CoinGecko (last 30 days is enough for incremental)
    btc_df = db.get_ohlc("BTC", "daily", days=30)
    btc_series = btc_df['close'].rename('BTC')

    # SPX
    spx_df = yf.download("^GSPC", period="1mo", interval="1d", progress=False)
    if isinstance(spx_df.columns, pd.MultiIndex):
        spx_df.columns = spx_df.columns.get_level_values(0)
    if spx_df.index.tz is not None:
        spx_df.index = spx_df.index.tz_localize(None)
    spx_series = spx_df['Close'].rename('SPX') if not spx_df.empty else pd.Series(dtype=float)

    # GOLD
    gold_df = yf.download("GC=F", period="1mo", interval="1d", progress=False)
    if isinstance(gold_df.columns, pd.MultiIndex):
        gold_df.columns = gold_df.columns.get_level_values(0)
    if gold_df.index.tz is not None:
        gold_df.index = gold_df.index.tz_localize(None)
    gold_series = gold_df['Close'].rename('GOLD') if not gold_df.empty else pd.Series(dtype=float)

    # M2 from Google Sheet
    try:
        sheet_url = "https://docs.google.com/spreadsheets/d/1QkEUXSVxPqBgEhNxtoKY7sra5yc1515WqydeFSg7ibQ/export?format=csv"
        m2_df = pd.read_csv(sheet_url)
        m2_df.columns = m2_df.columns.str.strip().str.lower()
        m2_df["time"] = pd.to_datetime(m2_df["time"], unit="s")
        m2_df = m2_df.set_index("time").sort_index()
        m2_series = m2_df["lag 0"].rename("M2")
    except Exception:
        m2_series = pd.Series(dtype=float)

    # Merge
    df = pd.DataFrame(index=btc_series.index)
    df['BTC'] = btc_series
    df['SPX'] = spx_series.reindex(df.index, method='ffill')
    df['GOLD'] = gold_series.reindex(df.index, method='ffill')
    if not m2_series.empty:
        df['M2'] = m2_series.reindex(df.index, method='ffill')
        df['M2'] = df['M2'].ffill()

    return df.ffill().dropna()


def compute_today_fv(existing_df: pd.DataFrame) -> pd.DataFrame:
    """Compute fair value for today using cached models."""
    global _fv_cache

    cached = load_cached_models()
    if cached is None:
        log.warning("No cached models found, cannot compute incremental update")
        return existing_df

    last_existing_date = existing_df.index[-1]
    log.info(f"Computing FV update from {last_existing_date.strftime('%Y-%m-%d')}...")

    # Fetch fresh data
    try:
        df = fetch_latest_data()
    except Exception as e:
        log.error(f"Failed to fetch latest data: {e}")
        return existing_df

    new_dates = df.index[df.index > last_existing_date]

    if len(new_dates) == 0:
        log.info("No new data available")
        return existing_df

    log.info(f"Adding {len(new_dates)} new day(s)")

    # Use cached models to predict for new dates
    new_rows = []
    for date in new_dates:
        row_data = {'date': date}

        if date in df.index:
            row_data['BTC'] = df.loc[date, 'BTC']
            row_data['log_BTC'] = np.log(row_data['BTC'])

        for model_name in ['M2', 'SPX', 'GOLD']:
            model_info = cached.get(model_name)
            if model_info is None:
                continue

            model = model_info['model']
            residual_std = model_info['residual_std']
            lead_days = model_info['lead_days']

            feature_date = date - timedelta(days=lead_days) if lead_days > 0 else date
            if feature_date in df.index:
                feature_val = df.loc[feature_date, model_name]
                log_feature = np.log(feature_val)
                pred_log = model.predict([[log_feature]])[0]
                fair_val = np.exp(pred_log)

                row_data[f'{model_name}_FV'] = fair_val
                row_data[f'{model_name}_std'] = residual_std
                row_data[f'log_{model_name}_FV'] = pred_log

        new_rows.append(row_data)

    if not new_rows:
        return existing_df

    new_df = pd.DataFrame(new_rows).set_index('date')

    # Forward-fill correlation values from existing data
    for model in ['M2', 'SPX', 'GOLD']:
        if f'{model}_r2' in existing_df.columns:
            last_r2 = existing_df[f'{model}_r2'].iloc[-1]
            new_df[f'{model}_r2'] = last_r2

    # Calculate composite FV
    def weighted_avg(row):
        fv_vals, weights, std_vals = [], [], []

        for model in ['M2', 'SPX', 'GOLD']:
            fv_col = f'{model}_FV'
            r2_col = f'{model}_r2'
            std_col = f'{model}_std'

            if fv_col in row and r2_col in row and std_col in row:
                if pd.notna(row[fv_col]) and pd.notna(row[r2_col]):
                    fv_vals.append(row[fv_col])
                    weights.append(row[r2_col])
                    std_vals.append(row[std_col])

        if len(fv_vals) == 0:
            return pd.Series({'Composite_FV': np.nan, 'Composite_std': np.nan})

        weights = np.array(weights)
        fv_vals = np.array(fv_vals)
        std_vals = np.array(std_vals)

        if weights.sum() > 0:
            weights_norm = weights / weights.sum()
        else:
            weights_norm = np.ones(len(weights)) / len(weights)

        return pd.Series({
            'Composite_FV': np.sum(fv_vals * weights_norm),
            'Composite_std': np.sum(std_vals * weights_norm)
        })

    weighted_results = new_df.apply(weighted_avg, axis=1)
    new_df['Composite_FV'] = weighted_results['Composite_FV']
    new_df['Composite_std'] = weighted_results['Composite_std']

    # Calculate bands for individual models
    for model in ['M2', 'SPX', 'GOLD']:
        if f'{model}_FV' in new_df.columns and f'{model}_std' in new_df.columns:
            log_fv = np.log(new_df[f'{model}_FV'])
            std = new_df[f'{model}_std']
            new_df[f'{model}_upper_1'] = np.exp(log_fv + std)
            new_df[f'{model}_lower_1'] = np.exp(log_fv - std)
            new_df[f'{model}_upper_2'] = np.exp(log_fv + 2 * std)
            new_df[f'{model}_lower_2'] = np.exp(log_fv - 2 * std)
            if 'log_BTC' in new_df.columns:
                new_df[f'{model}_z'] = (new_df['log_BTC'] - log_fv) / std

    # Composite bands and z-score
    new_df['log_composite'] = np.log(new_df['Composite_FV'])
    new_df['upper_1'] = np.exp(new_df['log_composite'] + new_df['Composite_std'])
    new_df['lower_1'] = np.exp(new_df['log_composite'] - new_df['Composite_std'])
    new_df['upper_2'] = np.exp(new_df['log_composite'] + 2 * new_df['Composite_std'])
    new_df['lower_2'] = np.exp(new_df['log_composite'] - 2 * new_df['Composite_std'])
    if 'log_BTC' in new_df.columns:
        new_df['z_score'] = (new_df['log_BTC'] - new_df['log_composite']) / new_df['Composite_std']

    # Merge with existing data
    result = pd.concat([existing_df, new_df])
    result = result[~result.index.duplicated(keep='last')]

    log.info(f"Fair value updated to {result.index[-1].strftime('%Y-%m-%d')}")
    return result.sort_index()


def get_fv_data_with_update() -> pd.DataFrame:
    """Load fair value data, update if stale."""
    global _fv_cache, _cache_date

    today_str = datetime.now(timezone.utc).strftime('%Y-%m-%d')

    # Return from cache if fresh
    if _fv_cache is not None and _cache_date == today_str:
        return _fv_cache

    # Load from CSV
    df = load_composite_data()

    # Check if stale
    last_date = df.index[-1]
    last_date_str = last_date.strftime('%Y-%m-%d') if hasattr(last_date, 'strftime') else str(last_date)[:10]

    if last_date_str < today_str:
        log.info(f"FV data stale (last: {last_date_str}, today: {today_str}). Updating...")
        df = compute_today_fv(df)

    # Cache result
    _fv_cache = df
    _cache_date = today_str

    return df


@router.get("/data", response_model=CompositeFairValueResponse)
async def get_composite_fair_value_data():
    """Get composite fair value model data with on-demand updates."""

    try:
        composite = get_fv_data_with_update()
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
