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

print("--- 1. Downloading Data ---")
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

# Market Proxy (Total Cap Estimate)
market_index = aligned.mean(axis=1)
market_high = highs.mean(axis=1)
market_low = lows.mean(axis=1)

dates = aligned.index

# ==========================================
# 2. EXACT STRATEGY LOGIC
# ==========================================

def run_strategy(mrs_rsi_len, mrs_rsi_ema, mds_dema_len, mds_median_len, mds_atr_len, mds_atr_mult, mds_std_len, switch_ema_s, switch_ema_l):
    # Cast params
    rsi_len = int(mrs_rsi_len)
    rsi_ema = int(mrs_rsi_ema)
    dema_len = int(mds_dema_len)
    median_len = int(mds_median_len)
    atr_len = int(mds_atr_len)
    std_len = int(mds_std_len)
    sw_s = int(switch_ema_s)
    sw_l = int(switch_ema_l)

    try:
        # --- A. MRS ENGINE (Supertrend Regime) ---
        # Matches Pine: [supertrend, direction] = ta.supertrend(5, 105)
        super_t = ta.supertrend(market_high, market_low, market_index, length=105, multiplier=5)
        # Pandas TA returns columns like 'SUPERT_105_5.0' and 'SUPERTd_105_5.0'
        # The direction column is usually the second one (1 = Up, -1 = Down)
        direction = super_t.iloc[:, 1]
        
        # RSI Scores
        # ETH/BTC
        eb = aligned['ETH'] / aligned['BTC']
        eb_rsi = ta.ema(ta.rsi(eb, length=rsi_len), length=rsi_ema)
        
        # SOL/BTC
        sb = aligned['SOL'] / aligned['BTC']
        sb_rsi = ta.ema(ta.rsi(sb, length=rsi_len), length=rsi_ema)
        
        # SOL/ETH
        se = aligned['SOL'] / aligned['ETH']
        se_rsi = ta.ema(ta.rsi(se, length=rsi_len), length=rsi_ema)
        
        # Scoring (1 point for < 50, etc)
        s_btc = np.where(eb_rsi < 50, 1, 0) + np.where(sb_rsi < 50, 1, 0)
        s_eth = np.where(eb_rsi > 50, 1, 0) + np.where(se_rsi < 50, 1, 0)
        s_sol = np.where(sb_rsi > 50, 1, 0) + np.where(se_rsi > 50, 1, 0)
        
        mrs_equity = [1.0]
        mrs_winners = ["CASH"]
        
        # Loop MRS
        for i in range(1, len(aligned)):
            if direction.iloc[i] > 0: # Uptrend
                if s_sol[i] >= s_eth[i] and s_sol[i] >= s_btc[i]: w = "SOL"
                elif s_eth[i] >= s_btc[i]: w = "ETH"
                else: w = "BTC"
            else:
                w = "CASH"
            
            mrs_winners.append(w)
            
            # Equity
            prev = mrs_winners[i-1]
            if prev != "CASH":
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
                mrs_equity.append(mrs_equity[-1] * (1 + ret))
            else:
                mrs_equity.append(mrs_equity[-1])

        # --- B. MDS ENGINE (Median Logic) ---
        # 1. Median
        dema = ta.dema(market_index, length=dema_len)
        median = dema.rolling(median_len).median()
        
        # 2. Bands
        atr = ta.atr(market_high, market_low, market_index, length=atr_len) * mds_atr_mult
        upper = median + atr
        lower = median - atr
        
        # 3. StdDev
        std = median.rolling(std_len).std()
        sd_upper = median + std
        
        # 4. Logic (Pine: L = meu and sd_l, S = mel)
        # meu = close > l
        # mel = close < u
        # sd_l = close < sdd (sd_upper)
        # Signal = L and not S
        
        L = (market_index > lower) & (market_index < sd_upper)
        S = (market_index < upper)
        signal = L & (~S)
        
        mds_equity = [1.0]
        mds_winners = ["CASH"]
        
        for i in range(1, len(aligned)):
            if signal.iloc[i]:
                # Momentum Sort (Simple ROC 10)
                # (Can utilize RSI scores here too for consistency, but Pine used pure selection)
                # Defaulting to same logic as MRS selection for consistency in this optimizer
                if s_sol[i] >= s_eth[i] and s_sol[i] >= s_btc[i]: w = "SOL"
                elif s_eth[i] >= s_btc[i]: w = "ETH"
                else: w = "BTC"
            else:
                w = "CASH"
                
            mds_winners.append(w)
            
            prev = mds_winners[i-1]
            if prev != "CASH":
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
                mds_equity.append(mds_equity[-1] * (1 + ret))
            else:
                mds_equity.append(mds_equity[-1])

        # --- C. SWITCH ---
        mrs_s = pd.Series(mrs_equity, index=aligned.index)
        mds_s = pd.Series(mds_equity, index=aligned.index)
        ratio = mds_s / mrs_s
        
        # Prevent division by zero or NaNs
        ratio = ratio.fillna(1.0)
        
        ema_s_line = ta.hma(ratio, length=sw_s)
        ema_l_line = ta.hma(ratio, length=sw_l)
        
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
        
        if len(eq_view) < 100: return 0.0
        
        returns = eq_view.pct_change().dropna()
        if returns.std() == 0: return 0.0
        
        sharpe = (returns.mean() / returns.std()) * np.sqrt(365)
        return sharpe

    except Exception as e:
        return -99.0

# ==========================================
# 3. RUN OPTIMIZER
# ==========================================
pbounds = {
    # MRS
    'mrs_rsi_len': (50, 100),
    'mrs_rsi_ema': (2, 5),
    
    # MDS
    'mds_dema_len': (3, 10),
    'mds_median_len': (40, 90),
    'mds_atr_len': (8, 20),
    'mds_atr_mult': (0.3, 1.2),
    'mds_std_len': (15, 35),
    
    # Switch
    'switch_ema_s': (3, 10),
    'switch_ema_l': (15, 40)
}

optimizer = BayesianOptimization(
    f=run_strategy,
    pbounds=pbounds,
    random_state=42,
    verbose=2
)

print("--- Optimizing TPAS ---")
optimizer.maximize(init_points=25, n_iter=100)

print("\n✅ DONE")
print(f"Best Sharpe: {optimizer.max['target']:.4f}")
print("Best Parameters:")
for k, v in optimizer.max['params'].items():
    if k != 'mds_atr_mult':
        print(f"  {k} = {int(v)}")
    else:
        print(f"  {k} = {v:.3f}")