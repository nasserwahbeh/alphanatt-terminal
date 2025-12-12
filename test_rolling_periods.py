"""
Rolling Period Optimization Test for Composite Fair Value Model
================================================================
Tests different rolling periods for CORRELATION-BASED weight calculation
to find the optimal window for the composite fair value model.

Correlation is used instead of R² because:
- R² measures prediction accuracy (how close FV is to actual price)
- Correlation measures how well FV tracks price movements
- When FV has a consistent bias, R² will be near 0, but correlation can still be high

Usage:
    python test_rolling_periods.py

Output:
    - Console summary of performance metrics for each period
    - CSV file with detailed results: rolling_period_test_results.csv
"""

import pandas as pd
import numpy as np
import yfinance as yf
from sklearn.ensemble import RandomForestRegressor
from datetime import datetime, timedelta
import os
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')

# Try XGBoost
try:
    import xgboost as xgb
    HAS_XGBOOST = True
except ImportError:
    print("XGBoost not installed. Using Random Forest instead.")
    HAS_XGBOOST = False

# Rolling periods to test (1 to 200 in increments of 5)
ROLLING_PERIODS = list(range(5, 201, 5))  # 5, 10, 15, ..., 200

RESULTS_CSV = "rolling_period_test_results.csv"


def fetch_all_data() -> pd.DataFrame:
    """Fetch BTC, SPX, GOLD, and M2 data."""
    print("Fetching data...")
    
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


def run_single_model(df: pd.DataFrame, feature_col: str, lead_days: int = 0) -> pd.DataFrame:
    """Run walk-forward model for a single feature."""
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
    
    result_df['fair_value'] = result_df['fair_value'].ffill()
    result_df['residual_std'] = result_df['residual_std'].ffill()
    
    return result_df[['fair_value', 'residual_std']].rename(
        columns={'fair_value': f'{feature_col}_fair_value', 'residual_std': f'{feature_col}_residual_std'}
    )


def calculate_rolling_correlation(btc_log: pd.Series, fv_log: pd.Series, window: int = 30) -> pd.Series:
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


def run_composite_model_with_rolling_window(df: pd.DataFrame, m2_results: pd.DataFrame, 
                                             spx_results: pd.DataFrame, gold_results: pd.DataFrame,
                                             rolling_window: int) -> pd.DataFrame:
    """Run composite model with a specific rolling window for correlation calculation."""
    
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
    
    # Calculate rolling CORRELATION with specified window (uses column name 'r2' for compatibility)
    composite['M2_r2'] = calculate_rolling_correlation(composite['log_BTC'], composite['log_M2_FV'], window=rolling_window)
    composite['SPX_r2'] = calculate_rolling_correlation(composite['log_BTC'], composite['log_SPX_FV'], window=rolling_window)
    composite['GOLD_r2'] = calculate_rolling_correlation(composite['log_BTC'], composite['log_GOLD_FV'], window=rolling_window)
    
    # Forward fill correlation values
    composite['M2_r2'] = composite['M2_r2'].ffill()
    composite['SPX_r2'] = composite['SPX_r2'].ffill()
    composite['GOLD_r2'] = composite['GOLD_r2'].ffill()
    
    # Weighted average calculation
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
    
    # Z-score calculation
    composite['log_composite'] = np.log(composite['Composite_FV'])
    composite['z_score'] = (composite['log_BTC'] - composite['log_composite']) / composite['Composite_std']
    
    return composite[composite['Composite_FV'].notna()]


def calculate_performance_metrics(composite: pd.DataFrame) -> Dict[str, float]:
    """Calculate various performance metrics for the composite model."""
    
    # Filter to rows with actual BTC prices (not future projections)
    valid = composite[composite['BTC'].notna()].copy()
    
    if len(valid) < 50:
        return {}
    
    # 1. Overall R² of composite vs actual BTC
    y_true = valid['log_BTC'].values
    y_pred = valid['log_composite'].values
    valid_mask = ~np.isnan(y_true) & ~np.isnan(y_pred)
    y_true = y_true[valid_mask]
    y_pred = y_pred[valid_mask]
    
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    overall_r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else np.nan
    
    # 2. Mean Absolute Percentage Error (MAPE)
    actual_prices = valid['BTC'].values
    predicted_prices = valid['Composite_FV'].values
    valid_mask = (actual_prices > 0) & ~np.isnan(predicted_prices)
    mape = np.mean(np.abs((actual_prices[valid_mask] - predicted_prices[valid_mask]) / actual_prices[valid_mask])) * 100
    
    # 3. Root Mean Square Error (RMSE) in log space
    rmse_log = np.sqrt(np.mean((y_true - y_pred) ** 2))
    
    # 4. Z-score metrics
    z_scores = valid['z_score'].dropna()
    z_mean = z_scores.mean()
    z_std = z_scores.std()
    z_abs_mean = np.abs(z_scores).mean()
    
    # 5. Direction accuracy (does FV predict price direction?)
    valid['btc_return'] = valid['BTC'].pct_change()
    valid['fv_return'] = valid['Composite_FV'].pct_change()
    returns_valid = valid[['btc_return', 'fv_return']].dropna()
    direction_accuracy = (np.sign(returns_valid['btc_return']) == np.sign(returns_valid['fv_return'])).mean() * 100
    
    # 6. Weight stability (lower = more stable weights over time)
    weight_changes = []
    for col in ['M2_r2', 'SPX_r2', 'GOLD_r2']:
        weight_std = valid[col].pct_change().std()
        if not np.isnan(weight_std):
            weight_changes.append(weight_std)
    weight_volatility = np.mean(weight_changes) if weight_changes else np.nan
    
    # 7. Information Ratio (return / tracking error)
    tracking_error = np.std(y_true - y_pred)
    mean_diff = np.mean(y_true - y_pred)
    info_ratio = mean_diff / tracking_error if tracking_error > 0 else np.nan
    
    # 8. Max deviation from fair value
    max_overvalued = z_scores.max()
    max_undervalued = z_scores.min()
    
    return {
        'overall_r2': overall_r2,
        'mape': mape,
        'rmse_log': rmse_log,
        'z_mean': z_mean,
        'z_std': z_std,
        'z_abs_mean': z_abs_mean,
        'direction_accuracy': direction_accuracy,
        'weight_volatility': weight_volatility,
        'info_ratio': info_ratio,
        'max_overvalued': max_overvalued,
        'max_undervalued': max_undervalued,
        'num_observations': len(valid)
    }


def main():
    print("=" * 80)
    print("ROLLING PERIOD OPTIMIZATION TEST (CORRELATION-BASED)")
    print("Testing rolling periods from 5 to 200 days for correlation-based weights")
    print("=" * 80)
    print(f"Started at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"\nRolling periods to test: {ROLLING_PERIODS}")
    print(f"Total tests: {len(ROLLING_PERIODS)}")
    
    # Fetch data once
    df = fetch_all_data()
    
    # Run individual models once (they don't change with rolling window)
    print("\nRunning individual models (one-time)...")
    print("  Training M2 model...")
    m2_results = run_single_model(df.copy(), 'M2', lead_days=0)
    print("  Training SPX model...")
    spx_results = run_single_model(df.copy(), 'SPX', lead_days=80)
    print("  Training GOLD model...")
    gold_results = run_single_model(df.copy(), 'GOLD', lead_days=0)
    
    # Test each rolling period
    results = []
    print("\n" + "-" * 80)
    print("Testing rolling periods...")
    print("-" * 80)
    
    for i, period in enumerate(ROLLING_PERIODS):
        print(f"\n[{i+1}/{len(ROLLING_PERIODS)}] Testing rolling period: {period} days")
        
        # Run composite model with this rolling window
        composite = run_composite_model_with_rolling_window(
            df, m2_results, spx_results, gold_results, rolling_window=period
        )
        
        # Calculate performance metrics
        metrics = calculate_performance_metrics(composite)
        metrics['rolling_period'] = period
        results.append(metrics)
        
        # Print key metrics
        print(f"    R²: {metrics.get('overall_r2', np.nan):.4f} | "
              f"MAPE: {metrics.get('mape', np.nan):.2f}% | "
              f"Direction Acc: {metrics.get('direction_accuracy', np.nan):.1f}%")
    
    # Convert to DataFrame for analysis
    results_df = pd.DataFrame(results)
    results_df = results_df.set_index('rolling_period')
    
    # Save results
    results_df.to_csv(RESULTS_CSV)
    print(f"\n✅ Results saved to: {RESULTS_CSV}")
    
    # Print summary
    print("\n" + "=" * 80)
    print("RESULTS SUMMARY")
    print("=" * 80)
    
    # Best periods by different metrics
    print("\n📊 Best Rolling Period by Metric:")
    print("-" * 50)
    
    if 'overall_r2' in results_df:
        valid_r2 = results_df['overall_r2'].dropna()
        if len(valid_r2) > 0:
            best_r2 = valid_r2.idxmax()
            print(f"  Highest R²:           {best_r2} days (R² = {results_df.loc[best_r2, 'overall_r2']:.4f})")
    
    if 'mape' in results_df:
        valid_mape = results_df['mape'].dropna()
        if len(valid_mape) > 0:
            best_mape = valid_mape.idxmin()
            print(f"  Lowest MAPE:          {best_mape} days (MAPE = {results_df.loc[best_mape, 'mape']:.2f}%)")
    
    if 'direction_accuracy' in results_df:
        valid_dir = results_df['direction_accuracy'].dropna()
        if len(valid_dir) > 0:
            best_dir = valid_dir.idxmax()
            print(f"  Best Direction Acc:   {best_dir} days (Acc = {results_df.loc[best_dir, 'direction_accuracy']:.1f}%)")
    
    if 'z_abs_mean' in results_df:
        valid_z = results_df['z_abs_mean'].dropna()
        if len(valid_z) > 0:
            best_z = valid_z.idxmin()
            print(f"  Lowest Avg |Z-score|: {best_z} days (|Z| = {results_df.loc[best_z, 'z_abs_mean']:.3f})")
    
    if 'weight_volatility' in results_df:
        valid_wv = results_df['weight_volatility'].dropna()
        if len(valid_wv) > 0:
            stable = valid_wv.idxmin()
            print(f"  Most Stable Weights:  {stable} days (Vol = {results_df.loc[stable, 'weight_volatility']:.4f})")
    
    # Full results table
    print("\n📋 Full Results Table:")
    print("-" * 80)
    
    # Format for display
    display_cols = ['overall_r2', 'mape', 'direction_accuracy', 'z_abs_mean', 'weight_volatility']
    available_cols = [c for c in display_cols if c in results_df.columns]
    
    pd.set_option('display.max_rows', None)
    pd.set_option('display.width', None)
    print(results_df[available_cols].to_string())
    
    # Recommendation
    print("\n" + "=" * 80)
    print("💡 RECOMMENDATION")
    print("=" * 80)
    
    # Create a simple score combining key metrics (normalized)
    score_df = results_df.copy()
    
    # Normalize metrics (higher is better for all), handle NaN
    if 'overall_r2' in score_df:
        col = score_df['overall_r2'].dropna()
        if len(col) > 0 and col.max() != col.min():
            score_df['r2_score'] = (score_df['overall_r2'] - col.min()) / (col.max() - col.min() + 1e-10)
    if 'mape' in score_df:
        col = score_df['mape'].dropna()
        if len(col) > 0 and col.max() != col.min():
            score_df['mape_score'] = 1 - (score_df['mape'] - col.min()) / (col.max() - col.min() + 1e-10)
    if 'direction_accuracy' in score_df:
        col = score_df['direction_accuracy'].dropna()
        if len(col) > 0 and col.max() != col.min():
            score_df['dir_score'] = (col - col.min()) / (col.max() - col.min() + 1e-10)
    if 'z_abs_mean' in score_df:
        col = score_df['z_abs_mean'].dropna()
        if len(col) > 0 and col.max() != col.min():
            score_df['z_score_norm'] = 1 - (score_df['z_abs_mean'] - col.min()) / (col.max() - col.min() + 1e-10)
    
    # Combine scores (equal weight)
    score_cols = [c for c in ['r2_score', 'mape_score', 'dir_score', 'z_score_norm'] if c in score_df.columns]
    if score_cols:
        score_df['combined_score'] = score_df[score_cols].mean(axis=1, skipna=True)
        valid_scores = score_df['combined_score'].dropna()
        
        if len(valid_scores) > 0:
            best_overall = valid_scores.idxmax()
            
            print(f"\nBased on a combined score of R², MAPE, Direction Accuracy, and Z-score:")
            print(f"  🏆 Recommended Rolling Period: {best_overall} days")
            print(f"\nMetrics at {best_overall} days:")
            print(f"  - R²:               {results_df.loc[best_overall, 'overall_r2']:.4f}")
            print(f"  - MAPE:             {results_df.loc[best_overall, 'mape']:.2f}%")
            print(f"  - Direction Acc:    {results_df.loc[best_overall, 'direction_accuracy']:.1f}%")
            print(f"  - Avg |Z-score|:    {results_df.loc[best_overall, 'z_abs_mean']:.3f}")
            
            # Compare to current 30-day setting
            if 30 in results_df.index and pd.notna(results_df.loc[30, 'overall_r2']):
                print(f"\nComparison to current 30-day setting:")
                print(f"  - R² difference:    {results_df.loc[best_overall, 'overall_r2'] - results_df.loc[30, 'overall_r2']:+.4f}")
                print(f"  - MAPE difference:  {results_df.loc[best_overall, 'mape'] - results_df.loc[30, 'mape']:+.2f}%")
        else:
            print("\n⚠️ Could not determine best rolling period - insufficient valid data.")
    
    print(f"\nCompleted at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print("=" * 80)


if __name__ == "__main__":
    main()
