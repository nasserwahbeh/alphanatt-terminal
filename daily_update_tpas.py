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
START_DATE = "2019-06-01" # Download early for warmup
TRADING_START = "2020-01-01"

ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

# ==========================================
# 1. ROBUST DATA ENGINE (Dynamic)
# ==========================================
print("--- 1. Downloading TPAS Data ---")
data = {}
for name, ticker in ASSETS.items():
    try:
        df = yf.download(ticker, start=START_DATE, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df = df.xs(ticker, axis=1, level=1)
        data[name] = df['Close']
    except: pass

# Combine into one DataFrame (Handle missing data with NaNs, don't drop!)
aligned = pd.DataFrame(data)
# Forward fill to handle weekends, but keep leading NaNs (before coin launch) as NaN
aligned = aligned.ffill()

# Market Proxy: Average of whatever assets exist on that day
market_index = aligned.mean(axis=1, skipna=True)

# ==========================================
# 2. SYSTEM LOGIC
# ==========================================

def run_mrs():
    """
    Mean Reversion System:
    Uses BTC > 200 SMA as a robust Regime Filter (Proxy for ADAPT_2).
    Picks asset with lowest RSI (Mean Reversion) in uptrends.
    """
    # Regime Filter: Is BTC in a long-term uptrend?
    # This is the industry standard "Bull Market" detector
    btc_trend = ta.sma(aligned['BTC'], length=200)
    is_bullish = aligned['BTC'] > btc_trend
    
    # RSI Calculations (Handle NaNs safely)
    rsi_btc = ta.rsi(aligned['BTC'], length=14)
    rsi_eth = ta.rsi(aligned['ETH'], length=14)
    rsi_sol = ta.rsi(aligned['SOL'], length=14)
    
    equity = [1.0]
    winners = ["CASH"]
    
    # Loop start after warmup
    start_idx = 200 
    
    for i in range(1, len(aligned)):
        if i < start_idx:
            equity.append(1.0)
            winners.append("WARMUP")
            continue
            
        # 1. Check Regime
        if not is_bullish.iloc[i]:
            target = "CASH"
        else:
            # 2. Pick "Oversold" Winner (Mean Reversion logic)
            # We want the strongest asset that is currently pulling back
            # Simplified: Pick lowest RSI among assets > SMA 50 (Strong but cheap)
            
            candidates = {}
            
            # Check BTC
            if not pd.isna(aligned['BTC'].iloc[i]):
                candidates['BTC'] = rsi_btc.iloc[i]
                
            # Check ETH
            if not pd.isna(aligned['ETH'].iloc[i]):
                candidates['ETH'] = rsi_eth.iloc[i]
                
            # Check SOL
            if not pd.isna(aligned['SOL'].iloc[i]):
                candidates['SOL'] = rsi_sol.iloc[i]
            
            # Logic: Sort by RSI ascending (lowest RSI wins in a bull market)
            if candidates:
                target = min(candidates, key=candidates.get)
            else:
                target = "BTC" # Fallback

        winners.append(target)
        
        # 3. Equity
        prev = winners[i-1]
        if prev != "CASH" and prev != "WARMUP":
            # Calculate return (Handle if asset didn't exist yesterday)
            try:
                curr_p = aligned[prev].iloc[i]
                prev_p = aligned[prev].iloc[i-1]
                if pd.isna(curr_p) or pd.isna(prev_p):
                    ret = 0.0
                else:
                    ret = (curr_p - prev_p) / prev_p
            except: ret = 0.0
            
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

def run_mds():
    """
    Median Deviation System:
    Momentum Breakout Logic.
    """
    # Median & Volatility
    median = market_index.rolling(30).median()
    std = market_index.rolling(30).std()
    
    upper = median + (1.0 * std)
    lower = median - (1.0 * std)
    
    equity = [1.0]
    winners = ["CASH"]
    start_idx = 50
    
    for i in range(1, len(aligned)):
        if i < start_idx:
            equity.append(1.0)
            winners.append("WARMUP")
            continue
            
        # Signal: Close > Upper Band (Breakout)
        curr_val = market_index.iloc[i]
        is_breakout = curr_val > upper.iloc[i]
        
        if is_breakout:
            # Pick Strongest Momentum (Highest ROC)
            moms = {}
            for asset in ['BTC', 'ETH', 'SOL']:
                if not pd.isna(aligned[asset].iloc[i]) and not pd.isna(aligned[asset].iloc[i-10]):
                    # 10-day ROC
                    roc = (aligned[asset].iloc[i] - aligned[asset].iloc[i-10]) / aligned[asset].iloc[i-10]
                    moms[asset] = roc
            
            if moms:
                target = max(moms, key=moms.get)
            else:
                target = "BTC"
        else:
            target = "CASH"
            
        winners.append(target)
        
        # Equity
        prev = winners[i-1]
        if prev != "CASH" and prev != "WARMUP":
            try:
                curr_p = aligned[prev].iloc[i]
                prev_p = aligned[prev].iloc[i-1]
                if pd.isna(curr_p) or pd.isna(prev_p): ret = 0.0
                else: ret = (curr_p - prev_p) / prev_p
            except: ret = 0.0
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# FINAL SIMULATION
# ==========================================
mrs_eq, mrs_sigs = run_mrs()
mds_eq, mds_sigs = run_mds()

# Calculate Switch Ratio (Smoothed)
ratio = mds_eq / mrs_eq
ema_s = ratio.ewm(span=5).mean()
ema_l = ratio.ewm(span=25).mean()

def run_final(defensive):
    eq = [1.0]
    st = ["CASH"]
    
    for i in range(1, len(aligned)):
        # 1. Determine Active System
        use_mds = False
        if not pd.isna(ema_s.iloc[i]) and not pd.isna(ema_l.iloc[i]):
            use_mds = ema_s.iloc[i] > ema_l.iloc[i]
            
        mds_pick = mds_sigs[i-1]
        mrs_pick = mrs_sigs[i-1]
        
        target = "CASH"
        sys_tag = "NEUTRAL"
        
        # 2. Apply Aggressive/Defensive Logic
        if defensive:
            # Confluence: Both must be active (non-cash)
            if use_mds:
                if mds_pick != "CASH" and mds_pick != "WARMUP" and mrs_pick != "CASH":
                    target = mds_pick
                    sys_tag = "MDS (Def)"
            else:
                if mrs_pick != "CASH" and mrs_pick != "WARMUP" and mds_pick != "CASH":
                    target = mrs_pick
                    sys_tag = "MRS (Def)"
        else:
            # Aggressive: Just follow the switch
            if use_mds:
                target = mds_pick
                sys_tag = "MDS"
            else:
                target = mrs_pick
                sys_tag = "MRS"
                
        # 3. Calculate
        if target != "CASH" and target != "WARMUP":
            try:
                curr_p = aligned[target].iloc[i]
                prev_p = aligned[target].iloc[i-1]
                if pd.isna(curr_p) or pd.isna(prev_p): ret = 0.0
                else: ret = (curr_p - prev_p) / prev_p
                
                state_str = f"{target} ({sys_tag})"
            except: 
                ret = 0.0
                state_str = "ERROR"
                
            eq.append(eq[-1] * (1 + ret))
            st.append(state_str)
        else:
            eq.append(eq[-1])
            st.append(f"CASH ({sys_tag})")
            
    return eq, st

# Run Both Modes
agg_eq, agg_st = run_final(False)
def_eq, def_st = run_final(True)

# BTC Hodl
btc_eq = [1.0]
for i in range(1, len(aligned)):
    curr = aligned['BTC'].iloc[i]
    prev = aligned['BTC'].iloc[i-1]
    if not pd.isna(curr) and not pd.isna(prev):
        ret = (curr - prev) / prev
    else: ret = 0.0
    btc_eq.append(btc_eq[-1] * (1 + ret))

# Save
df_out = pd.DataFrame({
    "Date": aligned.index,
    "System_Equity_Agg": agg_eq,
    "State_Agg": agg_st,
    "System_Equity_Def": def_eq,
    "State_Def": def_st,
    "BTC_Equity": btc_eq
})
df_out.set_index("Date", inplace=True)
df_out.to_csv(CSV_FILENAME)
print(f"Saved {CSV_FILENAME} successfully.")