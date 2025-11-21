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

aligned = pd.DataFrame({k: v['Close'] for k, v in data.items()}).ffill().dropna()
highs = pd.DataFrame({k: v['High'] for k, v in data.items()}).ffill().dropna()
lows = pd.DataFrame({k: v['Low'] for k, v in data.items()}).ffill().dropna()

market_index = aligned.mean(axis=1)
market_high = highs.mean(axis=1)
market_low = lows.mean(axis=1)

# ==========================================
# SYSTEM LOGIC (MRS & MDS)
# ==========================================
def run_mrs():
    # 1. Regime
    super_t = ta.supertrend(market_high, market_low, market_index, length=105, multiplier=5)
    direction = super_t.iloc[:, 1]
    
    # 2. Scoring
    eth_btc = aligned['ETH'] / aligned['BTC']
    rsi_eb = ta.rsi(eth_btc, length=75)
    ema_eb = ta.ema(rsi_eb, length=2)
    
    sol_btc = aligned['SOL'] / aligned['BTC']
    rsi_sb = ta.rsi(sol_btc, length=75)
    ema_sb = ta.ema(rsi_sb, length=2)
    
    sol_eth = aligned['SOL'] / aligned['ETH']
    rsi_se = ta.rsi(sol_eth, length=75)
    ema_se = ta.ema(rsi_se, length=2)
    
    score_btc = np.zeros(len(aligned))
    score_eth = np.zeros(len(aligned))
    score_sol = np.zeros(len(aligned))
    
    score_btc += np.where(ema_eb < 50, 1, 0)
    score_btc += np.where(ema_sb < 50, 1, 0)
    
    score_eth += np.where(ema_eb > 50, 1, 0)
    score_eth += np.where(ema_se < 50, 1, 0)
    
    score_sol += np.where(ema_sb > 50, 1, 0)
    score_sol += np.where(ema_se > 50, 1, 0)
    
    equity = [1.0]
    winners = ["CASH"]
    
    for i in range(1, len(aligned)):
        is_bullish = direction.iloc[i] > 0
        s_b, s_e, s_s = score_btc[i], score_eth[i], score_sol[i]
        
        if is_bullish:
            if s_s >= s_e and s_s >= s_b: choice = "SOL"
            elif s_e >= s_b: choice = "ETH"
            else: choice = "BTC"
        else:
            choice = "CASH"
            
        winners.append(choice)
        
        # Calc Equity
        prev = winners[i-1]
        if prev != "CASH":
            ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

def run_mds():
    dema = ta.dema(market_index, length=5)
    median = dema.rolling(65).median()
    atr = ta.atr(market_high, market_low, market_index, length=12) * 0.6
    upper, lower = median + atr, median - atr
    std = median.rolling(23).std()
    sd_upper = median + std
    
    long_cond = (market_index > lower) & (market_index < sd_upper)
    short_cond = (market_index < upper)
    is_long = long_cond & (~short_cond)
    
    eth_btc = aligned['ETH'] / aligned['BTC']
    sol_btc = aligned['SOL'] / aligned['BTC']
    
    equity = [1.0]
    winners = ["CASH"]
    
    for i in range(1, len(aligned)):
        if is_long.iloc[i]:
            s_eth = 1 if eth_btc.iloc[i] > eth_btc.iloc[i-1] else 0
            s_sol = 2 if sol_btc.iloc[i] > sol_btc.iloc[i-1] else 0
            
            if s_sol >= s_eth: choice = "SOL"
            elif s_eth > 0: choice = "ETH"
            else: choice = "BTC"
        else:
            choice = "CASH"
        
        winners.append(choice)
        
        prev = winners[i-1]
        if prev != "CASH":
            ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
            equity.append(equity[-1] * (1 + ret))
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# DUAL SIMULATION (Aggressive vs Defensive)
# ==========================================
print("--- 2. Running Systems ---")
mrs_eq, mrs_sigs = run_mrs()
mds_eq, mds_sigs = run_mds()

# Calculate Ratio for Switching
ratio = mds_eq / mrs_eq

def run_final_sim(defensive_mode):
    ema_s_len = 8 if defensive_mode else 5
    ema_l_len = 50 if defensive_mode else 25
    
    ema_s = ta.hma(ratio, length=ema_s_len)
    ema_l = ta.hma(ratio, length=ema_l_len)
    
    equity = [1.0]
    state = ["CASH"]
    
    for i in range(1, len(aligned)):
        # 1. Switch Logic
        use_mds = False
        if not pd.isna(ema_s.iloc[i]) and not pd.isna(ema_l.iloc[i]):
            use_mds = ema_s.iloc[i] > ema_l.iloc[i]
            
        # 2. Get Potential Winners
        mds_choice = mds_sigs[i-1]
        mrs_choice = mrs_sigs[i-1]
        
        target = "CASH"
        sys_tag = "NEUTRAL"
        
        # 3. Filter Logic (Defensive vs Aggressive)
        if defensive_mode:
            # Defensive: Needs CONFLUENCE. 
            # Switch says MDS? MDS must be valid AND MRS must be valid (not cash).
            # This mimics the "inPosition" logic from Pine: (final > 0) AND (mds > 0) AND (mrs > 0)
            if use_mds:
                if mds_choice != "CASH" and mrs_choice != "CASH":
                    target = mds_choice
                    sys_tag = "MDS (Def)"
            else:
                if mds_choice != "CASH" and mrs_choice != "CASH":
                    target = mrs_choice
                    sys_tag = "MRS (Def)"
        else:
            # Aggressive: Just follow the switch
            if use_mds:
                target = mds_choice
                sys_tag = "MDS"
            else:
                target = mrs_choice
                sys_tag = "MRS"
        
        # 4. Return
        if target != "CASH":
            ret = (aligned[target].iloc[i] - aligned[target].iloc[i-1]) / aligned[target].iloc[i-1]
            equity.append(equity[-1] * (1 + ret))
            state.append(f"{target} ({sys_tag})")
        else:
            equity.append(equity[-1])
            state.append(f"CASH ({sys_tag})")
            
    return equity, state

print("--- 3. Simulating Modes ---")
eq_agg, state_agg = run_final_sim(defensive_mode=False)
eq_def, state_def = run_final_sim(defensive_mode=True)

# BTC Benchmark
btc_hodl = [1.0]
for i in range(1, len(aligned)):
    b_ret = (aligned['BTC'].iloc[i] - aligned['BTC'].iloc[i-1]) / aligned['BTC'].iloc[i-1]
    btc_hodl.append(btc_hodl[-1] * (1 + b_ret))

# --- SAVE ---
print("--- 4. Saving Combined Results ---")
df_out = pd.DataFrame({
    "Date": aligned.index,
    "System_Equity_Agg": eq_agg,
    "State_Agg": state_agg,
    "System_Equity_Def": eq_def,
    "State_Def": state_def,
    "BTC_Equity": btc_hodl
})
df_out.set_index("Date", inplace=True)
df_out.to_csv(CSV_FILENAME)
print("Done.")