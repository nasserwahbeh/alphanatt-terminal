import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="EMRS | AlphaNatt",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- SYNTHWAVE / ULTRAMODERN CSS ---
st.markdown("""
<style>
    /* IMPORT SPACE GROTESK (Modern, Tech, Thin) */
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;500;700&family=Inter:wght@300;400&display=swap');

    /* CORE THEME */
    .stApp { background-color: #000000; font-family: 'Inter', sans-serif; }
    #MainMenu, footer, header { visibility: hidden; }
    
    /* --- COLOR PALETTE GRADIENTS --- */
    /* Matches the Pink -> Purple -> Blue -> Cyan image provided */
    .grad-palette-text {
        background: linear-gradient(90deg, #FF0080 0%, #7928CA 33%, #0070F3 66%, #00F0FF 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    
    .grad-cyan-text {
        background: linear-gradient(180deg, #00F0FF 0%, #0080FF 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    
    .grad-pink-text {
        background: linear-gradient(180deg, #FF0080 0%, #FF4444 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    
    .text-silver { color: #888; }

    /* HEADER */
    .header-container {
        border-bottom: 1px solid #1a1a1a;
        padding-bottom: 20px; margin-bottom: 40px;
        display: flex; justify-content: space-between; align-items: flex-end;
    }
    .sub-title { 
        font-family: 'Space Grotesk', sans-serif; font-size: 12px; color: #666; 
        letter-spacing: 4px; text-transform: uppercase; margin-bottom: 5px;
    }
    .main-title { 
        font-family: 'Space Grotesk', sans-serif; 
        font-size: 72px; font-weight: 300; /* THIN MODE */
        letter-spacing: -2px; line-height: 1;
        margin: 0;
    }
    
    /* LIVE BADGE */
    .live-pill {
        background: #000; border: 1px solid #333;
        padding: 6px 16px; border-radius: 100px;
        display: flex; align-items: center; gap: 8px;
        font-family: 'Space Grotesk', sans-serif; font-size: 12px; color: #888;
    }
    .live-dot {
        width: 6px; height: 6px; background: #00F0FF; border-radius: 50%;
        box-shadow: 0 0 8px #00F0FF;
    }

    /* METRIC CARDS (MINIMALIST) */
    .metric-container {
        display: grid; grid-template-columns: repeat(6, 1fr); gap: 20px; 
        margin-bottom: 60px;
    }
    .metric-card {
        background: transparent;
        padding: 15px 0;
        border-bottom: 1px solid #222; /* Subtle underline */
        position: relative;
    }
    /* The Color Bar Underline */
    .metric-card::after {
        content: ''; position: absolute; bottom: -1px; left: 0; width: 0%; height: 1px;
        background: linear-gradient(90deg, #FF0080, #00F0FF);
        transition: width 0.5s ease;
    }
    .metric-card:hover::after { width: 100%; }
    
    .metric-label {
        font-family: 'Space Grotesk', sans-serif; font-size: 11px; color: #555; 
        text-transform: uppercase; letter-spacing: 2px; margin-bottom: 5px;
    }
    .metric-value { 
        font-family: 'Space Grotesk', sans-serif; 
        font-size: 42px; font-weight: 500; /* Not too bold, not too thin */
        letter-spacing: -1px; line-height: 1;
    }
    .metric-sub { font-family: 'Inter', sans-serif; font-size: 12px; color: #444; margin-top: 5px; }

    /* SIGNAL TEXT */
    .sig-active { color: #00F0FF; text-shadow: 0 0 20px rgba(0, 240, 255, 0.3); }
    .sig-cash { color: #FF0080; text-shadow: 0 0 20px rgba(255, 0, 128, 0.3); }

</style>
""", unsafe_allow_html=True)

# --- DATA LOADING ---
CSV_FILE = "backtest_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=3600)
def load_data():
    try:
        df = pd.read_csv(CSV_FILE, index_col="Date", parse_dates=True)
        df = df[df.index >= TRADING_START_DATE]
        if not df.empty:
            df['System_Equity'] = df['System_Equity'] / df['System_Equity'].iloc[0]
            df['BTC_Equity'] = df['BTC_Equity'] / df['BTC_Equity'].iloc[0]
        return df
    except: return pd.DataFrame()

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

# --- MAIN APP ---
df = load_data()

if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    curr_state = df['State'].iloc[-1]
    
    sig_class = "sig-cash" if curr_state in ["CASH", "WAIT"] else "sig-active"

    # 1. HEADER (Gradient Text, Thinner Font)
    st.markdown(f"""
    <div class="header-container">
        <div>
            <div class="sub-title">QUANTITATIVE STRATEGY</div>
            <div class="main-title grad-palette-text">MAJORS ROTATION</div>
        </div>
        <div class="live-pill">
            <div class="live-dot"></div> LIVE EXECUTION
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 2. METRICS (Clean, No Blocks)
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card">
            <div class="metric-label">Net Profit</div>
            <div class="metric-value grad-cyan-text">{sys_ret:,.0f}%</div>
            <div class="metric-sub">vs BTC {btc_ret:,.0f}%</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sharpe</div>
            <div class="metric-value text-silver">{sys_shrp:.2f}</div>
            <div class="metric-sub">Risk Adjusted</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sortino</div>
            <div class="metric-value text-silver">{sys_sort:.2f}</div>
            <div class="metric-sub">Downside Prot.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Omega</div>
            <div class="metric-value text-silver">{sys_omega:.2f}</div>
            <div class="metric-sub">Win/Loss Mag</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value grad-pink-text">{sys_dd:.1f}%</div>
            <div class="metric-sub">Peak to Valley</div>
        </div>
        <div class="metric-card">
             <div class="metric-label">Signal</div>
             <div class="metric-value {sig_class}" style="font-size: 36px;">{curr_state}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 3. CHART
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # A. CHROMATIC GLOW (The Palette Glow)
    # We use the Purple/Blue end of your palette for the glow
    # to contrast with the Cyan core.
    for i in range(1, 15):
        width = 2 + (i * 0.5)
        opacity = 0.08 - (i * 0.005)
        if opacity <= 0: break
        # Color shifts from Purple to Blue as it gets wider
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#7F00FF', width=width), # Purple Glow
            opacity=opacity, hoverinfo='skip'
        ))

    # B. CORE LINE (Bright Cyan - NO WHITE)
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='System',
        line=dict(color='#00F0FF', width=2.5), # Pure Electric Cyan
        hovertemplate='<b style="color:#00F0FF">System: %{y:.2f}x</b>'
    ))

    # C. BTC LINE (Subtle Grey)
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1.5, dash='dot'),
        hovertemplate='<span style="color:#666">BTC: %{y:.2f}x</span>'
    ))

    # D. MARKER
    fig.add_trace(go.Scatter(
        x=[dates[-1]], y=[vals.iloc[-1]],
        mode='markers', marker=dict(color='#000', size=14, line=dict(width=2, color='#00F0FF')),
        hoverinfo='skip', showlegend=False
    ))

    # E. LAYOUT
    fig.update_layout(
        height=700,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=20, b=40),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            title=dict(text="TIME (YEARS)", font=dict(family='Space Grotesk', size=10, color='#333')),
            showgrid=False, zeroline=False, color='#555',
            tickfont=dict(family='Space Grotesk', size=12)
        ),
        yaxis=dict(
            title=dict(text="LOG EQUITY", font=dict(family='Space Grotesk', size=10, color='#333')),
            type='log',
            showgrid=True, gridcolor='#111', gridwidth=1, # Minimal grid
            zeroline=False, color='#555',
            tickfont=dict(family='Space Grotesk', size=12),
            tickvals=[1, 2, 5, 10, 20, 50, 100, 200, 500],
            ticktext=["1x", "2x", "5x", "10x", "20x", "50x", "100x", "200x", "500x"]
        )
    )
    
    # F. LABELS (Using Space Grotesk)
    last_x = dates[-1]
    last_sys = vals.iloc[-1]
    last_btc = df['BTC_Equity'].iloc[-1]
    
    fig.add_annotation(
        x=last_x, y=np.log10(last_sys), xref="x", yref="y",
        text=" SYSTEM", showarrow=False, xanchor="left",
        font=dict(family="Space Grotesk", size=14, color="#00F0FF")
    )
    fig.add_annotation(
        x=last_x, y=np.log10(last_btc), xref="x", yref="y",
        text=" BTC", showarrow=False, xanchor="left",
        font=dict(family="Space Grotesk", size=12, color="#444")
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#222", font_family="Space Grotesk"))

    st.plotly_chart(fig, use_container_width=True)