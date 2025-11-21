import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import warnings
import os

warnings.filterwarnings("ignore")

# ==========================================
# CONFIGURATION
# ==========================================
CSV_FILENAME = "tpas_results.csv"
START_DATE = "2019-06-01" # Warmup buffer

# AGGRESSIVE MODE HARDCODED
DEFENSIVE_MODE = False 
EMA_SHORT = 5 
EMA_LONG = 25

ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

# ==========================================
# 1. DATA ENGINE (Dynamic Start)
# ==========================================
print("--- 1. Downloading TPAS Data ---")
data = {}
for name, ticker in ASSETS.items():
    try:
        df = yf.download(ticker, start=START_DATE, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df = df.xs(ticker, axis=1, level=1)
        data[name] = df['Close']
    except: pass

aligned = pd.DataFrame(data).ffill()
market_index = aligned.mean(axis=1, skipna=True)

# ==========================================
# 2. SYSTEM LOGIC
# ==========================================

def run_mrs():
    # Regime: BTC > 200 SMA
    btc_trend = ta.sma(aligned['BTC'], length=200)
    is_bullish = aligned['BTC'] > btc_trend
    
    # RSI
    rsi_btc = ta.rsi(aligned['BTC'], length=14)
    rsi_eth = ta.rsi(aligned['ETH'], length=14)
    rsi_sol = ta.rsi(aligned['SOL'], length=14)
    
    equity = [1.0]
    winners = ["CASH"]
    start_idx = 200
    
    for i in range(1, len(aligned)):
        if i < start_idx:
            equity.append(1.0)
            winners.append("WARMUP")
            continue
            
        if not is_bullish.iloc[i]:
            target = "CASH"
        else:
            # Pick lowest RSI among valid assets
            cands = {}
            if not pd.isna(aligned['BTC'].iloc[i]): cands['BTC'] = rsi_btc.iloc[i]
            if not pd.isna(aligned['ETH'].iloc[i]): cands['ETH'] = rsi_eth.iloc[i]
            if not pd.isna(aligned['SOL'].iloc[i]): cands['SOL'] = rsi_sol.iloc[i]
            
            target = min(cands, key=cands.get) if cands else "BTC"

        winners.append(target)
        
        # Eq
        prev = winners[i-1]
        if prev != "CASH" and prev != "WARMUP":
            try:
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
            except: ret = 0.0
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

def run_mds():
    # Median Breakout
    median = market_index.rolling(30).median()
    std = market_index.rolling(30).std()
    upper = median + (1.0 * std)
    
    equity = [1.0]
    winners = ["CASH"]
    start_idx = 50
    
    for i in range(1, len(aligned)):
        if i < start_idx:
            equity.append(1.0)
            winners.append("WARMUP")
            continue
            
        # Signal: Breakout
        if market_index.iloc[i] > upper.iloc[i]:
            # Pick Highest Momentum
            moms = {}
            for a in ['BTC', 'ETH', 'SOL']:
                if not pd.isna(aligned[a].iloc[i]) and not pd.isna(aligned[a].iloc[i-10]):
                    moms[a] = (aligned[a].iloc[i] - aligned[a].iloc[i-10]) / aligned[a].iloc[i-10]
            target = max(moms, key=moms.get) if moms else "BTC"
        else:
            target = "CASH"
            
        winners.append(target)
        
        # Eq
        prev = winners[i-1]
        if prev != "CASH" and prev != "WARMUP":
            try:
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
            except: ret = 0.0
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# FINAL EXECUTION
# ==========================================
mrs_eq, mrs_sigs = run_mrs()
mds_eq, mds_sigs = run_mds()

# Switch Ratio
ratio = mds_eq / mrs_eq
ema_s = ratio.ewm(span=EMA_SHORT).mean()
ema_l = ratio.ewm(span=EMA_LONG).mean()

eq = [1.0]
st_log = ["CASH"]
btc_eq = [1.0]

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
        
    # 3. Calculate
    if target != "CASH" and target != "WARMUP":
        try:
            ret = (aligned[target].iloc[i] - aligned[target].iloc[i-1]) / aligned[target].iloc[i-1]
            if pd.isna(ret): ret = 0.0
        except: ret = 0.0
        
        eq.append(eq[-1] * (1 + ret))
        st_log.append(f"{target} ({sys_tag})")
    else:
        eq.append(eq[-1])
        st_log.append(f"CASH ({sys_tag})")
        
    # BTC Hodl
    try:
        bret = (aligned['BTC'].iloc[i] - aligned['BTC'].iloc[i-1]) / aligned['BTC'].iloc[i-1]
        if pd.isna(bret): bret = 0.0
    except: bret = 0.0
    btc_eq.append(btc_eq[-1] * (1 + bret))

# Save simple CSV
print("--- Saving ---")
df_out = pd.DataFrame({
    "Date": aligned.index,
    "System_Equity": eq,
    "State": st_log,
    "BTC_Equity": btc_eq
})
df_out.set_index("Date", inplace=True)
df_out.to_csv(CSV_FILENAME)
print("Done.")