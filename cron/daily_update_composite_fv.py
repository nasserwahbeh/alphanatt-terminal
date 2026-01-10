"""
Daily Update Script for Composite Fair Value Model
===================================================
Run this locally or via cron to pre-compute the composite fair value data.
The results are saved to a CSV file that the backend reads from.

Supports two modes:
- INCREMENTAL: If recent CSV exists, append new day using cached models (~seconds)
- FULL REBUILD: Train all models from scratch (~minutes, may timeout)

Usage:
    python daily_update_composite_fv.py

This generates: composite_fv_results.csv
"""

import pandas as pd
import numpy as np
import yfinance as yf
from sklearn.ensemble import RandomForestRegressor
from datetime import datetime, timedelta
import os
import requests
import pickle

# CoinGecko client (copied from backend/)
from coingecko_client import CoinGeckoDB

# Try XGBoost
try:
    import xgboost as xgb
    HAS_XGBOOST = True
except ImportError:
    print("XGBoost not installed. Using Random Forest instead.")
    HAS_XGBOOST = False

CSV_FILENAME = "composite_fv_results.csv"
MODEL_CACHE_FILE = "composite_fv_models.pkl"
GITHUB_RAW_URL = "https://raw.githubusercontent.com/nasserwahbeh/alphanatt-terminal/main/cron/composite_fv_results.csv"


def fetch_csv_from_github() -> bool:
    """
    Download existing fair value CSV from GitHub if local doesn't exist.
    This enables incremental updates on stateless Railway deployments.
    """
    if os.path.exists(CSV_FILENAME):
        return True  # Already have local copy

    print(f"Fetching existing CSV from GitHub...", flush=True)
    try:
        response = requests.get(GITHUB_RAW_URL, timeout=30)
        if response.status_code == 200:
            with open(CSV_FILENAME, 'w') as f:
                f.write(response.text)
            print(f"  Downloaded {len(response.text)} bytes", flush=True)
            return True
        else:
            print(f"  GitHub fetch failed: {response.status_code}", flush=True)
            return False
    except Exception as e:
        print(f"  GitHub fetch error: {e}", flush=True)
        return False


def load_cached_models():
    """Load previously trained models if available."""
    if os.path.exists(MODEL_CACHE_FILE):
        try:
            with open(MODEL_CACHE_FILE, 'rb') as f:
                return pickle.load(f)
        except Exception as e:
            print(f"  Warning: Could not load model cache: {e}")
    return None


def save_cached_models(models_dict):
    """Cache trained models for next run."""
    try:
        with open(MODEL_CACHE_FILE, 'wb') as f:
            pickle.dump(models_dict, f)
        print(f"  ✓ Saved model cache to {MODEL_CACHE_FILE}")
    except Exception as e:
        print(f"  Warning: Could not save model cache: {e}")


def fetch_all_data() -> pd.DataFrame:
    """Fetch BTC, SPX, GOLD, and M2 data."""
    print("Fetching data...")

    # BTC from CoinGecko
    cg = CoinGeckoDB()
    btc_df = cg.get_ohlc("BTC", "daily", days=3650)  # 10 years
    btc_series = btc_df['close'].rename('BTC')
    
    # SPX
    spx_df = yf.download("^GSPC", period="10y", interval="1d", progress=False)
    if isinstance(spx_df.columns, pd.MultiIndex):
        spx_df.columns = spx_df.columns.get_level_values(0)
    if spx_df.index.tz is not None:
        spx_df.index = spx_df.index.tz_localize(None)
    spx_series = spx_df['Close'].rename('SPX')
    
    # GOLD (futures)
    gold_df = yf.download("GC=F", period="10y", interval="1d", progress=False)
    if isinstance(gold_df.columns, pd.MultiIndex):
        gold_df.columns = gold_df.columns.get_level_values(0)
    if gold_df.index.tz is not None:
        gold_df.index = gold_df.index.tz_localize(None)
    gold_series = gold_df['Close'].rename('GOLD')
    
    # M2 from Google Sheet
    try:
        sheet_url = "https://docs.google.com/spreadsheets/d/1QkEUXSVxPqBgEhNxtoKY7sra5yc1515WqydeFSg7ibQ/export?format=csv"
        m2_df = pd.read_csv(sheet_url)
        m2_df.columns = m2_df.columns.str.strip().str.lower()
        m2_df["time"] = pd.to_datetime(m2_df["time"], unit="s")
        m2_df = m2_df.set_index("time").sort_index()
        m2_series = m2_df["lag 0"].rename("M2")
    except Exception as e:
        print(f"Warning: Could not fetch M2 data: {e}")
        m2_series = None
    
    # Merge
    df = pd.DataFrame(index=btc_series.index)
    df['BTC'] = btc_series
    df['SPX'] = spx_series.reindex(df.index, method='ffill')
    df['GOLD'] = gold_series.reindex(df.index, method='ffill')
    if m2_series is not None:
        df['M2'] = m2_series.reindex(df.index, method='ffill')
        df['M2'] = df['M2'].ffill()
    
    df = df.ffill().dropna()
    print(f"Data: {len(df)} days from {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")
    
    return df


def run_single_model(df: pd.DataFrame, feature_col: str, lead_days: int = 0):
    """
    Run walk-forward model for a single feature.
    Returns: (result_df, model_info) where model_info contains the last trained model for caching.
    """
    print(f"  Training {feature_col} model (lead={lead_days} days)...")
    
    result_df = df[['BTC']].copy()
    result_df['log_BTC'] = np.log(result_df['BTC'])
    result_df[f'{feature_col}_lagged'] = df[feature_col].shift(lead_days)
    result_df[f'log_{feature_col}_lagged'] = np.log(result_df[f'{feature_col}_lagged'])
    result_df = result_df.dropna(subset=[f'log_{feature_col}_lagged'])
    
    min_training_samples = 365
    update_frequency = 7
    
    result_df['fair_value'] = np.nan
    result_df['residual_std'] = np.nan
    
    n = len(result_df)
    feature_col_lagged = f'log_{feature_col}_lagged'
    
    last_model = None
    last_residual_std = None
    
    for i in range(min_training_samples, n, update_frequency):
        train = result_df.iloc[:i]
        train_valid = train[train['log_BTC'].notna()]
        if len(train_valid) < 100:
            continue
            
        X_train = train_valid[[feature_col_lagged]].values
        y_train = train_valid['log_BTC'].values
        
        if HAS_XGBOOST:
            model = xgb.XGBRegressor(
                n_estimators=100, max_depth=3, learning_rate=0.1,
                random_state=42, verbosity=0
            )
        else:
            model = RandomForestRegressor(
                n_estimators=100, max_depth=5, min_samples_split=10,
                random_state=42, n_jobs=-1
            )
        
        model.fit(X_train, y_train)
        train_preds = model.predict(X_train)
        residual_std = (y_train - train_preds).std()
        
        end = min(i + update_frequency, n)
        window_X = result_df.iloc[i:end][[feature_col_lagged]].values
        pred_log = model.predict(window_X)
        
        result_df.iloc[i:end, result_df.columns.get_loc('fair_value')] = np.exp(pred_log)
        result_df.iloc[i:end, result_df.columns.get_loc('residual_std')] = residual_std
        
        last_model = model
        last_residual_std = residual_std
    
    result_df['fair_value'] = result_df['fair_value'].ffill()
    result_df['residual_std'] = result_df['residual_std'].ffill()
    
    # Future projections for leading models
    if lead_days > 0 and last_model is not None:
        last_date = df.index[-1]
        future_dates = pd.date_range(start=last_date + timedelta(days=1), periods=lead_days, freq='D')
        
        future_rows = []
        for i, future_date in enumerate(future_dates):
            days_back = lead_days - (i + 1)
            if days_back >= 0 and days_back < len(df):
                feature_idx = len(df) - 1 - days_back
                feature_val = df.iloc[feature_idx][feature_col]
                log_feature = np.log(feature_val)
                pred_log = last_model.predict([[log_feature]])[0]
                fair_val = np.exp(pred_log)
                
                future_rows.append({
                    'date': future_date,
                    'BTC': np.nan,
                    'log_BTC': np.nan,
                    f'{feature_col}_lagged': feature_val,
                    f'log_{feature_col}_lagged': log_feature,
                    'fair_value': fair_val,
                    'residual_std': last_residual_std
                })
        
        if future_rows:
            future_df = pd.DataFrame(future_rows).set_index('date')
            result_df = pd.concat([result_df, future_df])

    # Prepare model info for caching
    model_info = {
        'model': last_model,
        'residual_std': last_residual_std,
        'lead_days': lead_days
    }

    result_renamed = result_df[['fair_value', 'residual_std']].rename(
        columns={'fair_value': f'{feature_col}_fair_value', 'residual_std': f'{feature_col}_residual_std'}
    )
    return result_renamed, model_info


def calculate_rolling_correlation(btc_log, fv_log, window=120):
    """
    Calculate rolling correlation for weighting.
    
    Unlike R², correlation measures how well the fair value TRACKS price movements,
    regardless of whether it's consistently above or below the actual price.
    This is more appropriate for weighting models that may have level biases.
    """
    corr_series = pd.Series(index=btc_log.index, dtype=float)
    
    for i in range(window, len(btc_log)):
        y_true = btc_log.iloc[i-window:i].values
        y_pred = fv_log.iloc[i-window:i].values
        
        valid = ~np.isnan(y_true) & ~np.isnan(y_pred)
        if valid.sum() < 10:
            continue
        
        y_true_valid = y_true[valid]
        y_pred_valid = y_pred[valid]
        
        # Calculate Pearson correlation
        if np.std(y_true_valid) > 0 and np.std(y_pred_valid) > 0:
            corr = np.corrcoef(y_true_valid, y_pred_valid)[0, 1]
            # Clamp to [0, 1] - only positive correlations should contribute to weight
            corr_series.iloc[i] = max(0, corr)
    
    return corr_series


def run_composite_model():
    """Run all models and combine with weighted averaging."""
    df = fetch_all_data()

    print("\nRunning individual models...")
    m2_results, m2_model_info = run_single_model(df.copy(), 'M2', lead_days=0)
    spx_results, spx_model_info = run_single_model(df.copy(), 'SPX', lead_days=80)
    gold_results, gold_model_info = run_single_model(df.copy(), 'GOLD', lead_days=0)

    # Cache models for incremental updates
    models_cache = {
        'M2': m2_model_info,
        'SPX': spx_model_info,
        'GOLD': gold_model_info
    }
    save_cached_models(models_cache)

    print("\nCombining models...")
    all_dates = m2_results.index.union(spx_results.index).union(gold_results.index)
    composite = pd.DataFrame(index=all_dates)
    
    composite['BTC'] = df['BTC'].reindex(composite.index)
    composite['log_BTC'] = np.log(composite['BTC'])
    
    composite['M2_FV'] = m2_results['M2_fair_value'].reindex(composite.index)
    composite['SPX_FV'] = spx_results['SPX_fair_value'].reindex(composite.index)
    composite['GOLD_FV'] = gold_results['GOLD_fair_value'].reindex(composite.index)
    
    composite['log_M2_FV'] = np.log(composite['M2_FV'])
    composite['log_SPX_FV'] = np.log(composite['SPX_FV'])
    composite['log_GOLD_FV'] = np.log(composite['GOLD_FV'])
    
    composite['M2_std'] = m2_results['M2_residual_std'].reindex(composite.index)
    composite['SPX_std'] = spx_results['SPX_residual_std'].reindex(composite.index)
    composite['GOLD_std'] = gold_results['GOLD_residual_std'].reindex(composite.index)
    
    # Calculate dynamic rolling CORRELATION for model weighting
    # 120-day window was determined optimal via test_rolling_periods.py correlation analysis
    # (R²=0.9141, MAPE=23.23%, Direction Acc=46.0%, |Z-score|=0.733)
    ROLLING_CORR_WINDOW = 120
    print(f"Calculating {ROLLING_CORR_WINDOW}-day rolling correlation for dynamic model weights...")
    
    composite['M2_r2'] = calculate_rolling_correlation(composite['log_BTC'], composite['log_M2_FV'], window=ROLLING_CORR_WINDOW)
    composite['SPX_r2'] = calculate_rolling_correlation(composite['log_BTC'], composite['log_SPX_FV'], window=ROLLING_CORR_WINDOW)
    composite['GOLD_r2'] = calculate_rolling_correlation(composite['log_BTC'], composite['log_GOLD_FV'], window=ROLLING_CORR_WINDOW)
    
    # Forward-fill correlation values for periods where calculation isn't available
    composite['M2_r2'] = composite['M2_r2'].ffill()
    composite['SPX_r2'] = composite['SPX_r2'].ffill()
    composite['GOLD_r2'] = composite['GOLD_r2'].ffill()
    
    # Print latest weights
    latest_valid = composite[composite['M2_r2'].notna()].iloc[-1] if len(composite[composite['M2_r2'].notna()]) > 0 else None
    if latest_valid is not None:
        print(f"  Latest correlation weights - M2: {latest_valid['M2_r2']:.3f}, SPX: {latest_valid['SPX_r2']:.3f}, GOLD: {latest_valid['GOLD_r2']:.3f}")
    
    # Weighted average
    def weighted_avg(row):
        fv_vals, weights, std_vals = [], [], []
        
        if pd.notna(row['M2_FV']) and pd.notna(row['M2_r2']):
            fv_vals.append(row['M2_FV'])
            weights.append(row['M2_r2'])
            std_vals.append(row['M2_std'])
        
        if pd.notna(row['SPX_FV']) and pd.notna(row['SPX_r2']):
            fv_vals.append(row['SPX_FV'])
            weights.append(row['SPX_r2'])
            std_vals.append(row['SPX_std'])
        
        if pd.notna(row['GOLD_FV']) and pd.notna(row['GOLD_r2']):
            fv_vals.append(row['GOLD_FV'])
            weights.append(row['GOLD_r2'])
            std_vals.append(row['GOLD_std'])
        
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
    
    weighted_results = composite.apply(weighted_avg, axis=1)
    composite['Composite_FV'] = weighted_results['Composite_FV']
    composite['Composite_std'] = weighted_results['Composite_std']
    
    # Individual model bands and z-scores
    for model in ['M2', 'SPX', 'GOLD']:
        log_fv = np.log(composite[f'{model}_FV'])
        std = composite[f'{model}_std']
        composite[f'{model}_upper_1'] = np.exp(log_fv + std)
        composite[f'{model}_lower_1'] = np.exp(log_fv - std)
        composite[f'{model}_upper_2'] = np.exp(log_fv + 2 * std)
        composite[f'{model}_lower_2'] = np.exp(log_fv - 2 * std)
        composite[f'{model}_z'] = (composite['log_BTC'] - log_fv) / std
    
    # Composite bands and z-score
    composite['log_composite'] = np.log(composite['Composite_FV'])
    composite['upper_1'] = np.exp(composite['log_composite'] + composite['Composite_std'])
    composite['lower_1'] = np.exp(composite['log_composite'] - composite['Composite_std'])
    composite['upper_2'] = np.exp(composite['log_composite'] + 2 * composite['Composite_std'])
    composite['lower_2'] = np.exp(composite['log_composite'] - 2 * composite['Composite_std'])
    composite['z_score'] = (composite['log_BTC'] - composite['log_composite']) / composite['Composite_std']
    
    return composite[composite['Composite_FV'].notna()]


def run_incremental_update(existing_df: pd.DataFrame) -> pd.DataFrame:
    """
    Incremental update: append new day(s) using cached models.
    Returns updated DataFrame or None if incremental update not possible.
    """
    cached = load_cached_models()
    if cached is None:
        print("  No cached models found, falling back to full rebuild")
        return None

    last_existing_date = existing_df.index[-1]
    print(f"  Last existing data: {last_existing_date.strftime('%Y-%m-%d')}")

    # Fetch fresh data to get today's values
    df = fetch_all_data()
    new_dates = df.index[df.index > last_existing_date]

    if len(new_dates) == 0:
        print("  No new data available")
        return existing_df

    print(f"  Adding {len(new_dates)} new day(s): {new_dates[0].strftime('%Y-%m-%d')} to {new_dates[-1].strftime('%Y-%m-%d')}")

    # Use cached models to predict for new dates
    new_rows = []
    for date in new_dates:
        row_data = {'date': date}

        # Get actual BTC price
        if date in df.index:
            row_data['BTC'] = df.loc[date, 'BTC']
            row_data['log_BTC'] = np.log(row_data['BTC'])

        # Predict fair values using cached models
        for model_name in ['M2', 'SPX', 'GOLD']:
            model_info = cached.get(model_name)
            if model_info is None:
                continue

            model = model_info['model']
            residual_std = model_info['residual_std']
            lead_days = model_info['lead_days']

            # Get the feature value (with lead if applicable)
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

    # Calculate rolling correlations for new rows (use last 120 days from existing + new)
    combined = pd.concat([existing_df, new_df])

    # Forward fill correlation values from existing data for simplicity
    # (Full recalculation would require more context)
    for model in ['M2', 'SPX', 'GOLD']:
        if f'{model}_r2' in existing_df.columns:
            last_r2 = existing_df[f'{model}_r2'].iloc[-1]
            new_df[f'{model}_r2'] = last_r2

    # Calculate composite FV for new rows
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

    # Calculate bands and z-scores for individual models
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

    # Merge with existing data, ensuring all columns align
    result = pd.concat([existing_df, new_df])
    result = result[~result.index.duplicated(keep='last')]
    return result.sort_index()


def update_github_file(filename: str, content: str):
    """Push CSV to GitHub."""
    github_token = os.environ.get("GITHUB_TOKEN")
    if not github_token:
        print("WARNING: No GITHUB_TOKEN found. Cannot push to GitHub.")
        return False
    
    repo = "nasserwahbeh/alphanatt-terminal"
    url = f"https://api.github.com/repos/{repo}/contents/{filename}"
    
    headers = {
        "Authorization": f"token {github_token}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    # Get current file SHA if exists
    response = requests.get(url, headers=headers)
    sha = response.json().get("sha") if response.status_code == 200 else None
    
    import base64
    encoded_content = base64.b64encode(content.encode()).decode()
    
    data = {
        "message": f"Update {filename} - {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
        "content": encoded_content,
    }
    if sha:
        data["sha"] = sha
    
    response = requests.put(url, headers=headers, json=data)
    if response.status_code in [200, 201]:
        print(f"✅ Successfully pushed {filename} to GitHub")
        return True
    else:
        print(f"❌ Failed to push to GitHub: {response.status_code}")
        print(response.text)
        return False


def main():
    print("=" * 70)
    print("COMPOSITE FAIR VALUE MODEL - DAILY UPDATE")
    print("=" * 70)
    print(f"Started at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")

    composite = None

    # Try to fetch existing CSV from GitHub if not present locally
    # This enables incremental updates on stateless Railway deployments
    fetch_csv_from_github()

    # Try incremental update first (fast path)
    if os.path.exists(CSV_FILENAME):
        try:
            existing = pd.read_csv(CSV_FILENAME, index_col=0, parse_dates=True)
            last_date = existing.index[-1].date()
            today = datetime.utcnow().date()
            days_behind = (today - last_date).days

            if days_behind <= 3:  # Recent data exists, try incremental
                print(f"\nTrying incremental update (data is {days_behind} day(s) behind)...")
                composite = run_incremental_update(existing)
                if composite is not None:
                    print("✅ Incremental update successful!")
            else:
                print(f"\nData is {days_behind} days behind, running full rebuild...")
        except Exception as e:
            print(f"\nIncremental update failed: {e}")
            print("Falling back to full rebuild...")

    # Fall back to full rebuild if incremental didn't work
    if composite is None:
        print("\nRunning full model rebuild (this may take a few minutes)...")
        composite = run_composite_model()

    # Save to CSV
    csv_content = composite.to_csv()

    # Save locally (in cron container)
    with open(CSV_FILENAME, 'w') as f:
        f.write(csv_content)
    print(f"\n✅ Saved locally: {CSV_FILENAME}")
    
    # Push to GitHub (main locations where backend reads from)
    update_github_file(CSV_FILENAME, csv_content)
    update_github_file(f"backend/{CSV_FILENAME}", csv_content)
    
    # Print summary
    hist = composite[composite['BTC'].notna()]
    latest = hist.iloc[-1]
    z = latest['z_score']
    
    print("\n" + "=" * 50)
    print("SUMMARY")
    print("=" * 50)
    print(f"Data range: {hist.index[0].strftime('%Y-%m-%d')} to {hist.index[-1].strftime('%Y-%m-%d')}")
    print(f"Total rows: {len(composite)}")
    print(f"Current BTC: ${latest['BTC']:,.0f}")
    print(f"Composite FV: ${latest['Composite_FV']:,.0f}")
    print(f"Z-Score: {z:.2f}")
    print(f"\nModel Weights (120-day Correlation):")
    total_r2 = latest['M2_r2'] + latest['SPX_r2'] + latest['GOLD_r2']
    if total_r2 > 0:
        print(f"  M2:   {latest['M2_r2']/total_r2*100:.1f}% (R²={latest['M2_r2']:.3f})")
        print(f"  SPX:  {latest['SPX_r2']/total_r2*100:.1f}% (R²={latest['SPX_r2']:.3f})")
        print(f"  GOLD: {latest['GOLD_r2']/total_r2*100:.1f}% (R²={latest['GOLD_r2']:.3f})")
    
    print(f"\nCompleted at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
    

if __name__ == "__main__":
    main()
