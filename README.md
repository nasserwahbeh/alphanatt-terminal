# 💠 AlphaNatt Terminal
### Quantitative Command Center & Institutional-Grade Strategy Engine

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28%2B-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Optuna](https://img.shields.io/badge/Optuna-Optimization-blueviolet?style=for-the-badge)](https://optuna.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

![Dashboard Preview](https://github.com/nasserwahbeh/alphanatt-terminal/blob/main/Screenshot%202025-11-22%20215356.png)

---

## 📊 Executive Summary

**AlphaNatt Terminal** is a high-performance quantitative trading ecosystem designed to bridge the gap between retail tools and institutional analytics. It powers the **Extended Majors Rotation System (EMRS)**, a sophisticated momentum strategy for cryptocurrency markets.

Unlike standard backtesting frameworks, AlphaNatt implements a **"Robustness First"** philosophy. It features a custom-built **Robustness Factory** that stress-tests strategies against parameter drift, ensuring that only statistically stable models are deployed.

## 🚀 Core Systems

### 1. Extended Majors Rotation System (EMRS)
A dynamic capital allocation engine that identifies and rides the strongest trends in the crypto market.
-   **Signal Generation:** Uses a composite of **Hurst Exponent** (trend persistence) and **Normalized Momentum** to rank assets.
-   **Adaptive Filtering:** Implements a **Laguerre Filter** with dynamic `gamma` modulation based on real-time volatility, reducing lag during trends while smoothing noise during consolidation.
-   **Regime Detection:** Automatically pivots to "Risk Off" (Cash/Gold) when Bitcoin drops below its **200-day SMA** or when systemic volatility spikes (>95th percentile).

### 2. The Robustness Factory 🛡️
A proprietary stress-testing engine designed to eliminate overfitting.
-   **Parameter Perturbation:** Every parameter is tested across a +/- 5 step range (integers) or +/- 50% range (floats).
-   **Composite Coefficient of Variation (CV):** Calculates the stability of 5 key metrics (Omega, Sharpe, Sortino, Net Profit, Max Drawdown) across all perturbations.
-   **Classification System:**
    -   **1st Class:** < 10% Composite CV (Institutional Grade)
    -   **2nd Class:** 10-20% Composite CV (Acceptable)
    -   **Economy Class:** > 30% Composite CV (Fragile/Overfit)

### 3. Robust Optuna Optimizer 🧠
A next-generation optimization script that doesn't just look for profit.
-   **Objective:** Maximize Net Profit subject to a **Strict Robustness Constraint**.
-   **Logic:** The optimizer rejects any parameter set that yields high profit but fails the robustness check (Score > 10%). This ensures the discovered edge is structural, not accidental.

### 4. Bitcoin Fair Value Model ⚖️
A macroeconomic valuation model based on the **M2 Money Supply**.
-   **Polynomial Regression:** Models the relationship between Global M2 and Bitcoin price.
-   **Z-Score Bands:** Identifies statistically significant Overvalued (+2σ) and Undervalued (-2σ) zones for long-term cycle positioning.

## 🛠️ Technical Architecture

### Tech Stack
-   **Language:** Python 3.10+
-   **Frontend:** Streamlit (Custom CSS "Liquid Aether" Design)
-   **Data Science:** Pandas, NumPy, SciPy, Scikit-Learn
-   **Optimization:** Optuna (TPE Sampler)
-   **Visualization:** Plotly Graph Objects (Interactive, GPU-accelerated)

### Key Files
```bash
├── Home.py                     # Application Entry Point
├── daily_update_emrs.py        # Production Signal Generator (Cron Job)
├── robustness_check_emrs.py    # The Robustness Factory Engine
├── optimization_files/
│   └── optimize_emrs_robust_optuna.py # Constrained Optimizer
├── pages/
│   ├── 1_EMRS.py               # EMRS Strategy Dashboard
│   ├── 2_TPAS.py               # Two-Phase Adaptive System
│   └── 3_BTC_Fair_Value.py     # Macro Valuation Model
└── requirements.txt            # Dependencies
```

## 💻 Installation & Usage

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/nasserwahbeh/alphanatt-terminal.git
    cd alphanatt-terminal
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Run the Robustness Check:**
    ```bash
    python robustness_check_emrs.py
    ```

4.  **Launch the Terminal:**
    ```bash
    streamlit run Home.py
    ```

## 📈 Performance & Validation

The system utilizes **Anchored Walk-Forward Analysis** to validate performance. By optimizing on a growing window and testing on unseen out-of-sample data, we calculate a **Deflated Sharpe Ratio (DSR)** to estimate the probability of overfitting.

> **Current Status:** The system is currently monitoring live markets with a "1st Class" robustness rating, dynamically allocating between BTC, ETH, SOL, and Gold.

---

<div align="center">

**Developed by Nasser Wahbeh**

*[LinkedIn](https://www.linkedin.com/in/nasser-wahbeh-1315501b6/) • [GitHub](https://github.com/nasserwahbeh)*

</div>