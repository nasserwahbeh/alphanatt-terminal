import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import warnings
import os

warnings.filterwarnings("ignore")

# ==========================================
# 1. GLOBAL CONFIGURATION (PASTE RESULTS HERE)
# ==========================================
CSV_FILENAME = "tpas_results.csv"
START_DATE = "2019-06-01"
TRADING_START = "2020-01-01"

# --- PASTE OPTIMIZED PARAMS HERE ---
MRS_RSI_LEN = 86
MRS_RSI_EMA = 5

MDS_DEMA_LEN = 3
MDS_MEDIAN_LEN = 84
MDS_ATR_LEN = 8
MDS_ATR_MULT = 0.3
MDS_STD_LEN = 35

SWITCH_EMA_S = 3
SWITCH_EMA_L = 15

# -----------------------------------

ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

# ==========================================
# 2. DATA ENGINE
# ==========================================
print("--- 1. Downloading Data ---")
data = {}
for name, ticker in ASSETS.items():
    try:
        df = yf.download(ticker, start=START_DATE, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df = df.xs(ticker, axis=1, level=1)
        data[name] = df
    except: pass

# Align
aligned = pd.DataFrame({k: v['Close'] for k, v in data.items()}).ffill().dropna()
highs = pd.DataFrame({k: v['High'] for k, v in data.items()}).ffill().dropna()
lows = pd.DataFrame({k: v['Low'] for k, v in data.items()}).ffill().dropna()

market_index = aligned.mean(axis=1)
market_high = highs.mean(axis=1)
market_low = lows.mean(axis=1)

# ==========================================
# 3. EXACT LOGIC (MATCHING OPTIMIZER)
# ==========================================

def run_mrs():
    # Regime: Supertrend (105, 5) - Matches Pine & Optimizer
    super_t = ta.supertrend(market_high, market_low, market_index, length=105, multiplier=5)
    direction = super_t.iloc[:, 1] # 1 = Up
    
    # RSI Scores
    eth_btc = aligned['ETH'] / aligned['BTC']
    rsi_eb = ta.ema(ta.rsi(eth_btc, length=MRS_RSI_LEN), length=MRS_RSI_EMA)
    
    sol_btc = aligned['SOL'] / aligned['BTC']
    rsi_sb = ta.ema(ta.rsi(sol_btc, length=MRS_RSI_LEN), length=MRS_RSI_EMA)
    
    sol_eth = aligned['SOL'] / aligned['ETH']
    rsi_se = ta.ema(ta.rsi(sol_eth, length=MRS_RSI_LEN), length=MRS_RSI_EMA)
    
    s_btc = np.where(rsi_eb < 50, 1, 0) + np.where(rsi_sb < 50, 1, 0)
    s_eth = np.where(rsi_eb > 50, 1, 0) + np.where(rsi_se < 50, 1, 0)
    s_sol = np.where(rsi_sb > 50, 1, 0) + np.where(rsi_se > 50, 1, 0)
    
    equity = [1.0]
    winners = ["CASH"]
    start_idx = 200
    
    for i in range(1, len(aligned)):
        if i < start_idx:
            equity.append(1.0)
            winners.append("WARMUP")
            continue
            
        if direction.iloc[i] > 0:
            if s_sol[i] >= s_eth[i] and s_sol[i] >= s_btc[i]: w = "SOL"
            elif s_eth[i] >= s_btc[i]: w = "ETH"
            else: w = "BTC"
        else:
            w = "CASH"
            
        winners.append(w)
        
        # Eq
        prev = winners[i-1]
        if prev != "CASH" and prev != "WARMUP":
            try:
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
                equity.append(equity[-1] * (1 + ret))
            except: equity.append(equity[-1])
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

def run_mds():
    # Median Logic
    dema = ta.dema(market_index, length=MDS_DEMA_LEN)
    median = dema.rolling(MDS_MEDIAN_LEN).median()
    
    atr = ta.atr(market_high, market_low, market_index, length=MDS_ATR_LEN) * MDS_ATR_MULT
    upper = median + atr
    lower = median - atr
    
    std = median.rolling(MDS_STD_LEN).std()
    sd_upper = median + std
    
    # Signal: (L) & (~S)
    L = (market_index > lower) & (market_index < sd_upper)
    S = (market_index < upper)
    signal = L & (~S)
    
    equity = [1.0]
    winners = ["CASH"]
    start_idx = MDS_MEDIAN_LEN + 50
    
    # Re-calc RSI scores for momentum sort (Consistency)
    eth_btc = aligned['ETH'] / aligned['BTC']
    rsi_eb = ta.ema(ta.rsi(eth_btc, length=MRS_RSI_LEN), length=MRS_RSI_EMA)
    sol_btc = aligned['SOL'] / aligned['BTC']
    rsi_sb = ta.ema(ta.rsi(sol_btc, length=MRS_RSI_LEN), length=MRS_RSI_EMA)
    sol_eth = aligned['SOL'] / aligned['ETH']
    rsi_se = ta.ema(ta.rsi(sol_eth, length=MRS_RSI_LEN), length=MRS_RSI_EMA)
    
    s_btc = np.where(rsi_eb < 50, 1, 0) + np.where(rsi_sb < 50, 1, 0)
    s_eth = np.where(rsi_eb > 50, 1, 0) + np.where(rsi_se < 50, 1, 0)
    s_sol = np.where(rsi_sb > 50, 1, 0) + np.where(rsi_se > 50, 1, 0)
    
    for i in range(1, len(aligned)):
        if i < start_idx:
            equity.append(1.0)
            winners.append("WARMUP")
            continue
            
        if signal.iloc[i]:
            if s_sol[i] >= s_eth[i] and s_sol[i] >= s_btc[i]: w = "SOL"
            elif s_eth[i] >= s_btc[i]: w = "ETH"
            else: w = "BTC"
        else:
            w = "CASH"
            
        winners.append(w)
        
        prev = winners[i-1]
        if prev != "CASH" and prev != "WARMUP":
            try:
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
                equity.append(equity[-1] * (1 + ret))
            except: equity.append(equity[-1])
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# 4. EXECUTION & SAVE
# ==========================================
print("--- 2. Running Systems ---")
mrs_eq, mrs_sigs = run_mrs()
mds_eq, mds_sigs = run_mds()

print("--- 3. Combining ---")
ratio = mds_eq / mrs_eq
ratio = ratio.fillna(1.0)

ema_s = ta.hma(ratio, length=SWITCH_EMA_S)
ema_l = ta.hma(ratio, length=SWITCH_EMA_L)

eq = [1.0]
st_log = ["CASH"]
btc_eq = [1.0]

for i in range(1, len(aligned)):
    use_mds = False
    if not pd.isna(ema_s.iloc[i]) and not pd.isna(ema_l.iloc[i]):
        use_mds = ema_s.iloc[i] > ema_l.iloc[i]
    
    if use_mds:
        target = mds_sigs[i-1]
        sys_tag = "MDS"
    else:
        target = mrs_sigs[i-1]
        sys_tag = "MRS"
        
    # Calc Return
    if target != "CASH" and target != "WARMUP":
        try:
            ret = (aligned[target].iloc[i] - aligned[target].iloc[i-1]) / aligned[target].iloc[i-1]
            eq.append(eq[-1] * (1 + ret))
            st_log.append(f"{target} ({sys_tag})")
        except: 
            eq.append(eq[-1])
            st_log.append(f"CASH ({sys_tag})")
    else:
        eq.append(eq[-1])
        st_log.append(f"CASH ({sys_tag})")
        
    # BTC
    try:
        b_ret = (aligned['BTC'].iloc[i] - aligned['BTC'].iloc[i-1]) / aligned['BTC'].iloc[i-1]
        btc_eq.append(btc_eq[-1] * (1 + b_ret))
    except: btc_eq.append(btc_eq[-1])

# Validation
eq_s = pd.Series(eq, index=aligned.index)
view = eq_s[eq_s.index >= TRADING_START]
rets = view.pct_change().dropna()
if rets.std() > 0:
    sharpe = (rets.mean() / rets.std()) * np.sqrt(365)
    print(f"✅ VERIFICATION SHARPE: {sharpe:.4f}")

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