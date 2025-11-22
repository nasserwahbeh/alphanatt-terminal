import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import optuna
import warnings

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION
# ==========================================
DOWNLOAD_START = "2019-06-01"
OPTIMIZE_FROM = "2020-01-01"

ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

print("--- 1. Downloading Data ---")
tickers = list(ASSETS.values())
try:
    # Bulk download
    df_all = yf.download(tickers, start=DOWNLOAD_START, progress=False)
    
    # Handle MultiIndex if present
    if isinstance(df_all.columns, pd.MultiIndex):
        try:
            df_close = df_all['Close']
        except KeyError:
            try:
                df_close = df_all['Adj Close']
            except KeyError:
                df_close = pd.DataFrame()
    else:
        if 'Close' in df_all.columns:
            df_close = df_all['Close']
        elif 'Adj Close' in df_all.columns:
            df_close = df_all['Adj Close']
        else:
            df_close = df_all

    if df_close.empty:
        raise ValueError("No data downloaded")

    # Rename columns
    ticker_to_name = {v: k for k, v in ASSETS.items()}
    df_close = df_close.rename(columns=ticker_to_name)
    
    # Ensure columns exist
    for name in ASSETS.keys():
        if name not in df_close.columns:
            df_close[name] = np.nan

except Exception as e:
    print(f"Download failed: {e}")
    df_close = pd.DataFrame()

# NO DROPNA - Keep full history
aligned = df_close.ffill()
market_index = aligned.mean(axis=1, skipna=True)

# ==========================================
# 2. THE LOGIC CORE (Vectorized)
# ==========================================

def get_strategy_returns(signals, price_df):
    """
    Calculates strategy returns based on signals.
    Signal at index i determines position for i+1.
    """
    asset_rets = price_df.pct_change()
    asset_rets['CASH'] = 0.0
    
    # Shift signals to align with returns: Position[i] = Signal[i-1]
    positions = signals.shift(1).fillna("CASH")
    
    # Map positions to column indices
    col_map = {name: i for i, name in enumerate(asset_rets.columns)}
    pos_indices = positions.map(col_map).fillna(col_map['CASH']).astype(int)
    
    # Extract returns using numpy advanced indexing
    strat_rets = asset_rets.values[np.arange(len(asset_rets)), pos_indices]
    
    return pd.Series(strat_rets, index=asset_rets.index)

def calculate_metrics(rsi_len, rsi_ema, dema_len, median_len, atr_mult, sw_s, sw_l):
    """Calculate full metrics including omega, sharpe, drawdown, and profit."""
    try:
        # --- MRS LOGIC ---
        btc_trend = ta.sma(aligned['BTC'], length=200)
        is_bullish = aligned['BTC'] > btc_trend
        
        # Calculate RSI for all assets
        rsi_df = pd.DataFrame(index=aligned.index)
        for col in ['BTC', 'ETH', 'SOL']:
            rsi = ta.rsi(aligned[col], length=rsi_len)
            rsi_ema_val = ta.ema(rsi, length=rsi_ema)
            rsi_df[col] = rsi_ema_val
            
        best_asset_mrs = rsi_df.idxmin(axis=1)
        mrs_signals = best_asset_mrs.where(is_bullish, "CASH").fillna("CASH")
        
        # Calculate MRS Equity for Ratio
        mrs_rets = get_strategy_returns(mrs_signals, aligned)
        mrs_eq = (1 + mrs_rets).cumprod()

        # --- MDS LOGIC ---
        dema = ta.dema(market_index, length=dema_len)
        median = dema.rolling(median_len).median()
        atr = ta.atr(aligned['BTC'], aligned['BTC'], aligned['BTC'], length=12) * atr_mult
        upper = median + atr
        
        is_active = market_index > upper
        
        # ROC 10
        roc_df = (aligned[['BTC', 'ETH', 'SOL']] - aligned[['BTC', 'ETH', 'SOL']].shift(10)) / aligned[['BTC', 'ETH', 'SOL']].shift(10)
        best_asset_mds = roc_df.idxmax(axis=1)
        
        mds_signals = best_asset_mds.where(is_active, "CASH").fillna("CASH")
        
        # Calculate MDS Equity for Ratio
        mds_rets = get_strategy_returns(mds_signals, aligned)
        mds_eq = (1 + mds_rets).cumprod()

        # --- COMBINATION ---
        ratio = mds_eq.replace(0, 1) / mrs_eq.replace(0, 1)
        ratio = ratio.fillna(1.0)

        ema_s_val = ta.hma(ratio, length=sw_s)
        ema_l_val = ta.hma(ratio, length=sw_l)

        # Regime: Yesterday's HMA
        use_mds = (ema_s_val.shift(1) > ema_l_val.shift(1)).fillna(False)
        
        combined_signals = np.where(use_mds, mds_signals, mrs_signals)
        combined_signals = pd.Series(combined_signals, index=aligned.index)
        
        final_rets = get_strategy_returns(combined_signals, aligned)
        final_eq = (1 + final_rets).cumprod()
        
        # --- CALCULATE METRICS ---
        view = final_eq[final_eq.index >= OPTIMIZE_FROM]
        
        # Rebase to 1.0 at the start of the optimization period
        if not view.empty and view.iloc[0] > 0:
            view = view / view.iloc[0]
        
        # Net Profit
        net_profit = (view.iloc[-1] - 1) * 100 if not view.empty else 0.0
        
        # Daily returns for metrics
        daily_rets = final_rets[final_rets.index >= OPTIMIZE_FROM]
        
        # Sharpe Ratio
        sharpe = (daily_rets.mean() / daily_rets.std()) * np.sqrt(365) if daily_rets.std() != 0 else 0.0
        
        # Omega Ratio
        pos_sum = daily_rets[daily_rets > 0].sum()
        neg_sum = abs(daily_rets[daily_rets < 0].sum())
        omega = pos_sum / neg_sum if neg_sum != 0 else 0.0
        
        # Maximum Drawdown
        running_max = view.cummax()
        drawdown = (view - running_max) / running_max
        max_drawdown = abs(drawdown.min())
        
        return {
            'net_profit': net_profit,
            'sharpe': sharpe,
            'omega': omega,
            'max_drawdown': max_drawdown
        }
    except Exception as e:
        return {
            'net_profit': 0.0,
            'sharpe': 0.0,
            'omega': 0.0,
            'max_drawdown': 1.0
        }

# ==========================================
# 3. OPTUNA OBJECTIVE FUNCTION
# ==========================================

def objective(trial):
    """Optuna objective function: maximize Omega ratio."""
    # Suggest parameters - integers for most, float for atr_mult
    rsi_len = trial.suggest_int('rsi_len', 1, 100)
    rsi_ema = trial.suggest_int('rsi_ema', 1, 30)
    dema_len = trial.suggest_int('dema_len', 1, 100)
    median_len = trial.suggest_int('median_len', 1, 100)
    atr_mult = trial.suggest_float('atr_mult', 0.1, 5.0)
    sw_s = trial.suggest_int('sw_s', 1, 20)
    sw_l = trial.suggest_int('sw_l', 21, 100)
    
    # Calculate metrics
    metrics = calculate_metrics(rsi_len, rsi_ema, dema_len, median_len, atr_mult, sw_s, sw_l)
    
    return metrics['omega']

# ==========================================
# 4. RUN OPTIMIZATION
# ==========================================

print("--- Optimizing TPAS for MAXIMUM OMEGA RATIO (Optuna TPE) ---")

# Create study
study = optuna.create_study(
    direction='maximize',
    sampler=optuna.samplers.TPESampler(seed=42)
)

# Optimize
study.optimize(objective, n_trials=10000, show_progress_bar=True)

# ==========================================
# 5. DISPLAY RESULTS
# ==========================================

print("\n" + "="*50)
print("OPTIMIZATION COMPLETE")
print("="*50)

# Get best trial
best_trial = study.best_trial

# Calculate full metrics for best parameters
best_metrics = calculate_metrics(**best_trial.params)

print(f"\nBest Omega Ratio: {best_trial.value:.2f}")
print("="*50)
print("Performance Metrics:")
print(f"  Omega Ratio:   {best_metrics['omega']:.2f}")
print(f"  Sharpe Ratio:  {best_metrics['sharpe']:.2f}")
print(f"  Max Drawdown:  {best_metrics['max_drawdown']*100:.2f}%")
print(f"  Net Profit:    {best_metrics['net_profit']:.2f}%")
print("="*50)
print("Optimized Parameters:")
print(f"     rsi_len: {best_trial.params['rsi_len']}")
print(f"     rsi_ema: {best_trial.params['rsi_ema']}")
print(f"    dema_len: {best_trial.params['dema_len']}")
print(f"  median_len: {best_trial.params['median_len']}")
print(f"    atr_mult: {best_trial.params['atr_mult']:.4f}")
print(f"        sw_s: {best_trial.params['sw_s']}")
print(f"        sw_l: {best_trial.params['sw_l']}")
print("="*50)
print(f"\nTotal trials run: {len(study.trials)}")
print(f"Best trial number: {best_trial.number}")
