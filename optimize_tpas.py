import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
from bayes_opt import BayesianOptimization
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

def run_strategy(rsi_len, rsi_ema, dema_len, median_len, atr_mult, sw_s, sw_l):
    # Note: Removed std_len as it was unused
    
    # Cast params
    rsi_len, rsi_ema = int(rsi_len), int(rsi_ema)
    dema_len, median_len = int(dema_len), int(median_len)
    sw_s, sw_l = int(sw_s), int(sw_l)
    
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
        
        # --- SCORING ---
        view = final_eq[final_eq.index >= OPTIMIZE_FROM]
        
        # Rebase to 1.0 at the start of the optimization period
        # This matches the Dashboard's logic
        if not view.empty and view.iloc[0] > 0:
            view = view / view.iloc[0]
            
        final_equity = view.iloc[-1]
        
        if final_equity < 0.01: return 0.0
        return final_equity

    except Exception as e:
        return 0.0

# ==========================================
# 3. RUN
# ==========================================
pbounds = {
    'rsi_len': (1, 100),
    'rsi_ema': (1, 30),
    'dema_len': (1, 100),
    'median_len': (1, 100),
    'atr_mult': (0.1, 5.0),
    # 'std_len': (1, 100), # Removed unused param
    'sw_s': (1, 10),
    'sw_l': (11, 100)
}

optimizer = BayesianOptimization(
    f=run_strategy,
    pbounds=pbounds,
    random_state=42,
    verbose=2
)

print("--- Optimizing TPAS for MAXIMUM PROFIT (Vectorized) ---")
# Increase iterations slightly as it's faster now? 
# Or keep same to show speedup.
optimizer.maximize(init_points=100, n_iter=400)
print("\n" + "="*50)
best = optimizer.max
print(f"BEST RESULT FOUND (Target: {best['target']:.4f})")
print("="*50)
print("Optimized Parameters:")
for param, value in sorted(best['params'].items()):
    print(f"{param:>15}: {value:.4f}")
print("="*50)