import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import os

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="TPAS | AlphaNatt",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="collapsed" # Collapsed for cleaner look
)

# --- MOCK DATA GENERATOR (REMOVE THIS BLOCK WHEN USING REAL CSV) ---
# This ensures the UI works immediately for you to view
def generate_mock_data():
    dates = pd.date_range(start="2020-01-01", periods=1500, freq="D")
    
    # Create a smooth compounded curve
    returns = np.random.normal(0.001, 0.02, len(dates))
    equity_curve = np.cumprod(1 + returns)
    
    # Create BTC reference
    btc_returns = np.random.normal(0.0008, 0.03, len(dates))
    btc_curve = np.cumprod(1 + btc_returns)
    
    # Create states
    states = ["CASH"] * len(dates)
    for i in range(len(states)):
        if i % 100 < 30: states[i] = "MDS_LONG"
        elif i % 100 < 60: states[i] = "MRS_SHORT"
    
    df = pd.DataFrame({
        "System_Equity": equity_curve,
        "BTC_Equity": btc_curve,
        "State": states
    }, index=dates)
    return df
# ------------------------------------------------------------------

# --- ADVANCED STYLING (CSS) ---
def inject_custom_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&family=Space+Grotesk:wght@300;400;500;600;700&display=swap');

        /* --- GLOBAL RESET --- */
        .stApp {
            background-color: #050505;
            background-image: radial-gradient(circle at 50% 0%, #111111 0%, #050505 70%);
        }
        h1, h2, h3, h4, h5, h6, p, div {
            font-family: 'Inter', sans-serif;
            color: #E0E0E0;
        }
        
        /* --- HEADER TYPOGRAPHY --- */
        .brand-header {
            font-family: 'Space Grotesk', sans-serif;
            font-weight: 700;
            font-size: 48px;
            background: linear-gradient(90deg, #fff, #888);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            letter-spacing: -2px;
            line-height: 1.0;
            margin-bottom: 5px;
        }
        .brand-sub {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 4px;
            margin-bottom: 30px;
        }
        
        /* --- METRIC CARDS (GLASSMORPHISM) --- */
        .metric-container {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 15px;
            margin-bottom: 30px;
        }
        
        .glass-card {
            background: rgba(20, 20, 20, 0.6);
            border: 1px solid rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(10px);
            border-radius: 12px;
            padding: 20px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
        }
        
        .glass-card:hover {
            background: rgba(30, 30, 30, 0.8);
            border-color: rgba(255, 255, 255, 0.15);
            transform: translateY(-2px);
            box-shadow: 0 10px 30px -10px rgba(0,0,0,0.5);
        }

        /* TOP ACCENT LINE FOR CARDS */
        .glass-card::before {
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 2px;
            background: linear-gradient(90deg, transparent, #333, transparent);
            opacity: 0.5;
        }

        .metric-label {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 11px;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            font-weight: 600;
        }
        
        .metric-val {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 32px;
            font-weight: 500;
            color: #fff;
            margin-top: 5px;
            letter-spacing: -1px;
        }
        
        .metric-sub {
            font-size: 11px;
            color: #444;
            margin-top: 4px;
        }

        /* --- COLOR CLASSES --- */
        .text-cyan { color: #00F0FF !important; text-shadow: 0 0 20px rgba(0, 240, 255, 0.2); }
        .text-pink { color: #FF0080 !important; text-shadow: 0 0 20px rgba(255, 0, 128, 0.2); }
        .text-purple { color: #BD00FF !important; }
        .text-gold { color: #FFD700 !important; text-shadow: 0 0 20px rgba(255, 215, 0, 0.2); }
        
        /* --- LIVE INDICATOR --- */
        .live-pill {
            display: inline-flex;
            align-items: center;
            padding: 4px 12px;
            border-radius: 20px;
            background: rgba(0, 240, 255, 0.1);
            border: 1px solid rgba(0, 240, 255, 0.2);
            color: #00F0FF;
            font-family: 'Space Grotesk', sans-serif;
            font-size: 10px;
            letter-spacing: 1px;
        }
        .live-dot {
            width: 6px; height: 6px;
            background-color: #00F0FF;
            border-radius: 50%;
            margin-right: 8px;
            box-shadow: 0 0 10px #00F0FF;
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0% { opacity: 1; box-shadow: 0 0 10px #00F0FF; }
            50% { opacity: 0.4; box-shadow: 0 0 0px #00F0FF; }
            100% { opacity: 1; box-shadow: 0 0 10px #00F0FF; }
        }
        
        /* REMOVE STREAMLIT PADDING */
        .block-container { padding-top: 2rem; padding-bottom: 2rem; }
        </style>
    """, unsafe_allow_html=True)

inject_custom_css()

# --- LOGIC & CALCS ---
CSV_FILE = "tpas_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=60)
def load_data():
    try:
        # TRY LOADING REAL DATA
        df = pd.read_csv(os.path.join(os.path.dirname(__file__), '..', CSV_FILE), index_col="Date", parse_dates=True)
        df = df[df.index >= TRADING_START_DATE]
        if not df.empty:
            start_sys = df['System_Equity'].iloc[0]
            start_btc = df['BTC_Equity'].iloc[0]
            if start_sys > 0: df['System_Equity'] = df['System_Equity'] / start_sys
            if start_btc > 0: df['BTC_Equity'] = df['BTC_Equity'] / start_btc
        return df
    except:
        # FALLBACK TO MOCK DATA FOR DEMO
        return generate_mock_data()

def calc_metrics(s):
    if s.empty: return 0,0,0,0,0
    net = (s.iloc[-1] - 1) * 100
    daily = s.pct_change().dropna()
    sharpe = (daily.mean() / daily.std()) * np.sqrt(365) if daily.std() != 0 else 0
    neg = daily[daily<0]
    sortino = (daily.mean() / neg.std()) * np.sqrt(365) if neg.std() != 0 else 0
    dd = (s - s.cummax()) / s.cummax()
    mdd = dd.min() * 100
    pos, neg_sum = daily[daily>0].sum(), abs(daily[daily<0].sum())
    omega = pos/neg_sum if neg_sum!=0 else 0
    return net, sharpe, sortino, omega, mdd

# --- APP EXECUTION ---
df = load_data()

if not df.empty:
    # METRICS
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    
    # SIGNALS
    raw_state = str(df['State'].iloc[-1])
    if "MDS" in raw_state: 
        sys_desc, sig_class, sig_icon = "MOMENTUM", "text-cyan", "⚡"
    elif "MRS" in raw_state: 
        sys_desc, sig_class, sig_icon = "TACTICAL", "text-purple", "🎯"
    else: 
        raw_state = "CASH"
        sys_desc, sig_class, sig_icon = "NEUTRAL", "text-gold", "🛡️"
    
    last_update = str(df.index[-1])[:10]

    # --- HEADER UI ---
    c1, c2 = st.columns([3, 1])
    with c1:
        st.markdown(f"""
            <div class="brand-sub">ADAPTIVE QUANTITATIVE ENGINE</div>
            <div class="brand-header">TWO-PHASE<br>ADAPTIVE SYSTEM</div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown(f"""
            <div style="text-align: right; padding-top: 20px;">
                <div class="live-pill"><div class="live-dot"></div>LIVE EXECUTION</div>
                <div style="font-family:'Space Grotesk'; font-size:10px; color:#444; margin-top:8px; letter-spacing:1px;">LAST UPDATE: {last_update}</div>
            </div>
        """, unsafe_allow_html=True)

    # --- METRICS GRID (HTML INJECTION) ---
    st.markdown(f"""
    <div class="metric-container">
        <div class="glass-card">
            <div>
                <div class="metric-label">Net Profit</div>
                <div class="metric-val text-cyan">{sys_ret:,.0f}%</div>
            </div>
            <div class="metric-sub">vs BTC {btc_ret:,.0f}%</div>
        </div>
        
        <div class="glass-card">
            <div>
                <div class="metric-label">Sharpe</div>
                <div class="metric-val">{sys_shrp:.2f}</div>
            </div>
            <div class="metric-sub">Risk Adjusted</div>
        </div>

        <div class="glass-card">
            <div>
                <div class="metric-label">Sortino</div>
                <div class="metric-val">{sys_sort:.2f}</div>
            </div>
            <div class="metric-sub">Downside Prot.</div>
        </div>

        <div class="glass-card">
            <div>
                <div class="metric-label">Omega</div>
                <div class="metric-val">{sys_omega:.2f}</div>
            </div>
            <div class="metric-sub">Win/Loss Mag</div>
        </div>

        <div class="glass-card">
            <div>
                <div class="metric-label">Max Drawdown</div>
                <div class="metric-val text-pink">{sys_dd:.1f}%</div>
            </div>
            <div class="metric-sub">Peak to Valley</div>
        </div>

        <div class="glass-card" style="border-color: rgba(255,255,255,0.1);">
            <div>
                <div class="metric-label">Active Signal</div>
                <div class="metric-val {sig_class}" style="font-size:28px;">{raw_state}</div>
            </div>
            <div class="metric-sub">{sig_icon} {sys_desc} MODE</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- PLOTLY CHART ---
    dates = df.index
    vals = df['System_Equity']
    
    fig = go.Figure()

    # 1. GLOW EFFECT (Multiple low opacity lines)
    # Reduces harshness and creates a neon tube effect
    for i in range(1, 10):
        width = 3 + (i * 0.8)
        opacity = 0.05 - (i * 0.004)
        if opacity <= 0: break
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#00F0FF', width=width),
            opacity=opacity, hoverinfo='skip'
        ))

    # 2. MAIN LINE
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='TPAS',
        line=dict(color='#00F0FF', width=2.5, shape='spline', smoothing=0.5), # Spline for smooth flow
        text=df['State'],
        hovertemplate='<b>TPAS: %{y:.2f}x</b><br><span style="color:#ccc">Signal:</span> %{text}<extra></extra>'
    ))

    # 3. BTC BENCHMARK
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1, dash='dash'),
        opacity=0.7,
        hovertemplate='BTC: %{y:.2f}x<extra></extra>'
    ))

    # 4. CHART LAYOUT
    last_val = vals.iloc[-1]
    
    fig.update_layout(
        height=600,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=10, r=60, t=30, b=20),
        hovermode="x unified",
        showlegend=False,
        
        # Clean Axes
        xaxis=dict(
            showgrid=False, 
            zeroline=False,
            showline=True,
            linecolor='#333',
            tickfont=dict(family='Space Grotesk', size=12, color='#666')
        ),
        yaxis=dict(
            type='log',
            showgrid=True,
            gridcolor='rgba(255,255,255,0.05)', # Very subtle grid
            zeroline=False,
            showticklabels=True,
            tickfont=dict(family='Space Grotesk', size=12, color='#666'),
            side='right' # Move axis to right for modern trading view feel
        )
    )
    
    # Custom Annotation for Current Value
    fig.add_annotation(
        x=dates[-1], y=np.log10(last_val),
        xref="x", yref="y",
        text=f" {last_val:.2f}x",
        showarrow=False,
        xanchor="left",
        font=dict(family="Space Grotesk", size=14, color="#00F0FF"),
        bgcolor="rgba(0,0,0,0.5)",
        borderpad=4,
        bordercolor="#00F0FF",
        borderwidth=1,
        opacity=0.9
    )

    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

else:
    st.error("System Offline. No Data Found.")