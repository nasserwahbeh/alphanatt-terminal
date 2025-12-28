"""
Daily Update Script for Composite Fair Value Model
===================================================
Run this locally or via cron to pre-compute the composite fair value data.
The results are saved to a CSV file that the backend reads from.

Usage:
    python daily_update_composite_fv.py
    
This generates: composite_fv_results.csv
"""

import pandas as pd
import numpy as np
import yfinance as yf  # Still needed for SPX (stock market data)
from sklearn.ensemble import RandomForestRegressor
from datetime import datetime, timedelta
import os
import requests

# Import CoinGecko client for crypto/gold prices
from coingecko_client import CoinGeckoClient

# Try XGBoost
try:
    import xgboost as xgb
    HAS_XGBOOST = True
except ImportError:
    print("XGBoost not installed. Using Random Forest instead.")
    HAS_XGBOOST = False

CSV_FILENAME = "composite_fv_results.csv"


def fetch_all_data() -> pd.DataFrame:
    """Fetch BTC, SPX, GOLD, and M2 data."""
    print("Fetching data...")
    
    # Initialize CoinGecko client
    try:
        cg_client = CoinGeckoClient()
    except ValueError as e:
        print(f"CoinGecko API key not configured: {e}")
        print("Falling back to yfinance for all data...")
        return _fetch_all_data_yfinance()
    
    # BTC from CoinGecko (Basic plan: max 2 years daily data)
    print("  Fetching BTC from CoinGecko...")
    end_date = datetime.now().strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=730)).strftime("%Y-%m-%d")  # 2 years
    btc_df = cg_client.get_historical_prices("bitcoin", start_date, end_date)
    if btc_df.empty:
        print("  Warning: CoinGecko BTC data empty, falling back to yfinance")
        return _fetch_all_data_yfinance()
    btc_series = btc_df['price'].rename('BTC')
    
    # SPX from yfinance (stock market data not on CoinGecko)
    print("  Fetching SPX from yfinance...")
    spx_df = yf.download("^GSPC", period="10y", interval="1d", progress=False)
    if isinstance(spx_df.columns, pd.MultiIndex):
        spx_df.columns = spx_df.columns.get_level_values(0)
    if spx_df.index.tz is not None:
        spx_df.index = spx_df.index.tz_localize(None)
    spx_series = spx_df['Close'].rename('SPX')
    
    # GOLD from CoinGecko (using PAX Gold as proxy)
    print("  Fetching GOLD from CoinGecko (pax-gold)...")
    gold_df = cg_client.get_historical_prices("pax-gold", start_date, end_date)
    if gold_df.empty:
        print("  Warning: CoinGecko GOLD data empty, falling back to yfinance GLD")
        gold_df = yf.download("GLD", period="10y", interval="1d", progress=False)
        if isinstance(gold_df.columns, pd.MultiIndex):
            gold_df.columns = gold_df.columns.get_level_values(0)
        if gold_df.index.tz is not None:
            gold_df.index = gold_df.index.tz_localize(None)
        gold_series = gold_df['Close'].rename('GOLD')
    else:
        gold_series = gold_df['price'].rename('GOLD')
    
    # M2 from Google Sheet (macro data, not on CoinGecko)
    print("  Fetching M2 from Google Sheets...")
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


def _fetch_all_data_yfinance() -> pd.DataFrame:
    """Fallback function using yfinance for all data."""
    print("Using yfinance fallback for all data...")
    
    # BTC
    btc_df = yf.download("BTC-USD", period="10y", interval="1d", progress=False)
    if isinstance(btc_df.columns, pd.MultiIndex):
        btc_df.columns = btc_df.columns.get_level_values(0)
    if btc_df.index.tz is not None:
        btc_df.index = btc_df.index.tz_localize(None)
    btc_series = btc_df['Close'].rename('BTC')
    
    # SPX
    spx_df = yf.download("^GSPC", period="10y", interval="1d", progress=False)
    if isinstance(spx_df.columns, pd.MultiIndex):
        spx_df.columns = spx_df.columns.get_level_values(0)
    if spx_df.index.tz is not None:
        spx_df.index = spx_df.index.tz_localize(None)
    spx_series = spx_df['Close'].rename('SPX')
    
    # GOLD
    gold_df = yf.download("GLD", period="10y", interval="1d", progress=False)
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
    """Run walk-forward model for a single feature."""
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
    
    return result_df[['fair_value', 'residual_std']].rename(
        columns={'fair_value': f'{feature_col}_fair_value', 'residual_std': f'{feature_col}_residual_std'}
    )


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
    m2_results = run_single_model(df.copy(), 'M2', lead_days=0)
    spx_results = run_single_model(df.copy(), 'SPX', lead_days=80)
    gold_results = run_single_model(df.copy(), 'GOLD', lead_days=0)
    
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
    
    # Run the full composite model
    composite = run_composite_model()
    
    # Save to CSV
    csv_content = composite.to_csv()
    
    # Save locally
    with open(CSV_FILENAME, 'w') as f:
        f.write(csv_content)
    print(f"\n✅ Saved locally: {CSV_FILENAME}")
    
    # Also save to backend folder
    backend_path = os.path.join("backend", CSV_FILENAME)
    with open(backend_path, 'w') as f:
        f.write(csv_content)
    print(f"✅ Saved to backend: {backend_path}")
    
    # Push to GitHub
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
        print(f"  M2:   {latest['M2_r2']/total_r2*100:.1f}% (corr={latest['M2_r2']:.3f})")
        print(f"  SPX:  {latest['SPX_r2']/total_r2*100:.1f}% (corr={latest['SPX_r2']:.3f})")
        print(f"  GOLD: {latest['GOLD_r2']/total_r2*100:.1f}% (corr={latest['GOLD_r2']:.3f})")
    
    # === MODEL EVALUATION METRICS ===
    print("\n" + "=" * 50)
    print("MODEL EVALUATION METRICS")
    print("=" * 50)
    
    # Filter to valid data for metrics
    valid_hist = hist.dropna(subset=['BTC', 'Composite_FV', 'z_score'])
    log_btc = np.log(valid_hist['BTC'])
    log_fv = np.log(valid_hist['Composite_FV'])
    
    # 1. R² (Coefficient of Determination)
    ss_res = np.sum((log_btc - log_fv)**2)
    ss_tot = np.sum((log_btc - log_btc.mean())**2)
    r2 = 1 - (ss_res / ss_tot)
    print(f"\n1. FIT METRICS:")
    print(f"   R² (log scale):     {r2:.4f}")
    
    # 2. Correlation
    correlation = np.corrcoef(log_btc, log_fv)[0, 1]
    print(f"   Correlation:        {correlation:.4f}")
    
    # 3. MAPE (Mean Absolute Percentage Error)
    mape = np.mean(np.abs((valid_hist['BTC'] - valid_hist['Composite_FV']) / valid_hist['BTC'])) * 100
    print(f"   MAPE:               {mape:.2f}%")
    
    # 4. RMSE (in log terms, interpretable as % error)
    rmse_log = np.sqrt(np.mean((log_btc - log_fv)**2))
    print(f"   RMSE (log):         {rmse_log:.4f} (~{rmse_log*100:.1f}% error)")
    
    # 5. Direction Accuracy
    btc_returns = valid_hist['BTC'].pct_change().dropna()
    fv_returns = valid_hist['Composite_FV'].pct_change().dropna()
    common_idx = btc_returns.index.intersection(fv_returns.index)
    direction_match = (np.sign(btc_returns.loc[common_idx]) == np.sign(fv_returns.loc[common_idx]))
    direction_acc = direction_match.mean() * 100
    print(f"\n2. PREDICTIVE METRICS:")
    print(f"   Direction Accuracy: {direction_acc:.1f}%")
    
    # 6. Z-Score Calibration Metrics
    z_scores = valid_hist['z_score'].dropna()
    mean_z = z_scores.mean()
    mean_abs_z = np.abs(z_scores).mean()
    z_std = z_scores.std()
    pct_extreme = ((z_scores < -2) | (z_scores > 2)).mean() * 100
    print(f"\n3. Z-SCORE CALIBRATION:")
    print(f"   Mean Z-Score:       {mean_z:.3f} (should be ~0)")
    print(f"   Mean |Z-Score|:     {mean_abs_z:.3f} (well-calibrated ~0.8)")
    print(f"   Z-Score Std Dev:    {z_std:.3f} (should be ~1.0)")
    print(f"   Extreme (|Z|>2):    {pct_extreme:.1f}% (expected ~5%)")
    
    # 7. Hit Rate on Extreme Z-Scores (mean reversion signal quality)
    print(f"\n4. SIGNAL QUALITY (Mean Reversion):")
    
    # When Z < -1 (undervalued), does price tend to rise?
    future_returns = valid_hist['BTC'].pct_change(periods=30).shift(-30)  # 30-day forward return
    undervalued = (z_scores < -1)
    overvalued = (z_scores > 1)
    
    if undervalued.sum() > 0:
        undervalued_returns = future_returns[undervalued].dropna()
        if len(undervalued_returns) > 0:
            hit_rate_under = (undervalued_returns > 0).mean() * 100
            avg_return_under = undervalued_returns.mean() * 100
            print(f"   Z < -1 (undervalued): {undervalued.sum()} occurrences")
            print(f"      30-day hit rate: {hit_rate_under:.1f}%")
            print(f"      Avg 30-day return: {avg_return_under:+.1f}%")
    
    if overvalued.sum() > 0:
        overvalued_returns = future_returns[overvalued].dropna()
        if len(overvalued_returns) > 0:
            hit_rate_over = (overvalued_returns < 0).mean() * 100
            avg_return_over = overvalued_returns.mean() * 100
            print(f"   Z > +1 (overvalued):  {overvalued.sum()} occurrences")
            print(f"      30-day hit rate: {hit_rate_over:.1f}%")
            print(f"      Avg 30-day return: {avg_return_over:+.1f}%")
    
    print(f"\nCompleted at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
    

if __name__ == "__main__":
    main()
