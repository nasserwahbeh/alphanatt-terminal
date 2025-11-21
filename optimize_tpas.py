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
        data[name] = df['Close']
    except: pass

aligned = pd.DataFrame(data).ffill()
market_index = aligned.mean(axis=1, skipna=True)
aligned = aligned.dropna() # Optimizer needs clean data for speed
market_index = market_index.loc[aligned.index]

# ==========================================
# 2. THE LOGIC CORE (Identical to Daily Update)
# ==========================================
def run_strategy(rsi_len, rsi_ema, dema_len, median_len, atr_mult, std_len, sw_s, sw_l):
    # Cast params
    rsi_len, rsi_ema = int(rsi_len), int(rsi_ema)
    dema_len, median_len, std_len = int(dema_len), int(median_len), int(std_len)
    sw_s, sw_l = int(sw_s), int(sw_l)
    
    try:
        # --- MRS LOGIC ---
        # Regime: BTC > 200 SMA
        btc_sma = ta.sma(aligned['BTC'], length=200)
        is_bullish = aligned['BTC'] > btc_sma
        
        # RSI Scores
        rsi_btc = ta.ema(ta.rsi(aligned['BTC'], length=rsi_len), length=rsi_ema)
        rsi_eth = ta.ema(ta.rsi(aligned['ETH'], length=rsi_len), length=rsi_ema)
        rsi_sol = ta.ema(ta.rsi(aligned['SOL'], length=rsi_len), length=rsi_ema)
        
        mrs_eq = [1.0]
        mrs_wins = ["CASH"]
        
        for i in range(1, len(aligned)):
            if not is_bullish.iloc[i]:
                target = "CASH"
            else:
                # Pick Lowest RSI
                cands = {'BTC': rsi_btc.iloc[i], 'ETH': rsi_eth.iloc[i], 'SOL': rsi_sol.iloc[i]}
                target = min(cands, key=cands.get)
            mrs_wins.append(target)
            
            # Equity
            prev = mrs_wins[i-1]
            ret = 0.0
            if prev != "CASH":
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
            mrs_eq.append(mrs_eq[-1] * (1 + ret))

        # --- MDS LOGIC ---
        dema = ta.dema(market_index, length=dema_len)
        median = dema.rolling(median_len).median()
        atr = ta.atr(aligned['BTC'], aligned['BTC'], aligned['BTC'], length=12) * atr_mult
        upper = median + atr
        
        mds_eq = [1.0]
        mds_wins = ["CASH"]
        
        for i in range(1, len(aligned)):
            curr = market_index.iloc[i]
            thresh = upper.iloc[i]
            
            if pd.isna(curr) or pd.isna(thresh) or curr <= thresh:
                target = "CASH"
            else:
                # Pick Highest Momentum (10d ROC)
                cands = {}
                for a in ['BTC','ETH','SOL']:
                    cands[a] = (aligned[a].iloc[i] - aligned[a].iloc[i-10]) / aligned[a].iloc[i-10]
                target = max(cands, key=cands.get)
            mds_wins.append(target)
            
            prev = mds_wins[i-1]
            ret = 0.0
            if prev != "CASH":
                ret = (aligned[prev].iloc[i] - aligned[prev].iloc[i-1]) / aligned[prev].iloc[i-1]
            mds_eq.append(mds_eq[-1] * (1 + ret))

        # --- SWITCH LOGIC ---
        s_mrs = pd.Series(mrs_eq, index=aligned.index)
        s_mds = pd.Series(mds_eq, index=aligned.index)
        
        ratio = s_mds / s_mrs
        ratio = ratio.fillna(1.0)
        
        ema_s = ta.hma(ratio, length=sw_s)
        ema_l = ta.hma(ratio, length=sw_l)
        
        final_eq = [1.0]
        
        for i in range(1, len(aligned)):
            use_mds = False
            if not pd.isna(ema_s.iloc[i]) and not pd.isna(ema_l.iloc[i]):
                use_mds = ema_s.iloc[i] > ema_l.iloc[i]
            
            # Execution Lag: We use yesterday's signal for today's trade
            # This matches the daily_update logic
            prev_idx = i-1
            target = mds_wins[prev_idx] if use_mds else mrs_wins[prev_idx]
            
            ret = 0.0
            if target != "CASH":
                ret = (aligned[target].iloc[i] - aligned[target].iloc[i-1]) / aligned[target].iloc[i-1]
            
            final_eq.append(final_eq[-1] * (1 + ret))

        # --- SCORING ---
        s_final = pd.Series(final_eq, index=aligned.index)
        view = s_final[s_final.index >= OPTIMIZE_FROM]
        
        rets = view.pct_change().dropna()
        if rets.std() == 0: return 0.0
        return (rets.mean() / rets.std()) * np.sqrt(365)

    except: return -99.0

# ==========================================
# 3. RUN
# ==========================================
pbounds = {
    'rsi_len': (50, 90),
    'rsi_ema': (2, 5),
    'dema_len': (3, 10),
    'median_len': (50, 90),
    'atr_mult': (0.3, 1.0),
    'std_len': (20, 40),
    'sw_s': (3, 8),
    'sw_l': (15, 30)
}

optimizer = BayesianOptimization(
    f=run_strategy,
    pbounds=pbounds,
    random_state=42,
    verbose=2
)

print("--- Optimizing TPAS ---")
optimizer.maximize(init_points=10, n_iter=30)
print("\nBest Parameters:")
print(optimizer.max['params'])