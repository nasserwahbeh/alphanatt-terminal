import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import warnings

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION
# ==========================================
CSV_FILENAME = "tpas_results.csv"
START_DATE = "2019-06-01" 

# --- PASTE YOUR OPTIMIZED PARAMS HERE ---
MRS_RSI_LEN = 82
MRS_RSI_EMA = 25 # Optimizer: int(25.85) = 25

MDS_DEMA_LEN = 10
MDS_MEDIAN_LEN = 55
MDS_ATR_MULT = 0.3464 # Optimizer: 0.3464
MDS_STD_LEN = 41

SWITCH_S = 5
SWITCH_L = 52

ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

# ==========================================
# 2. ROBUST DATA ENGINE
# ==========================================
print("--- 1. Downloading ---")
tickers = list(ASSETS.values())
try:
    # Bulk download
    df_all = yf.download(tickers, start=START_DATE, progress=False)
    
    # Handle MultiIndex if present
    if isinstance(df_all.columns, pd.MultiIndex):
        # Try to get 'Close'
        try:
            df_close = df_all['Close']
        except KeyError:
            # Fallback to 'Adj Close' if Close is missing
            try:
                df_close = df_all['Adj Close']
            except KeyError:
                print("Could not find 'Close' or 'Adj Close' in downloaded data.")
                df_close = pd.DataFrame()
    else:
        # Single level columns
        if 'Close' in df_all.columns:
            df_close = df_all['Close']
        elif 'Adj Close' in df_all.columns:
            df_close = df_all['Adj Close']
        else:
            # Assume it's already the close price series if it's a Series, or check content
            # But if we requested multiple tickers, we expect a DataFrame.
            # If yf returns a DataFrame with just tickers as columns (unlikely for default download), use it.
            df_close = df_all

    if df_close.empty:
        raise ValueError("No data downloaded or failed to extract Close prices.")

    # Rename columns to map Ticker -> Name (e.g. BTC-USD -> BTC)
    # Invert ASSETS dict for mapping
    ticker_to_name = {v: k for k, v in ASSETS.items()}
    df_close = df_close.rename(columns=ticker_to_name)
    
    # Ensure we have all expected columns
    for name in ASSETS.keys():
        if name not in df_close.columns:
            print(f"Warning: {name} not found in downloaded data.")
            df_close[name] = np.nan

except Exception as e:
    print(f"Download failed: {e}")
    df_close = pd.DataFrame()

# NO DROPNA: Keeps 2019 data intact.
aligned = df_close.ffill()
market_index = aligned.mean(axis=1, skipna=True)

# ==========================================
# 3. SYSTEM LOGIC (Vectorized)
# ==========================================

def get_strategy_returns(signals, price_df):
    """
    Calculates strategy returns based on signals.
    Signal at index i determines position for i+1.
    """
    # Calculate daily returns of assets
    asset_rets = price_df.pct_change()
    asset_rets['CASH'] = 0.0
    
    # Shift signals to align with returns:
    # Signal[i] decides position for Return[i+1]
    # So Position[i] = Signal[i-1]
    positions = signals.shift(1).fillna("CASH")
    
    # Lookup returns
    # We need to map column names to integer indices for fast lookup
    col_map = {name: i for i, name in enumerate(asset_rets.columns)}
    
    # Map positions to column indices
    # Use map and fillna for safety (though positions should be valid)
    pos_indices = positions.map(col_map).fillna(col_map['CASH']).astype(int)
    
    # Extract returns using numpy advanced indexing
    # ret_values[i] = asset_rets.values[i, pos_indices[i]]
    strat_rets = asset_rets.values[np.arange(len(asset_rets)), pos_indices]
    
    return pd.Series(strat_rets, index=asset_rets.index), positions

def run_mrs_vectorized():
    # 1. Indicators
    btc_trend = ta.sma(aligned['BTC'], length=200)
    is_bullish = aligned['BTC'] > btc_trend
    
    # RSI
    rsi_df = pd.DataFrame(index=aligned.index)
    for col in ['BTC', 'ETH', 'SOL']:
        rsi = ta.rsi(aligned[col], length=MRS_RSI_LEN)
        rsi_ema = ta.ema(rsi, length=MRS_RSI_EMA)
        rsi_df[col] = rsi_ema
        
    # 2. Signal Generation
    # Find asset with min RSI
    # idxmin returns the column name with the minimum value
    best_asset = rsi_df.idxmin(axis=1)
    
    # Apply Logic:
    # If not bullish -> CASH
    # Else -> best_asset (if not NaN)
    
    # We need to handle where rsi is all NaN (early data) -> CASH
    # idxmin returns NaN if all NaNs? No, it might error or return something. 
    # Actually idxmin on all-NaN row returns NaN.
    
    signals = best_asset.where(is_bullish, "CASH")
    signals = signals.fillna("CASH") # Fill NaNs (e.g. early data or all RSIs nan)
    
    # 3. Returns
    returns, positions = get_strategy_returns(signals, aligned)
    equity = (1 + returns).cumprod()
    
    return equity, signals

def run_mds_vectorized():
    # 1. Indicators
    dema = ta.dema(market_index, length=MDS_DEMA_LEN)
    median = dema.rolling(MDS_MEDIAN_LEN).median()
    # ATR on BTC? Original code: ta.atr(aligned['BTC'], aligned['BTC'], aligned['BTC'], length=12)
    # Using Close for High/Low/Close is an approximation but matches original code
    atr = ta.atr(aligned['BTC'], aligned['BTC'], aligned['BTC'], length=12) * MDS_ATR_MULT
    upper = median + atr
    
    # 2. Signal Generation
    # Condition: market_index > upper
    is_active = market_index > upper
    
    # Candidates: (Price - Price_10d) / Price_10d
    # Shift 10 for 10 days ago
    roc_df = (aligned[['BTC', 'ETH', 'SOL']] - aligned[['BTC', 'ETH', 'SOL']].shift(10)) / aligned[['BTC', 'ETH', 'SOL']].shift(10)
    
    # Find max ROC
    best_asset = roc_df.idxmax(axis=1)
    
    # Apply Logic
    signals = best_asset.where(is_active, "CASH")
    signals = signals.fillna("CASH")
    
    # 3. Returns
    returns, positions = get_strategy_returns(signals, aligned)
    equity = (1 + returns).cumprod()
    
    return equity, signals

# ==========================================
# 4. COMBINATION & SAVE
# ==========================================
print("--- 2. Running Systems ---")
mrs_eq, mrs_sigs = run_mrs_vectorized()
mds_eq, mds_sigs = run_mds_vectorized()

# Handle division by zero/nan
ratio = mds_eq.replace(0, 1) / mrs_eq.replace(0, 1)
ratio = ratio.fillna(1.0)

ema_s = ta.hma(ratio, length=SWITCH_S)
ema_l = ta.hma(ratio, length=SWITCH_L)

# Regime Signal
# "Bias Fix: Use YESTERDAY'S HMA values to decide regime"
# So Regime[i] depends on ema_s[i-1] > ema_l[i-1]
use_mds = (ema_s.shift(1) > ema_l.shift(1)).fillna(False)

# Select Signal
# If use_mds[i] is True, use mds_sigs[i-1] (Wait, the signal logic in original loop:
# target = mds_sigs[prev_idx] if use_mds else mrs_sigs[prev_idx]
# where prev_idx = i-1.
# And 'target' is the position held for day 'i'.
# So Position[i] = Signal[i-1] selected based on Regime[i].
# And Regime[i] is based on HMA[i-1].
# Let's re-verify original loop:
# for i in range(1, len):
#    prev_idx = i-1
#    use_mds = ema_s[prev_idx] > ema_l[prev_idx]
#    target = mds_sigs[prev_idx] if use_mds else mrs_sigs[prev_idx]
#    ret = (curr - prev) ...
#    st_log.append(target)
#
# So at index i:
#   Regime determined by i-1 HMAs.
#   Target determined by i-1 Signals (from the sub-systems).
#   Wait, mds_sigs in original code: winners.append(target).
#   winners[k] is the target calculated at step k.
#   So winners[i-1] is the target calculated at step i-1.
#   So yes, we take the signal from i-1.
#   
#   In my vectorized sub-systems, 'signals' series aligns with 'aligned'.
#   signals[k] is the target calculated using data up to k.
#   So we want Position[i] = signals[i-1].
#   
#   Let's construct the Combined Position Series.
#   Position[i] = MDS_Signal[i-1] if (EMA_S[i-1] > EMA_L[i-1]) else MRS_Signal[i-1]
#   
#   So:
#   Combined_Signal[k] = MDS_Signal[k] if (EMA_S[k] > EMA_L[k]) else MRS_Signal[k]
#   Then Position = Combined_Signal.shift(1).
#   
#   Let's check the "Bias Fix" comment again:
#   "Use YESTERDAY'S HMA values to decide regime"
#   Loop i: prev_idx = i-1.
#   use_mds = ema_s[prev_idx] > ema_l[prev_idx]
#   target = mds_sigs[prev_idx] ...
#   
#   So the decision to use MDS or MRS for the position at `i` (holding from `i-1` to `i`? No, loop calculates return for `i`).
#   Original:
#   prev = winners[i-1].
#   ret = (price[i] - price[i-1]) / price[i-1].
#   So `winners[i-1]` is the asset held from `i-1` to `i`.
#   And `winners[i-1]` was determined at step `i-1`.
#   At step `i-1`:
#      use_mds = ema_s[i-2] > ema_l[i-2]  (If we follow the loop logic strictly? No)
#      Wait, the loop for combination is:
#      for i in range(1, len):
#          prev_idx = i-1
#          use_mds = ema_s[prev_idx] > ema_l[prev_idx]
#          target = mds_sigs[prev_idx] ...
#          st_log.append(target)
#          ret calculated for target.
#   
#   So `target` (the asset held at `i`) is chosen based on HMA at `i-1`.
# Use the shifted regime signal we calculated above
combined_signals = np.where(use_mds, mds_sigs, mrs_sigs)
combined_signals = pd.Series(combined_signals, index=aligned.index)

# Calculate Returns
final_returns, final_positions = get_strategy_returns(combined_signals, aligned)
final_equity = (1 + final_returns).cumprod()

# State Log
# Position[i] is the target.
# System Tag depends on the regime at i-1 (which is use_mds[i]).
sys_tags = np.where(use_mds, "MDS", "MRS")
# Align with positions
state_log = final_positions + " (" + sys_tags + ")"

# BTC Benchmark
btc_ret = aligned['BTC'].pct_change().fillna(0)
btc_equity = (1 + btc_ret).cumprod()

# Save
print("--- 3. Saving ---")
df_out = pd.DataFrame({
    "System_Equity": final_equity,
    "State": state_log,
    "BTC_Equity": btc_equity
})
df_out.index.name = "Date"
df_out.to_csv(CSV_FILENAME)
print(f"Final System Equity (Total 2019+): {final_equity.iloc[-1]:.4f}")

# Calculate Rebased Equity for comparison with Optimizer/Dashboard
view = final_equity[final_equity.index >= "2020-01-01"]
if not view.empty and view.iloc[0] > 0:
    rebased_val = view.iloc[-1] / view.iloc[0]
    print(f"Final System Equity (Rebased 2020+): {rebased_val:.4f}")

print("Done.")
