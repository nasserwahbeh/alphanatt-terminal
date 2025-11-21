import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
from bayes_opt import BayesianOptimization
import warnings

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION
# ==========================================
DOWNLOAD_START = "2019-06-01"
OPTIMIZE_FROM = "2020-01-01"

# Do you want to optimize for the Aggressive or Defensive logic?
OPTIMIZE_DEFENSIVE_MODE = False 

ASSETS = {
    "BTC": "BTC-USD", 
    "ETH": "ETH-USD", 
    "SOL": "SOL-USD"
}

print("--- 1. Downloading Data for Optimization ---")
data = {}
for name, ticker in ASSETS.items():
    try:
        df = yf.download(ticker, start=DOWNLOAD_START, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df = df.xs(ticker, axis=1, level=1)
        data[name] = df
    except: pass

# Align
aligned = pd.DataFrame({k: v['Close'] for k, v in data.items()}).ffill().dropna()
highs = pd.DataFrame({k: v['High'] for k, v in data.items()}).ffill().dropna()
lows = pd.DataFrame({k: v['Low'] for k, v in data.items()}).ffill().dropna()
opens = pd.DataFrame({k: v['Open'] for k, v in data.items()}).ffill().dropna()

# Market Proxy
market_index = aligned.mean(axis=1)
market_high = highs.mean(axis=1)
market_low = lows.mean(axis=1)
market_close = aligned.mean(axis=1)

dates = aligned.index
print("Data loaded. Starting optimizer...")

# ==========================================
# 2. SYSTEM LOGIC (Parameterized)
# ==========================================

def run_strategy(rsi_len, rsi_ema, dema_len, median_len, atr_len, atr_mult, sd_len, ema_s_len, ema_l_len):
    # Cast params
    rsi_len = int(rsi_len)
    rsi_ema = int(rsi_ema)
    dema_len = int(dema_len)
    median_len = int(median_len)
    atr_len = int(atr_len)
    sd_len = int(sd_len)
    ema_s_len = int(ema_s_len)
    ema_l_len = int(ema_l_len)
    # atr_mult stays float

    try:
        # --- A. MRS ENGINE ---
        # 1. Regime (Supertrend 105/5 fixed as per Pine, or could be optimized too)
        # We keep Regime fixed to focus on signal generation optimization
        super_t = ta.supertrend(market_high, market_low, market_close, length=105, multiplier=5)
        direction = super_t.iloc[:, 1]
        
        # 2. Scoring
        # ETH/BTC
        eth_btc = aligned['ETH'] / aligned['BTC']
        eb_score = np.where(ta.ema(ta.rsi(eth_btc, length=rsi_len), length=rsi_ema) < 50, 1, 0) # BTC
        eb_score_eth = np.where(ta.ema(ta.rsi(eth_btc, length=rsi_len), length=rsi_ema) > 50, 1, 0) # ETH
        
        # SOL/BTC
        sol_btc = aligned['SOL'] / aligned['BTC']
        sb_score = np.where(ta.ema(ta.rsi(sol_btc, length=rsi_len), length=rsi_ema) < 50, 1, 0) # BTC
        sb_score_sol = np.where(ta.ema(ta.rsi(sol_btc, length=rsi_len), length=rsi_ema) > 50, 1, 0) # SOL
        
        # SOL/ETH
        sol_eth = aligned['SOL'] / aligned['ETH']
        se_score_eth = np.where(ta.ema(ta.rsi(sol_eth, length=rsi_len), length=rsi_ema) < 50, 1, 0) # ETH
        se_score_sol = np.where(ta.ema(ta.rsi(sol_eth, length=rsi_len), length=rsi_ema) > 50, 1, 0) # SOL
        
        score_btc = eb_score + sb_score
        score_eth = eb_score_eth + se_score_eth
        score_sol = sb_score_sol + se_score_sol
        
        mrs_winners = []
        mrs_equity = [1.0]
        
        for i in range(1, len(aligned)):
            if direction.iloc[i] > 0:
                if score_sol[i] >= score_eth[i] and score_sol[i] >= score_btc[i]: choice = "SOL"
                elif score_eth[i] >= score_btc[i]: choice = "ETH"
                else: choice = "BTC"
            else:
                choice = "CASH"
            mrs_winners.append(choice)
            
            # Calc MRS Eq for Ratio
            prev = mrs_winners[i-1]
            if prev != "CASH":
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
                mrs_equity.append(mrs_equity[-1] * (1 + ret))
            else:
                mrs_equity.append(mrs_equity[-1])

        # --- B. MDS ENGINE ---
        dema = ta.dema(market_close, length=dema_len)
        median = dema.rolling(median_len).median()
        atr = ta.atr(market_high, market_low, market_close, length=atr_len) * atr_mult
        
        upper = median + atr
        lower = median - atr
        
        std = median.rolling(sd_len).std()
        sd_upper = median + std
        
        # Signal: Close > Lower AND Close < SD_Upper AND Close > Upper
        # Logic from Pine: L = (close > l) and (close < sdd). S = (close < u). Signal = L and not S.
        # Simplified: Close > Upper AND Close < SD_Upper
        
        long_cond = (market_close > lower) & (market_close < sd_upper)
        short_cond = (market_close < upper)
        is_breakout = long_cond & (~short_cond)
        
        mds_winners = []
        mds_equity = [1.0]
        
        for i in range(1, len(aligned)):
            if is_breakout.iloc[i]:
                # Momentum Sort
                roc_btc = (aligned['BTC'].iloc[i] - aligned['BTC'].iloc[i-10])/aligned['BTC'].iloc[i-10] if i > 10 else 0
                roc_eth = (aligned['ETH'].iloc[i] - aligned['ETH'].iloc[i-10])/aligned['ETH'].iloc[i-10] if i > 10 else 0
                roc_sol = (aligned['SOL'].iloc[i] - aligned['SOL'].iloc[i-10])/aligned['SOL'].iloc[i-10] if i > 10 else 0
                
                if roc_sol >= roc_eth and roc_sol >= roc_btc: choice = "SOL"
                elif roc_eth >= roc_btc: choice = "ETH"
                else: choice = "BTC"
            else:
                choice = "CASH"
            
            mds_winners.append(choice)
            
            # Calc MDS Eq for Ratio
            prev = mds_winners[i-1]
            if prev != "CASH":
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
                mds_equity.append(mds_equity[-1] * (1 + ret))
            else:
                mds_equity.append(mds_equity[-1])

        # --- C. RATIO SWITCH & FINAL EQUITY ---
        mrs_series = pd.Series(mrs_equity, index=aligned.index)
        mds_series = pd.Series(mds_equity, index=aligned.index)
        
        ratio = mds_series / mrs_series
        ema_s = ta.hma(ratio, length=ema_s_len)
        ema_l = ta.hma(ratio, length=ema_l_len)
        
        final_equity = [1.0]
        
        for i in range(1, len(aligned)):
            use_mds = False
            if not pd.isna(ema_s.iloc[i]) and not pd.isna(ema_l.iloc[i]):
                use_mds = ema_s.iloc[i] > ema_l.iloc[i]
            
            mrs_pick = mrs_winners[i-1]
            mds_pick = mds_winners[i-1]
            
            target = "CASH"
            
            if OPTIMIZE_DEFENSIVE_MODE:
                # Defensive: Needs Confluence
                if use_mds:
                    if mds_pick != "CASH" and mrs_pick != "CASH": target = mds_pick
                else:
                    if mrs_pick != "CASH" and mds_pick != "CASH": target = mrs_pick
            else:
                # Aggressive: Just Switch
                target = mds_pick if use_mds else mrs_pick
            
            if target != "CASH":
                ret = (aligned[target].iloc[i] - aligned[target].iloc[i-1]) / aligned[target].iloc[i-1]
                final_equity.append(final_equity[-1] * (1 + ret))
            else:
                final_equity.append(final_equity[-1])

        # --- D. SCORING ---
        eq_series = pd.Series(final_equity, index=aligned.index)
        eq_view = eq_series[eq_series.index >= OPTIMIZE_FROM]
        
        returns = eq_view.pct_change().dropna()
        if returns.std() == 0: return 0.0
        
        sharpe = (returns.mean() / returns.std()) * np.sqrt(365)
        return sharpe

    except: return -99.0

# ==========================================
# 3. RUN OPTIMIZER
# ==========================================
# Parameter Bounds (The Gym)
pbounds = {
    # MRS
    'rsi_len': (50, 100),       # Orig: 75
    'rsi_ema': (2, 5),          # Orig: 2
    # MDS
    'dema_len': (3, 10),        # Orig: 5
    'median_len': (40, 90),     # Orig: 65
    'atr_len': (8, 20),         # Orig: 12
    'atr_mult': (0.4, 1.5),     # Orig: 0.6
    'sd_len': (15, 35),         # Orig: 23
    # Switch
    'ema_s_len': (3, 15),       # Orig: 5 (Agg) / 8 (Def)
    'ema_l_len': (20, 60),      # Orig: 25 (Agg) / 50 (Def)
}

optimizer = BayesianOptimization(
    f=run_strategy,
    pbounds=pbounds,
    random_state=1,
    verbose=2
)

print(f"--- Optimizing TPAS ({'DEFENSIVE' if OPTIMIZE_DEFENSIVE_MODE else 'AGGRESSIVE'}) ---")
print("This is fast. Running 100 iterations...")

optimizer.maximize(init_points=20, n_iter=80)

print("\n✅ DONE")
print(f"Best Sharpe: {optimizer.max['target']:.4f}")
print("Best Parameters:")
for k, v in optimizer.max['params'].items():
    if k != 'atr_mult':
        print(f"  {k} = {int(v)}")
    else:
        print(f"  {k} = {v:.3f}")