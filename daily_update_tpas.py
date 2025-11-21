import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import warnings
import os

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION (PASTE OPTIMIZED PARAMS HERE)
# ==========================================
CSV_FILENAME = "tpas_results.csv"
# Note: Even though we download from 2019, the dropna() 
# below will align the start date exactly with the optimizer's effective start
START_DATE = "2019-06-01" 

# --- PARAMS FROM OPTIMIZER ---
MRS_RSI_LEN = 90
MRS_RSI_EMA = 5

MDS_DEMA_LEN = 10
MDS_MEDIAN_LEN = 59
MDS_ATR_MULT = 1.0
MDS_STD_LEN = 20

SWITCH_S = 3
SWITCH_L = 15

ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

# ==========================================
# 2. ROBUST DATA ENGINE (MATCHING OPTIMIZER)
# ==========================================
print("--- 1. Downloading ---")
data = {}
for name, ticker in ASSETS.items():
    try:
        df = yf.download(ticker, start=START_DATE, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df = df.xs(ticker, axis=1, level=1)
        data[name] = df['Close']
    except: pass

# --- CRITICAL FIX START ---
aligned = pd.DataFrame(data).ffill()
market_index = aligned.mean(axis=1, skipna=True)

# This line forces the daily script to use the EXACT same dataset logic as the optimizer
# It removes rows where any asset is missing (e.g. early history before SOL existed)
aligned = aligned.dropna() 

# Re-align market index to the dropped data
market_index = market_index.loc[aligned.index]
# --- CRITICAL FIX END ---

# ==========================================
# 3. SYSTEM LOGIC
# ==========================================

def run_mrs():
    btc_trend = ta.sma(aligned['BTC'], length=200)
    is_bullish = aligned['BTC'] > btc_trend
    
    rsi_btc = ta.ema(ta.rsi(aligned['BTC'], length=MRS_RSI_LEN), length=MRS_RSI_EMA)
    rsi_eth = ta.ema(ta.rsi(aligned['ETH'], length=MRS_RSI_LEN), length=MRS_RSI_EMA)
    rsi_sol = ta.ema(ta.rsi(aligned['SOL'], length=MRS_RSI_LEN), length=MRS_RSI_EMA)
    
    equity = [1.0]
    winners = ["CASH"]
    
    # Match optimizer loop range exactly
    for i in range(1, len(aligned)):
        
        # Fallback for logic continuity
        if not is_bullish.iloc[i]:
            target = "CASH"
        else:
            cands = {}
            # Since we did dropna(), we don't strictly need isna checks, but keeping for safety
            if not pd.isna(rsi_btc.iloc[i]): cands['BTC'] = rsi_btc.iloc[i]
            if not pd.isna(rsi_eth.iloc[i]): cands['ETH'] = rsi_eth.iloc[i]
            if not pd.isna(rsi_sol.iloc[i]): cands['SOL'] = rsi_sol.iloc[i]
            
            target = min(cands, key=cands.get) if cands else "CASH"

        winners.append(target)
        
        prev = winners[i-1]
        ret = 0.0
        if prev != "CASH":
            try:
                curr = aligned[prev].iloc[i]
                prev_p = aligned[prev].iloc[i-1]
                ret = (curr - prev_p) / prev_p
            except: pass
        equity.append(equity[-1] * (1 + ret))
            
    return pd.Series(equity, index=aligned.index), winners

def run_mds():
    dema = ta.dema(market_index, length=MDS_DEMA_LEN)
    median = dema.rolling(MDS_MEDIAN_LEN).median()
    atr = ta.atr(aligned['BTC'], aligned['BTC'], aligned['BTC'], length=12) * MDS_ATR_MULT
    upper = median + atr
    
    equity = [1.0]
    winners = ["CASH"]
    
    for i in range(1, len(aligned)):
            
        curr = market_index.iloc[i]
        thresh = upper.iloc[i]
        
        if pd.isna(curr) or pd.isna(thresh) or curr <= thresh:
            target = "CASH"
        else:
            cands = {}
            for a in ['BTC', 'ETH', 'SOL']:
                # Optimizer Logic for MDS:
                # cands[a] = (aligned[a].iloc[i] - aligned[a].iloc[i-10]) / aligned[a].iloc[i-10]
                try:
                    roc = (aligned[a].iloc[i] - aligned[a].iloc[i-10]) / aligned[a].iloc[i-10]
                    cands[a] = roc
                except: pass
            
            target = max(cands, key=cands.get) if cands else "CASH"
            
        winners.append(target)
        
        prev = winners[i-1]
        ret = 0.0
        if prev != "CASH":
            try:
                curr = aligned[prev].iloc[i]
                prev_p = aligned[prev].iloc[i-1]
                ret = (curr - prev_p) / prev_p
            except: pass
        equity.append(equity[-1] * (1 + ret))
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# 4. COMBINATION & SAVE
# ==========================================
print("--- 2. Running Systems ---")
mrs_eq, mrs_sigs = run_mrs()
mds_eq, mds_sigs = run_mds()

# Handle division by zero/nan
ratio = mds_eq.replace(0, 1) / mrs_eq.replace(0, 1)
ratio = ratio.fillna(1.0)

ema_s = ta.hma(ratio, length=SWITCH_S)
ema_l = ta.hma(ratio, length=SWITCH_L)

eq = [1.0]
st_log = ["CASH"]
btc_eq = [1.0]

for i in range(1, len(aligned)):
    use_mds = False
    if not pd.isna(ema_s.iloc[i]) and not pd.isna(ema_l.iloc[i]):
        use_mds = ema_s.iloc[i] > ema_l.iloc[i]
    
    # Lookahead Protection: Use signal generated YESTERDAY (i-1)
    prev_idx = i-1
    target = mds_sigs[prev_idx] if use_mds else mrs_sigs[prev_idx]
    sys_tag = "MDS" if use_mds else "MRS"
    
    ret = 0.0
    if target != "CASH":
        try:
            curr = aligned[target].iloc[i]
            prev_p = aligned[target].iloc[i-1]
            ret = (curr - prev_p) / prev_p
        except: pass
        
    eq.append(eq[-1] * (1 + ret))
    st_log.append(f"{target} ({sys_tag})")
    
    # BTC Benchmark
    b_ret = 0.0
    try:
        curr = aligned['BTC'].iloc[i]
        prev_p = aligned['BTC'].iloc[i-1]
        b_ret = (curr - prev_p) / prev_p
    except: pass
    btc_eq.append(btc_eq[-1] * (1 + b_ret))

# Save
print("--- 3. Saving ---")
df_out = pd.DataFrame({
    "Date": aligned.index,
    "System_Equity": eq,
    "State": st_log,
    "BTC_Equity": btc_eq
})
df_out.set_index("Date", inplace=True)
df_out.to_csv(CSV_FILENAME)
print("Done.")