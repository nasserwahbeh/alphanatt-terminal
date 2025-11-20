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

    /* PULSING CHART MARKER (NEW) */
    @keyframes pulse-gradient-border {
        0% { border-color: #FF0080; box-shadow: 0 0 5px rgba(255,0,128,0.4); }
        50% { border-color: #00F0FF; box-shadow: 0 0 15px rgba(0,240,255,0.7); }
        100% { border-color: #FF0080; box-shadow: 0 0 5px rgba(255,0,128,0.4); }
    }
    .chart-marker-pulse {
        animation: pulse-gradient-border 3s infinite ease-in-out;
    }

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

    # A. CHROMATIC GLOW (Purple to Blue)
    for i in range(1, 15):
        width = 2 + (i * 0.5)
        opacity = 0.08 - (i * 0.005)
        if opacity <= 0: break
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#7F00FF', width=width), # Purple Glow
            opacity=opacity, hoverinfo='skip'
        ))

    # B. CORE LINE (Bright Cyan)
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='System',
        line=dict(color='#00F0FF', width=2.5), 
        hovertemplate='<b style="color:#00F0FF">System: %{y:.2f}x</b>'
    ))

    # C. BTC LINE (Subtle Grey)
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1.5, dash='dot'),
        hovertemplate='<span style="color:#666">BTC: %{y:.2f}x</span>'
    ))

    # D. PULSING, GRADIENT MARKER (NEW)
    # This requires a bit of a hack: an invisible trace with a custom CSS class for the animation.
    # The actual marker shape is handled by the 'scatter' trace itself.
    
    # Create the marker as an annotation so we can apply CSS class
    fig.add_annotation(
        x=dates[-1], y=np.log10(vals.iloc[-1]), xref="x", yref="y",
        text="", showarrow=False,
        xanchor="center", yanchor="middle",
        # Use an SVG path for a perfect circle and apply CSS for gradient border & pulse
        # This creates a small, transparent circle with the animated border.
        ax=0, ay=0,
        width=10, # Control the size of the clickable/hover area
        height=10,
        bgcolor="rgba(0,0,0,0)", # Transparent background
        bordercolor="rgba(0,0,0,0)", # Initial transparent border, animation takes over
        borderpad=0,
        hoverlabel=dict(bgcolor="#000", bordercolor="#222", font_family="Space Grotesk"),
        # Custom HTML for the pulsing circle. We use a div to control its appearance.
        # Plotly has limitations on direct CSS for its own markers, so this is a workaround.
        text='<div style="width:10px; height:10px; border-radius:50%; background-color:rgba(0,0,0,0); border: 2px solid; animation: pulse-gradient-border 3s infinite ease-in-out;"></div>',
        # Instead of 'text', we could potentially use 'template' for more direct control with SVG
        # but for a pulsing border, custom CSS with an empty div is effective.
    )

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
            showgrid=True, gridcolor='#111', gridwidth=1, 
            zeroline=False, color='#555',
            tickfont=dict(family='Space Grotesk', size=12),
            tickvals=[1, 2, 5, 10, 20, 50, 100, 200, 500],
            ticktext=["1x", "2x", "5x", "10x", "20x", "50x", "100x", "200x", "500x"]
        )
    )
    
    # F. LABELS (Pushed Further Right)
    last_x = dates[-1]
    last_sys = vals.iloc[-1]
    last_btc = df['BTC_Equity'].iloc[-1]
    
    # System Label - Pushed further to the right
    fig.add_annotation(
        x=last_x, y=np.log10(last_sys), xref="x", yref="y",
        text=" SYSTEM", showarrow=False, xanchor="left",
        xshift=25, # PUSH IT RIGHT!
        font=dict(family="Space Grotesk", size=14, color="#00F0FF", weight="bold")
    )
    fig.add_annotation(
        x=last_x, y=np.log10(last_btc), xref="x", yref="y",
        text=" BTC", showarrow=False, xanchor="left",
        xshift=25, # PUSH IT RIGHT!
        font=dict(family="Space Grotesk", size=12, color="#444")
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#222", font_family="Space Grotesk"))

    st.plotly_chart(fig, use_container_width=True)