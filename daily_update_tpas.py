import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import warnings
import os

warnings.filterwarnings("ignore")

# ==========================================
# 1. GLOBAL CONFIGURATION (EDIT HERE)
# ==========================================
CSV_FILENAME = "tpas_results.csv"
START_DATE = "2019-06-01" # Fetch early for warmup

# --- MRS (Mean Reversion) SETTINGS ---
MRS_RSI_LEN = 65        # Lookback for RSI calculation
MRS_RSI_EMA = 2         # Smoothing for RSI
MRS_REGIME_LEN = 173    # Trend filter length (SMA)

# --- MDS (Momentum Breakout) SETTINGS ---
MDS_DEMA_LEN = 10        # Double EMA length for smoothing price
MDS_MEDIAN_LEN = 40     # Lookback for Rolling Median
MDS_ATR_LEN = 8        # Volatility measurement length
MDS_ATR_MULT = 0.3      # Width of the bands (Multiplier)
MDS_STD_LEN = 35        # Standard Deviation lookback

# --- SWITCHING LOGIC ---
# Compares the Equity Curve Ratio of MDS vs MRS
SWITCH_EMA_SHORT = 3    # Fast reaction MA
SWITCH_EMA_LONG = 15    # Slow trend MA

# --- ASSETS ---
ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

# ==========================================
# 2. ROBUST DATA ENGINE
# ==========================================
print("--- 1. Downloading TPAS Data ---")
data = {}
for name, ticker in ASSETS.items():
    try:
        df = yf.download(ticker, start=START_DATE, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df = df.xs(ticker, axis=1, level=1)
        data[name] = df['Close']
    except: pass

# Dynamic DataFrame: Forward fill to handle weekends, keep NaNs for unlaunched coins
aligned = pd.DataFrame(data).ffill()
market_index = aligned.mean(axis=1, skipna=True)

# ==========================================
# 3. SYSTEM LOGIC
# ==========================================

def run_mrs():
    # Regime: BTC > SMA(MRS_REGIME_LEN)
    btc_trend = ta.sma(aligned['BTC'], length=MRS_REGIME_LEN)
    is_bullish = aligned['BTC'] > btc_trend
    
    # RSI Calculations
    rsi_btc = ta.rsi(aligned['BTC'], length=MRS_RSI_LEN)
    rsi_eth = ta.rsi(aligned['ETH'], length=MRS_RSI_LEN)
    rsi_sol = ta.rsi(aligned['SOL'], length=MRS_RSI_LEN)
    
    # EMA Smoothing
    ema_r_btc = ta.ema(rsi_btc, length=MRS_RSI_EMA)
    ema_r_eth = ta.ema(rsi_eth, length=MRS_RSI_EMA)
    ema_r_sol = ta.ema(rsi_sol, length=MRS_RSI_EMA)
    
    equity = [1.0]
    winners = ["CASH"]
    start_idx = MRS_REGIME_LEN + 50 # Buffer
    
    for i in range(1, len(aligned)):
        if i < start_idx:
            equity.append(1.0)
            winners.append("WARMUP")
            continue
            
        # 1. Regime Check
        if not is_bullish.iloc[i]:
            target = "CASH"
        else:
            # 2. Pick Lowest RSI (Mean Reversion)
            cands = {}
            if not pd.isna(aligned['BTC'].iloc[i]) and not pd.isna(ema_r_btc.iloc[i]): 
                cands['BTC'] = ema_r_btc.iloc[i]
            if not pd.isna(aligned['ETH'].iloc[i]) and not pd.isna(ema_r_eth.iloc[i]): 
                cands['ETH'] = ema_r_eth.iloc[i]
            if not pd.isna(aligned['SOL'].iloc[i]) and not pd.isna(ema_r_sol.iloc[i]): 
                cands['SOL'] = ema_r_sol.iloc[i]
            
            target = min(cands, key=cands.get) if cands else "BTC"

        winners.append(target)
        
        # 3. Equity
        prev = winners[i-1]
        if prev != "CASH" and prev != "WARMUP":
            try:
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
                if pd.isna(ret): ret = 0.0
            except: ret = 0.0
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

def run_mds():
    # Median Breakout
    dema = ta.dema(market_index, length=MDS_DEMA_LEN)
    median = dema.rolling(MDS_MEDIAN_LEN).median()
    std = median.rolling(MDS_STD_LEN).std()
    
    # Bands: Use BTC vol proxy as fallback if market index fails
    atr = ta.atr(aligned['BTC'], aligned['BTC'], aligned['BTC'], length=MDS_ATR_LEN) * MDS_ATR_MULT
    upper = median + atr
    
    equity = [1.0]
    winners = ["CASH"]
    start_idx = MDS_MEDIAN_LEN + 50
    
    for i in range(1, len(aligned)):
        if i < start_idx:
            equity.append(1.0)
            winners.append("WARMUP")
            continue
            
        # Signal: Breakout above Upper Band
        curr_val = market_index.iloc[i]
        thresh = upper.iloc[i]
        
        if pd.isna(curr_val) or pd.isna(thresh):
            target = "CASH"
        elif curr_val > thresh:
            # Pick Highest Momentum (ROC 10)
            moms = {}
            for a in ['BTC', 'ETH', 'SOL']:
                if not pd.isna(aligned[a].iloc[i]) and not pd.isna(aligned[a].iloc[i-10]):
                    roc = (aligned[a].iloc[i] - aligned[a].iloc[i-10]) / aligned[a].iloc[i-10]
                    moms[a] = roc
            target = max(moms, key=moms.get) if moms else "BTC"
        else:
            target = "CASH"
            
        winners.append(target)
        
        # Eq
        prev = winners[i-1]
        if prev != "CASH" and prev != "WARMUP":
            try:
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
                if pd.isna(ret): ret = 0.0
            except: ret = 0.0
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# FINAL COMBINATION (Ratio Switch)
# ==========================================
print("--- 2. Running Systems ---")
mrs_eq, mrs_sigs = run_mrs()
mds_eq, mds_sigs = run_mds()

# Switch Ratio
ratio = mds_eq / mrs_eq
ema_s = ta.hma(ratio, length=SWITCH_EMA_SHORT)
ema_l = ta.hma(ratio, length=SWITCH_EMA_LONG)

eq = [1.0]
st_log = ["CASH"]
btc_eq = [1.0]

print("--- 3. Combining ---")
for i in range(1, len(aligned)):
    # 1. Switch Logic
    use_mds = False
    if not pd.isna(ema_s.iloc[i]) and not pd.isna(ema_l.iloc[i]):
        use_mds = ema_s.iloc[i] > ema_l.iloc[i]
        
    # 2. Pick System
    if use_mds:
        target = mds_sigs[i-1]
        sys_tag = "MDS"
    else:
        target = mrs_sigs[i-1]
        sys_tag = "MRS"
        
    # 3. Calculate Return
    if target != "CASH" and target != "WARMUP":
        try:
            curr_p = aligned[target].iloc[i]
            prev_p = aligned[target].iloc[i-1]
            if pd.isna(curr_p) or pd.isna(prev_p): ret = 0.0
            else: ret = (curr_p - prev_p) / prev_p
        except: ret = 0.0
        
        eq.append(eq[-1] * (1 + ret))
        st_log.append(f"{target} ({sys_tag})")
    else:
        eq.append(eq[-1])
        st_log.append(f"CASH ({sys_tag})")
        
    # BTC Hodl
    try:
        b_ret = (aligned['BTC'].iloc[i] - aligned['BTC'].iloc[i-1]) / aligned['BTC'].iloc[i-1]
        if pd.isna(b_ret): b_ret = 0.0
    except: b_ret = 0.0
    btc_eq.append(btc_eq[-1] * (1 + b_ret))

# Save
print("--- 4. Saving ---")
df_out = pd.DataFrame({
    "Date": aligned.index,
    "System_Equity": eq,
    "State": st_log,
    "BTC_Equity": btc_eq
})
df_out.set_index("Date", inplace=True)
df_out.to_csv(CSV_FILENAME)
print("Done.")