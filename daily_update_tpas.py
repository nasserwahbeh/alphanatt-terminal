import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import warnings
import os

warnings.filterwarnings("ignore")

# ==========================================
# CONFIGURATION (STRICT MODE)
# ==========================================
CSV_FILENAME = "tpas_results.csv"
START_DATE = "2019-06-01" 
TRADING_START = "2020-01-01"

# --- OPTIMIZED PARAMETERS ---
MRS_RSI_LEN = 85
MRS_RSI_EMA = 2

MDS_DEMA_LEN = 10
MDS_MEDIAN_LEN = 77
MDS_ATR_LEN = 8
MDS_ATR_MULT = 0.4
MDS_STD_LEN = 35

SWITCH_EMA_S = 3
SWITCH_EMA_L = 20

# --- RESTRICTED ASSET UNIVERSE ---
# This dictionary forces the script to ONLY look at these 3 assets.
# It cannot physically trade ADA or Gold because they aren't here.
ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

# ==========================================
# 1. DATA ENGINE
# ==========================================
print("--- 1. Downloading TPAS Data (BTC/ETH/SOL Only) ---")
data = {}
for name, ticker in ASSETS.items():
    try:
        df = yf.download(ticker, start=START_DATE, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df = df.xs(ticker, axis=1, level=1)
        data[name] = df['Close']
    except: pass

# Align
aligned = pd.DataFrame(data).ffill()
# Create Market Index from ONLY these 3 assets
market_index = aligned.mean(axis=1, skipna=True)

# ==========================================
# 2. SYSTEM LOGIC
# ==========================================

def run_mrs():
    # Regime: BTC > 200 SMA
    btc_trend = ta.sma(aligned['BTC'], length=200)
    is_bullish = aligned['BTC'] > btc_trend
    
    # RSI Scores (Only for the 3 assets)
    rsi_btc = ta.rsi(aligned['BTC'], length=MRS_RSI_LEN)
    rsi_eth = ta.rsi(aligned['ETH'], length=MRS_RSI_LEN)
    rsi_sol = ta.rsi(aligned['SOL'], length=MRS_RSI_LEN)
    
    ema_r_btc = ta.ema(rsi_btc, length=MRS_RSI_EMA)
    ema_r_eth = ta.ema(rsi_eth, length=MRS_RSI_EMA)
    ema_r_sol = ta.ema(rsi_sol, length=MRS_RSI_EMA)
    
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
            # Pick Lowest RSI among BTC/ETH/SOL
            cands = {}
            if not pd.isna(aligned['BTC'].iloc[i]) and not pd.isna(ema_r_btc.iloc[i]): 
                cands['BTC'] = ema_r_btc.iloc[i]
            if not pd.isna(aligned['ETH'].iloc[i]) and not pd.isna(ema_r_eth.iloc[i]): 
                cands['ETH'] = ema_r_eth.iloc[i]
            if not pd.isna(aligned['SOL'].iloc[i]) and not pd.isna(ema_r_sol.iloc[i]): 
                cands['SOL'] = ema_r_sol.iloc[i]
            
            # If list is empty (e.g. data error), fallback to BTC
            target = min(cands, key=cands.get) if cands else "BTC"

        winners.append(target)
        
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
    # Median Breakout
    dema = ta.dema(market_index, length=MDS_DEMA_LEN)
    median = dema.rolling(MDS_MEDIAN_LEN).median()
    
    # Using BTC Volatility as proxy for band width to keep it stable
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
            
        curr_val = market_index.iloc[i]
        threshold = upper.iloc[i]
        
        if pd.isna(curr_val) or pd.isna(threshold):
            target = "CASH"
        elif curr_val > threshold:
            # Breakout! Pick Highest Momentum among BTC/ETH/SOL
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
                equity.append(equity[-1] * (1 + ret))
            except: equity.append(equity[-1])
        else:
            equity.append(equity[-1])
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# 3. EXECUTION & SAVE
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
    
    if i < 2: 
        target = "CASH"    
    if use_mds:
        target = mds_sigs[i-2]
        sys_tag = "MDS"
    else:
        target = mrs_sigs[i-2]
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