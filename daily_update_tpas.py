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
START_DATE = "2020-01-01"

# --- INPUTS FROM PINE SCRIPT ---
DEFENSIVE_MODE = False # Toggle this to True for defensive inputs

# Logic Settings
EMA_SHORT = 8 if DEFENSIVE_MODE else 5
EMA_LONG = 50 if DEFENSIVE_MODE else 25
RSI_LEN = 75
RSI_EMA = 2

ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

# ==========================================
# DATA ENGINE
# ==========================================
print("--- 1. Downloading TPAS Data ---")
data = {}
for name, ticker in ASSETS.items():
    try:
        df = yf.download(ticker, start=START_DATE, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df = df.xs(ticker, axis=1, level=1)
        data[name] = df
    except: pass

# Align Data
aligned = pd.DataFrame({k: v['Close'] for k, v in data.items()}).ffill().dropna()
highs = pd.DataFrame({k: v['High'] for k, v in data.items()}).ffill().dropna()
lows = pd.DataFrame({k: v['Low'] for k, v in data.items()}).ffill().dropna()

# Market Proxy (Total Cap Estimate)
market_index = aligned.mean(axis=1)
market_high = highs.mean(axis=1)
market_low = lows.mean(axis=1)

# ==========================================
# MRS ENGINE (Mean Reversion System)
# ==========================================
def run_mrs():
    print("   > Running MRS Logic...")
    # 1. Regime Filter (Supertrend Proxy for ADAPT_2)
    # Using standard Supertrend (105, 5) as defined in inputs
    super_t = ta.supertrend(market_high, market_low, market_index, length=105, multiplier=5)
    # If Close > Supertrend, Trend = 1
    direction = super_t.iloc[:, 1] # 1 = Up, -1 = Down
    
    # 2. RSI Asset Scoring
    # ETH/BTC
    eth_btc = aligned['ETH'] / aligned['BTC']
    rsi_eb = ta.rsi(eth_btc, length=RSI_LEN)
    ema_eb = ta.ema(rsi_eb, length=RSI_EMA)
    
    # SOL/BTC
    sol_btc = aligned['SOL'] / aligned['BTC']
    rsi_sb = ta.rsi(sol_btc, length=RSI_LEN)
    ema_sb = ta.ema(rsi_sb, length=RSI_EMA)
    
    # SOL/ETH
    sol_eth = aligned['SOL'] / aligned['ETH']
    rsi_se = ta.rsi(sol_eth, length=RSI_LEN)
    ema_se = ta.ema(rsi_se, length=RSI_EMA)
    
    # Scoring Accumulator
    score_btc = np.zeros(len(aligned))
    score_eth = np.zeros(len(aligned))
    score_sol = np.zeros(len(aligned))
    
    # Logic Translation
    # BTC gets points if pairs are weak
    score_btc += np.where(ema_eb < 50, 1, 0)
    score_btc += np.where(ema_sb < 50, 1, 0)
    
    # ETH gets points if strong vs BTC, weak vs SOL
    score_eth += np.where(ema_eb > 50, 1, 0)
    score_eth += np.where(ema_se < 50, 1, 0)
    
    # SOL gets points if strong vs both
    score_sol += np.where(ema_sb > 50, 1, 0)
    score_sol += np.where(ema_se > 50, 1, 0)
    
    # 3. Simulation Loop
    equity = [1.0]
    winners = ["CASH"]
    
    for i in range(1, len(aligned)):
        is_bullish = direction.iloc[i] > 0
        
        # Determine Winner based on Rank
        s_b, s_e, s_s = score_btc[i], score_eth[i], score_sol[i]
        
        if is_bullish:
            if s_sol >= s_e and s_sol >= s_b: choice = "SOL"
            elif s_e >= s_b: choice = "ETH"
            else: choice = "BTC"
        else:
            choice = "CASH"
            
        winners.append(choice)
        
        # Equity Calculation
        prev_choice = winners[i-1]
        if prev_choice != "CASH":
            ret = (aligned[prev_choice].iloc[i] - aligned[prev_choice].iloc[i-1]) / aligned[prev_choice].iloc[i-1]
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# MDS ENGINE (Median Deviation System)
# ==========================================
def run_mds():
    print("   > Running MDS Logic...")
    # 1. Indicators
    dema = ta.dema(market_index, length=5)
    median = dema.rolling(65).median()
    atr = ta.atr(market_high, market_low, market_index, length=12) * 0.6
    
    upper = median + atr
    lower = median - atr
    
    std = median.rolling(23).std()
    sd_upper = median + std
    
    # 2. Signal Logic (Breakout from Median)
    # Long = Price > Lower ATR AND Price < Upper StdDev
    # Short = Price < Upper ATR
    long_cond = (market_index > lower) & (market_index < sd_upper)
    short_cond = (market_index < upper)
    
    is_long = long_cond & (~short_cond)
    
    # 3. Asset Selection (Relative Momentum)
    eth_btc = aligned['ETH'] / aligned['BTC']
    sol_btc = aligned['SOL'] / aligned['BTC']
    
    equity = [1.0]
    winners = ["CASH"]
    
    for i in range(1, len(aligned)):
        if is_long.iloc[i]:
            # Pick strongest momentum
            s_btc = 0
            s_eth = 1 if eth_btc.iloc[i] > eth_btc.iloc[i-1] else 0
            s_sol = 2 if sol_btc.iloc[i] > sol_btc.iloc[i-1] else 0
            
            if s_sol >= s_eth: choice = "SOL"
            elif s_eth > 0: choice = "ETH"
            else: choice = "BTC"
        else:
            choice = "CASH"
            
        winners.append(choice)
        
        # Equity
        prev_choice = winners[i-1]
        if prev_choice != "CASH":
            ret = (aligned[prev_choice].iloc[i] - aligned[prev_choice].iloc[i-1]) / aligned[prev_choice].iloc[i-1]
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# MAIN EXECUTION (The Ratio Switch)
# ==========================================
mrs_eq, mrs_sigs = run_mrs()
mds_eq, mds_sigs = run_mds()

print("--- 2. Calculating Adaptive Ratio ---")
# Ratio Logic
ratio = mds_eq / mrs_eq
# Use Hull MA as per code (ta.hma)
ema_s = ta.hma(ratio, length=EMA_SHORT)
ema_l = ta.hma(ratio, length=EMA_LONG)

# Combined Simulation
final_equity = [1.0]
final_state = ["CASH"]
btc_hodl = [1.0]

for i in range(1, len(aligned)):
    # Check Switch
    if pd.isna(ema_s.iloc[i]) or pd.isna(ema_l.iloc[i]):
        use_mds = False # Default to MRS early on
    else:
        use_mds = ema_s.iloc[i] > ema_l.iloc[i]
    
    # Select Winner
    if use_mds:
        target = mds_sigs[i-1] # Use yesterday's signal for today's return
        sys_tag = "MDS"
    else:
        target = mrs_sigs[i-1]
        sys_tag = "MRS"
        
    # Calculate Return
    if target != "CASH":
        ret = (aligned[target].iloc[i] - aligned[target].iloc[i-1]) / aligned[target].iloc[i-1]
        final_equity.append(final_equity[-1] * (1 + ret))
        final_state.append(f"{target} ({sys_tag})")
    else:
        final_equity.append(final_equity[-1])
        final_state.append(f"CASH ({sys_tag})")
        
    # BTC Benchmark
    b_ret = (aligned['BTC'].iloc[i] - aligned['BTC'].iloc[i-1]) / aligned['BTC'].iloc[i-1]
    btc_hodl.append(btc_hodl[-1] * (1 + b_ret))

# Save
print("--- 3. Saving Results ---")
df_out = pd.DataFrame({
    "Date": aligned.index,
    "System_Equity": final_equity,
    "BTC_Equity": btc_hodl,
    "State": final_state
})
df_out.set_index("Date", inplace=True)
df_out.to_csv(CSV_FILENAME)
print(f"Saved {CSV_FILENAME} successfully.")