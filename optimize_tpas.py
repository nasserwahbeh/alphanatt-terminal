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

# Align Data
aligned = pd.DataFrame({k: v['Close'] for k, v in data.items()}).ffill().dropna()
highs = pd.DataFrame({k: v['High'] for k, v in data.items()}).ffill().dropna()
lows = pd.DataFrame({k: v['Low'] for k, v in data.items()}).ffill().dropna()
market_index = aligned.mean(axis=1)
market_high = highs.mean(axis=1)
market_low = lows.mean(axis=1)
market_close = aligned.mean(axis=1)

dates = aligned.index
print("Data loaded. Starting optimizer...")

# ==========================================
# 2. STRATEGY LOGIC (FULL PARAMETERIZATION)
# ==========================================

def run_strategy(mrs_rsi_len, mrs_rsi_ema, mrs_regime_len,
                 mds_dema_len, mds_median_len, mds_atr_len, mds_atr_mult, mds_std_len,
                 switch_ema_short, switch_ema_long):
    
    # Cast params to int
    rsi_len = int(mrs_rsi_len)
    rsi_ema = int(mrs_rsi_ema)
    regime_len = int(mrs_regime_len)
    
    dema_len = int(mds_dema_len)
    median_len = int(mds_median_len)
    atr_len = int(mds_atr_len)
    std_len = int(mds_std_len)
    
    ema_s_len = int(switch_ema_short)
    ema_l_len = int(switch_ema_long)
    
    # Ensure Long EMA is always longer than Short EMA to avoid crashes
    if ema_l_len <= ema_s_len:
        ema_l_len = ema_s_len + 5

    try:
        # --- A. MRS ENGINE ---
        # 1. Regime Filter
        btc_trend = ta.sma(aligned['BTC'], length=regime_len)
        is_bullish = aligned['BTC'] > btc_trend
        
        # 2. RSI
        rsi_btc = ta.rsi(aligned['BTC'], length=rsi_len)
        rsi_eth = ta.rsi(aligned['ETH'], length=rsi_len)
        rsi_sol = ta.rsi(aligned['SOL'], length=rsi_len)
        
        ema_r_btc = ta.ema(rsi_btc, length=rsi_ema)
        ema_r_eth = ta.ema(rsi_eth, length=rsi_ema)
        ema_r_sol = ta.ema(rsi_sol, length=rsi_ema)
        
        mrs_equity = [1.0]
        mrs_winners = ["CASH"]
        start_idx = regime_len + 50 # Buffer
        
        for i in range(1, len(aligned)):
            if i < start_idx:
                mrs_equity.append(1.0)
                mrs_winners.append("WARMUP")
                continue
                
            if not is_bullish.iloc[i]:
                target = "CASH"
            else:
                cands = {}
                if not pd.isna(ema_r_btc.iloc[i]): cands['BTC'] = ema_r_btc.iloc[i]
                if not pd.isna(ema_r_eth.iloc[i]): cands['ETH'] = ema_r_eth.iloc[i]
                if not pd.isna(ema_r_sol.iloc[i]): cands['SOL'] = ema_r_sol.iloc[i]
                target = min(cands, key=cands.get) if cands else "BTC"
            
            mrs_winners.append(target)
            
            # Eq
            prev = mrs_winners[i-1]
            if prev != "CASH" and prev != "WARMUP":
                try:
                    ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
                    mrs_equity.append(mrs_equity[-1] * (1 + ret))
                except: mrs_equity.append(mrs_equity[-1])
            else:
                mrs_equity.append(mrs_equity[-1])

        # --- B. MDS ENGINE ---
        dema = ta.dema(market_index, length=dema_len)
        median = dema.rolling(median_len).median()
        atr = ta.atr(market_high, market_low, market_index, length=atr_len) * mds_atr_mult
        upper = median + atr
        
        mds_equity = [1.0]
        mds_winners = ["CASH"]
        
        for i in range(1, len(aligned)):
            if i < start_idx:
                mds_equity.append(1.0)
                mds_winners.append("WARMUP")
                continue
                
            # Signal
            curr = market_index.iloc[i]
            thresh = upper.iloc[i]
            
            if pd.isna(curr) or pd.isna(thresh): target = "CASH"
            elif curr > thresh:
                # Momentum
                moms = {}
                for a in ['BTC','ETH','SOL']:
                    if i > 10 and not pd.isna(aligned[a].iloc[i]):
                        roc = (aligned[a].iloc[i] - aligned[a].iloc[i-10])/aligned[a].iloc[i-10]
                        moms[a] = roc
                target = max(moms, key=moms.get) if moms else "BTC"
            else:
                target = "CASH"
                
            mds_winners.append(target)
            
            # Eq
            prev = mds_winners[i-1]
            if prev != "CASH" and prev != "WARMUP":
                try:
                    ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
                    mds_equity.append(mds_equity[-1] * (1 + ret))
                except: mds_equity.append(mds_equity[-1])
            else:
                mds_equity.append(mds_equity[-1])

        # --- C. RATIO SWITCH & FINAL EQUITY ---
        mrs_s = pd.Series(mrs_equity, index=aligned.index)
        mds_s = pd.Series(mds_equity, index=aligned.index)
        
        # Protect against division by zero
        mrs_s = mrs_s.replace(0, 1)
        ratio = mds_s / mrs_s
        
        ema_s_line = ta.hma(ratio, length=ema_s_len)
        ema_l_line = ta.hma(ratio, length=ema_l_len)
        
        final_eq = [1.0]
        
        for i in range(1, len(aligned)):
            use_mds = False
            if not pd.isna(ema_s_line.iloc[i]) and not pd.isna(ema_l_line.iloc[i]):
                use_mds = ema_s_line.iloc[i] > ema_l_line.iloc[i]
            
            target = mds_winners[i-1] if use_mds else mrs_winners[i-1]
            
            if target != "CASH" and target != "WARMUP":
                try:
                    ret = (aligned[target].iloc[i] - aligned[target].iloc[i-1]) / aligned[target].iloc[i-1]
                    final_eq.append(final_eq[-1] * (1 + ret))
                except: final_eq.append(final_eq[-1])
            else:
                final_eq.append(final_eq[-1])

        # --- D. SCORING ---
        eq_series = pd.Series(final_eq, index=aligned.index)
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
    # MRS Settings
    'mrs_rsi_len': (50, 100),       # Default 75
    'mrs_rsi_ema': (2, 5),          # Default 2
    'mrs_regime_len': (100, 250),   # Default 200
    
    # MDS Settings
    'mds_dema_len': (3, 10),        # Default 5
    'mds_median_len': (40, 90),     # Default 65
    'mds_atr_len': (8, 20),         # Default 12
    'mds_atr_mult': (0.3, 1.5),     # Default 0.6
    'mds_std_len': (15, 35),        # Default 23
    
    # Switch Settings
    'switch_ema_short': (3, 12),    # Default 5
    'switch_ema_long': (15, 50),    # Default 25
}

optimizer = BayesianOptimization(
    f=run_strategy,
    pbounds=pbounds,
    random_state=42,
    verbose=2
)

print("--- Optimizing TPAS (Full Spectrum) ---")
print("Running 100 Iterations...")

# 25 Random Explorations + 75 Guided Improvements
optimizer.maximize(init_points=25, n_iter=75)

print("\n✅ DONE")
print(f"Best Sharpe: {optimizer.max['target']:.4f}")
print("Best Parameters:")
for k, v in optimizer.max['params'].items():
    # Print integers as integers for readability
    if k != 'mds_atr_mult':
        print(f"  {k} = {int(v)}")
    else:
        print(f"  {k} = {v:.3f}")