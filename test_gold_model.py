import pandas as pd
import numpy as np
import yfinance as yf

def get_data():
    tickers = "BTC-USD GC=F"
    print("Downloading data...")
    df = yf.download(tickers, period="2y", interval="1d", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex):
        try:
            df = df['Close']
        except KeyError:
            df = df['Adj Close']
            
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
        
    df = df.dropna()
    df = df.rename(columns={"BTC-USD": "BTC", "GC=F": "GOLD"})
    return df

def run_regression_model(df, lead_days=60, window=1000):
    # Prepare Lagged Gold (Predictor)
    # We want to predict BTC(t) using GOLD(t-lead)
    df = df.copy() # Avoid modifying original cached df
    df['GOLD_LAG'] = df['GOLD'].shift(lead_days)
    
    # We need a valid dataset for regression (dropping NaNs from shift)
    # But we want to keep the original index for plotting
    
    # Vectorized Rolling Regression
    # y = BTC, x = GOLD_LAG
    
    # Calculate rolling statistics
    # We use the aligned data where both BTC and GOLD_LAG exist
    valid_df = df.dropna(subset=['BTC', 'GOLD_LAG']).copy()
    
    if len(valid_df) < window:
        print(f"Not enough data for window {window}. Have {len(valid_df)}.")
        return df

    print(f"Running regression on {len(valid_df)} points...")
    
    rolling_cov = valid_df['GOLD_LAG'].rolling(window=window).cov(valid_df['BTC'])
    rolling_var = valid_df['GOLD_LAG'].rolling(window=window).var()
    rolling_mean_x = valid_df['GOLD_LAG'].rolling(window=window).mean()
    rolling_mean_y = valid_df['BTC'].rolling(window=window).mean()
    
    # Coefficients
    beta = rolling_cov / rolling_var
    alpha = rolling_mean_y - beta * rolling_mean_x
    
    valid_df['beta'] = beta
    valid_df['alpha'] = alpha
    
    # Calculate Fair Value (In-Sample)
    # FairValue(t) = alpha(t) + beta(t) * GOLD_LAG(t)
    valid_df['fair_value'] = alpha + beta * valid_df['GOLD_LAG']
    
    # Calculate Standard Error
    # R2 = Corr^2
    rolling_corr = valid_df['GOLD_LAG'].rolling(window=window).corr(valid_df['BTC'])
    r2 = rolling_corr ** 2
    valid_df['r2'] = r2
    
    # MSE = (1 - R2) * Var(y)
    rolling_var_y = valid_df['BTC'].rolling(window=window).var()
    mse = (1 - r2) * rolling_var_y
    valid_df['std_error'] = np.sqrt(mse * (window-1) / (window-2))
    
    # Merge back to original df
    # We use a left join to keep all original rows, but populate regression data where available
    df = df.join(valid_df[['fair_value', 'std_error', 'r2', 'beta', 'alpha']], rsuffix='_reg')
    
    # --- PROJECTION (FUTURE) ---
    # We can project fair value for the next 'lead_days' because we have Gold data
    # For t > Today, FairValue(t) = alpha(Today) + beta(Today) * GOLD(t-lead)
    # Since t-lead is <= Today, GOLD(t-lead) is known!
    
    if not valid_df.empty:
        last_params = valid_df.iloc[-1]
        last_alpha = last_params['alpha']
        last_beta = last_params['beta']
        last_std = last_params['std_error']
        
        # Create future dates
        last_date = df.index[-1]
        future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=lead_days)
        
        # Get the Gold prices that correspond to these future dates (i.e., Gold from lead_days ago to today)
        # For Future(t+1), we need GOLD(t+1 - lead).
        # If we are at T (today), T+1 - lead = T - (lead-1).
        # Basically we need the last 'lead_days' of Gold prices.
        recent_gold = df['GOLD'].iloc[-lead_days:]
        
        future_fair = last_alpha + last_beta * recent_gold.values
        
        # Create extension dataframe
        future_df = pd.DataFrame(index=future_dates)
        future_df['fair_value'] = future_fair
        future_df['std_error'] = last_std
        future_df['upper_1'] = future_df['fair_value'] + last_std
        future_df['lower_1'] = future_df['fair_value'] - last_std
        future_df['upper_2'] = future_df['fair_value'] + 2 * last_std
        future_df['lower_2'] = future_df['fair_value'] - 2 * last_std
        future_df['is_projection'] = True
        
        # Add bands to historical df
        df['upper_1'] = df['fair_value'] + df['std_error']
        df['lower_1'] = df['fair_value'] - df['std_error']
        df['upper_2'] = df['fair_value'] + 2 * df['std_error']
        df['lower_2'] = df['fair_value'] - 2 * df['std_error']
        df['is_projection'] = False
        
        # Calculate Z-Score for historical
        df['z_score'] = (df['BTC'] - df['fair_value']) / df['std_error']
        
        # Combine
        full_df = pd.concat([df, future_df])
        
        last_row = valid_df.iloc[-1]
        print("Last Regression Results:")
        print(f"Alpha: {last_row['fair_value'] - last_row['beta']*last_row['GOLD_LAG']:.2f} (Calc) vs {alpha.iloc[-1]:.2f}")
        print(f"Beta: {beta.iloc[-1]:.4f}")
        print(f"R2: {r2.iloc[-1]:.4f}")
        print(f"Std Error: {valid_df['std_error'].iloc[-1]:.2f}")
        
        return full_df
    else:
        return df

try:
    df = get_data()
    print(df.head())
    print(df.tail())
    res = run_regression_model(df, lead_days=60, window=200) # Reduced window for 2y data
    print("Done.")
except Exception as e:
    print(f"Error: {e}")
