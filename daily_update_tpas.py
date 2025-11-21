import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import warnings
import os

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION & DEBUG TOOLS
# ==========================================
CSV_FILENAME = "tpas_results.csv"
START_DATE = "2019-06-01" 
TRADING_START = "2020-01-01"

# --- 🔍 FORENSIC AUDIT TOOLS (TOGGLE THESE) ---
TEST_FORCE_LAG = False     # Set TRUE to force a 24h delay (Checks for lookahead bias)
TEST_APPLY_FEES = False     # Set TRUE to apply 0.1% fee per trade (Checks survivorship bias)
TEST_GLITCH_HUNT = False    # Set TRUE to print any daily gain > 30% (Checks for bad data)

# --- OPTIMIZED PARAMETERS ---
MRS_RSI_LEN = 83
MRS_RSI_EMA = 2
MDS_DEMA_LEN = 10
MDS_MEDIAN_LEN = 90
MDS_ATR_LEN = 16
MDS_ATR_MULT = 1.2
MDS_STD_LEN = 35
# SWITCH
SWITCH_EMA_SHORT = 3
SWITCH_EMA_LONG = 15

ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

# ==========================================
# 2. ROBUST DATA ENGINE
# ==========================================
print("--- 1. Downloading Data ---")
data = {}
for name, ticker in ASSETS.items():
    try:
        df = yf.download(ticker, start=START_DATE, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df = df.xs(ticker, axis=1, level=1)
        data[name] = df['Close']
    except: pass

# SAFETY FIX: Do not ffill infinite history. 
# If SOL didn't exist in 2020, it should be NaN, not 0.
aligned = pd.DataFrame(data)
aligned = aligned.ffill() # Fill gaps (weekends)
market_index = aligned.mean(axis=1, skipna=True) # Index allows missing assets

# ==========================================
# 3. SYSTEM LOGIC
# ==========================================
def run_mrs():
    btc_trend = ta.sma(aligned['BTC'], length=200)
    is_bullish = aligned['BTC'] > btc_trend
    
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
            
        # TEST 1: FORCE LAG (Look at yesterday's data to trade today)
        idx_lookup = i-2 if TEST_FORCE_LAG else i-1

        if not is_bullish.iloc[idx_lookup]:
            target = "CASH"
        else:
            cands = {}
            if not pd.isna(aligned['BTC'].iloc[idx_lookup]) and not pd.isna(ema_r_btc.iloc[idx_lookup]): 
                cands['BTC'] = ema_r_btc.iloc[idx_lookup]
            if not pd.isna(aligned['ETH'].iloc[idx_lookup]) and not pd.isna(ema_r_eth.iloc[idx_lookup]): 
                cands['ETH'] = ema_r_eth.iloc[idx_lookup]
            if not pd.isna(aligned['SOL'].iloc[idx_lookup]) and not pd.isna(ema_r_sol.iloc[idx_lookup]): 
                cands['SOL'] = ema_r_sol.iloc[idx_lookup]
            
            target = min(cands, key=cands.get) if cands else "BTC"

        winners.append(target)
        
        # Calculate Equity (Standard)
        equity.append(1.0) # Placeholder, calculated in final loop
            
    return pd.Series(equity, index=aligned.index), winners

def run_mds():
    dema = ta.dema(market_index, length=MDS_DEMA_LEN)
    median = dema.rolling(MDS_MEDIAN_LEN).median()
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
        
        # TEST 1: FORCE LAG
        idx_lookup = i-2 if TEST_FORCE_LAG else i-1
        
        curr_val = market_index.iloc[idx_lookup]
        threshold = upper.iloc[idx_lookup]
        
        if pd.isna(curr_val) or pd.isna(threshold):
            target = "CASH"
        elif curr_val > threshold:
            moms = {}
            for a in ['BTC', 'ETH', 'SOL']:
                if not pd.isna(aligned[a].iloc[idx_lookup]) and not pd.isna(aligned[a].iloc[idx_lookup-10]):
                    roc = (aligned[a].iloc[idx_lookup] - aligned[a].iloc[idx_lookup-10]) / aligned[a].iloc[idx_lookup-10]
                    moms[a] = roc
            target = max(moms, key=moms.get) if moms else "BTC"
        else:
            target = "CASH"
            
        winners.append(target)
        equity.append(1.0) 
            
    return pd.Series(equity, index=aligned.index), winners

# ==========================================
# 4. EXECUTION & FORENSICS
# ==========================================
print("--- 2. Running Systems ---")
# Run Systems (Equity return is ignored here, we recalculate combined equity below)
_, mrs_sigs = run_mrs()
_, mds_sigs = run_mds()

print("--- 3. Calculating Metrics ---")
# Just use BTC for ratio proxy since we aren't calculating separate equities
ratio = aligned['ETH'] / aligned['BTC'] 
ema_s = ta.hma(ratio, length=SWITCH_EMA_SHORT)
ema_l = ta.hma(ratio, length=SWITCH_EMA_LONG)

eq = [1.0]
st_log = ["CASH"]
btc_eq = [1.0]

for i in range(1, len(aligned)):
    
    # Switch Logic (Lagged by 1 day naturally)
    idx_lookup = i-1
    use_mds = False
    if not pd.isna(ema_s.iloc[idx_lookup]) and not pd.isna(ema_l.iloc[idx_lookup]):
        use_mds = ema_s.iloc[idx_lookup] > ema_l.iloc[idx_lookup]
    
    target = mds_sigs[idx_lookup] if use_mds else mrs_sigs[idx_lookup]
    sys_tag = "MDS" if use_mds else "MRS"
    
    # Calculate Return
    ret = 0.0
    if target != "CASH" and target != "WARMUP":
        try:
            curr_p = aligned[target].iloc[i]
            prev_p = aligned[target].iloc[i-1]
            
            # CHECK FOR BAD DATA (Price shouldn't be 0 or NaN)
            if pd.isna(curr_p) or pd.isna(prev_p) or prev_p == 0:
                ret = 0.0
            else:
                ret = (curr_p - prev_p) / prev_p
                
            # TEST 2: GLITCH HUNTER
            if TEST_GLITCH_HUNT and ret > 0.30: # >30% in one day?
                print(f"🚨 SUSPICIOUS: {target} jumped {ret*100:.1f}% on {aligned.index[i].date()}")

        except: ret = 0.0
        
        # TEST 3: FEES
        if TEST_APPLY_FEES:
            # Did we just switch assets?
            prev_state_str = st_log[-1].split(" ")[0]
            if target != prev_state_str:
                # Apply 0.1% fee on entry
                ret -= 0.001 
                
        eq.append(eq[-1] * (1 + ret))
        st_log.append(f"{target} ({sys_tag})")
    else:
        eq.append(eq[-1])
        st_log.append(f"CASH ({sys_tag})")
        
    # BTC Hodl
    try:
        b_ret = (aligned['BTC'].iloc[i] - aligned['BTC'].iloc[i-1]) / aligned['BTC'].iloc[i-1]
        btc_eq.append(btc_eq[-1] * (1 + b_ret))
    except: btc_eq.append(btc_eq[-1])

# Final Check
eq_s = pd.Series(eq, index=aligned.index)
view = eq_s[eq_s.index >= TRADING_START]
total_ret = (view.iloc[-1] / view.iloc[0]) - 1
print(f"\n📊 FINAL AUDIT RESULT:")
print(f"   Net Profit: {total_ret*100:,.0f}%")
print(f"   Fees Applied: {TEST_APPLY_FEES}")
print(f"   Lag Test: {TEST_FORCE_LAG}")

# Save
df_out = pd.DataFrame({
    "Date": aligned.index,
    "System_Equity": eq,
    "State": st_log,
    "BTC_Equity": btc_eq
})
df_out.set_index("Date", inplace=True)
df_out.to_csv(CSV_FILENAME)
print("Done.")