import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import warnings
import os

warnings.filterwarnings("ignore")

# ==========================================
# CONFIGURATION & OPTIMIZED PARAMS
# ==========================================
CSV_FILENAME = "tpas_results.csv"
START_DATE = "2019-06-01" # Warmup buffer

# --- OPTIMIZED SETTINGS (Best Sharpe) ---
# MRS
RSI_LEN = 85
RSI_EMA = 2

# MDS
DEMA_LEN = 10
MEDIAN_LEN = 77
ATR_LEN = 8
ATR_MULT = 0.4
SD_LEN = 35

# SWITCH
EMA_SHORT = 3
EMA_LONG = 20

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

# Forward fill to handle weekends/holidays, but keep NaNs for assets not yet launched
aligned = pd.DataFrame(data).ffill()
market_index = aligned.mean(axis=1, skipna=True)

# ==========================================
# 2. SYSTEM LOGIC
# ==========================================

def run_mrs():
    # Regime: BTC > 200 SMA
    # Note: aligned['BTC'] is safe because BTC existed in 2019
    btc_trend = ta.sma(aligned['BTC'], length=200)
    is_bullish = aligned['BTC'] > btc_trend
    
    # RSI (Safe calculation even with NaNs)
    rsi_btc = ta.rsi(aligned['BTC'], length=RSI_LEN)
    rsi_eth = ta.rsi(aligned['ETH'], length=RSI_LEN)
    rsi_sol = ta.rsi(aligned['SOL'], length=RSI_LEN)
    
    # Smooth RSI
    ema_r_btc = ta.ema(rsi_btc, length=RSI_EMA)
    ema_r_eth = ta.ema(rsi_eth, length=RSI_EMA)
    ema_r_sol = ta.ema(rsi_sol, length=RSI_EMA)
    
    equity = [1.0]
    winners = ["CASH"]
    start_idx = 200 # Allow for 200 SMA warmup
    
    for i in range(1, len(aligned)):
        if i < start_idx:
            equity.append(1.0)
            winners.append("WARMUP")
            continue
            
        if not is_bullish.iloc[i]:
            target = "CASH"
        else:
            # Pick lowest RSI (Mean Reversion) among valid assets
            cands = {}
            
            # Only consider assets that have valid data TODAY
            if not pd.isna(aligned['BTC'].iloc[i]) and not pd.isna(ema_r_btc.iloc[i]): 
                cands['BTC'] = ema_r_btc.iloc[i]
                
            if not pd.isna(aligned['ETH'].iloc[i]) and not pd.isna(ema_r_eth.iloc[i]): 
                cands['ETH'] = ema_r_eth.iloc[i]
                
            if not pd.isna(aligned['SOL'].iloc[i]) and not pd.isna(ema_r_sol.iloc[i]): 
                cands['SOL'] = ema_r_sol.iloc[i]
            
            if cands:
                # Lowest RSI wins
                target = min(cands, key=cands.get) 
            else:
                target = "BTC" # Fallback

        winners.append(target)
        
        # Calc Equity
        prev = winners[i-1]
        if prev != "CASH" and prev != "WARMUP":
            try:
                # Calculate return, handle if asset just launched (prev price might be NaN)
                curr_p = aligned[prev].iloc[i]
                prev_p = aligned[prev].iloc[i-1]
                
                if pd.isna(prev_p) or pd.isna(curr_p):
                    ret = 0.0
                else:
                    ret = (curr_p - prev_p) / prev_p
                    
                equity.append(equity[-1] * (1 + ret))
            except: 
                equity.append(equity[-1])
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

def run_mds():
    # Median Breakout Logic
    dema = ta.dema(market_index, length=DEMA_LEN)
    median = dema.rolling(MEDIAN_LEN).median()
    
    # Volatility Bands
    # Use High/Low proxies if available, else close
    atr = ta.atr(aligned['BTC'], aligned['BTC'], aligned['BTC'], length=ATR_LEN) * ATR_MULT
    
    upper = median + atr
    
    equity = [1.0]
    winners = ["CASH"]
    start_idx = MEDIAN_LEN + 50
    
    for i in range(1, len(aligned)):
        if i < start_idx:
            equity.append(1.0)
            winners.append("WARMUP")
            continue
            
        # Signal: Breakout (Price > Upper Band)
        curr_val = market_index.iloc[i]
        threshold = upper.iloc[i]
        
        if pd.isna(curr_val) or pd.isna(threshold):
            target = "CASH"
        elif curr_val > threshold:
            # Breakout! Pick Highest Momentum (ROC)
            moms = {}
            for a in ['BTC', 'ETH', 'SOL']:
                if not pd.isna(aligned[a].iloc[i]) and not pd.isna(aligned[a].iloc[i-10]):
                    roc = (aligned[a].iloc[i] - aligned[a].iloc[i-10]) / aligned[a].iloc[i-10]
                    moms[a] = roc
            
            if moms:
                target = max(moms, key=moms.get)
            else:
                target = "BTC"
        else:
            target = "CASH"
            
        winners.append(target)
        
        # Eq
        prev = winners[i-1]
        if prev != "CASH" and prev != "WARMUP":
            try:
                curr_p = aligned[prev].iloc[i]
                prev_p = aligned[prev].iloc[i-1]
                if pd.isna(prev_p) or pd.isna(curr_p): ret = 0.0
                else: ret = (curr_p - prev_p) / prev_p
            except: ret = 0.0
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# FINAL EXECUTION
# ==========================================
print("--- 2. Running Systems ---")
mrs_eq, mrs_sigs = run_mrs()
mds_eq, mds_sigs = run_mds()

# Switch Ratio
print("--- 3. Combining ---")
ratio = mds_eq / mrs_eq
ema_s = ta.hma(ratio, length=EMA_SHORT)
ema_l = ta.hma(ratio, length=EMA_LONG)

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
        
    # 3. Calculate Return
    if target != "CASH" and target != "WARMUP":
        try:
            curr_p = aligned[target].iloc[i]
            prev_p = aligned[target].iloc[i-1]
            
            if pd.isna(curr_p) or pd.isna(prev_p):
                ret = 0.0
            else:
                ret = (curr_p - prev_p) / prev_p
        except: ret = 0.0
        
        eq.append(eq[-1] * (1 + ret))
        st_log.append(f"{target} ({sys_tag})")
    else:
        eq.append(eq[-1])
        st_log.append(f"CASH ({sys_tag})")
        
    # BTC Hodl Benchmark
    try:
        b_ret = (aligned['BTC'].iloc[i] - aligned['BTC'].iloc[i-1]) / aligned['BTC'].iloc[i-1]
        if pd.isna(b_ret): b_ret = 0.0
    except: b_ret = 0.0
    btc_eq.append(btc_eq[-1] * (1 + b_ret))

# Save simple CSV
print("--- 4. Saving ---")
df_out = pd.DataFrame({
    "Date": aligned.index,
    "System_Equity": eq,
    "State": st_log,
    "BTC_Equity": btc_eq
})
df_out.set_index("Date", inplace=True)
df_out.to_csv(CSV_FILENAME)
print(f"Saved to {CSV_FILENAME}")