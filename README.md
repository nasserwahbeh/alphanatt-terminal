# 💠 AlphaNatt Terminal
### Quantitative Command Center & EMRS Strategy Dashboard

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28%2B-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Optuna](https://img.shields.io/badge/Optuna-Optimization-blueviolet?style=for-the-badge)](https://optuna.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

![Dashboard Preview](https://github.com/nasserwahbeh/alphanatt-terminal/blob/main/Screenshot%202025-11-22%20215356.png)
*(Replace with actual screenshot of your Cinematic Dashboard)*

---

## 📊 Overview

**AlphaNatt Terminal** is a high-performance quantitative trading dashboard designed for the **Enhanced Momentum Regime System (EMRS)**. It combines advanced signal processing, robust backtesting engines, and a cinematic user interface to provide institutional-grade analytics for crypto and commodity markets.

Built with **Python** and **Streamlit**, this project demonstrates a rigorous approach to algorithmic trading, featuring anchored walk-forward optimization, parameter ensembling, and adaptive regime filtering.

## 🚀 Key Features

### 🧠 Enhanced Momentum Regime System (EMRS)
A sophisticated strategy that adapts to changing market conditions:
-   **Hurst Exponent:** Filters out mean-reverting noise to identify true trending regimes.
-   **Adaptive Laguerre Filter:** Reduces lag while maintaining smoothness, adapting `gamma` based on volatility.
-   **Momentum Oscillator:** A custom normalized momentum score to rank assets.

### 🛡️ Robustness & Risk Management
Engineered to survive real-world market crashes:
-   **Parameter Ensembling:** Uses a **Top-5 Ensemble** of parameter sets from the optimization phase to reduce overfitting.
-   **Regime Filter:** Automatically switches to "Risk Off" (Cash) when **Bitcoin** is below its **200-day SMA**.
-   **Volatility Filter:** Cuts exposure when market volatility exceeds the **95th percentile** of the last year.

### 🔬 Advanced Backtesting
-   **Anchored Walk-Forward Analysis:** Prevents look-ahead bias by optimizing parameters on a growing training window and testing on unseen out-of-sample (OOS) data.
-   **Deflated Sharpe Ratio (DSR):** Calculates the probability that the strategy's performance is statistically significant given the number of trials.
-   **Optuna Integration:** Automated hyperparameter tuning using the Tree-structured Parzen Estimator (TPE) algorithm.

### 🎨 Cinematic UI
-   **Custom CSS Styling:** A dark-mode, "glassmorphism" aesthetic inspired by modern fintech terminals.
-   **Interactive Charts:** High-performance Plotly charts for equity curves and signal visualization.

## 🛠️ Tech Stack

-   **Core:** Python 3.10+
-   **UI Framework:** Streamlit
-   **Data Analysis:** Pandas, NumPy, SciPy
-   **Optimization:** Optuna
-   **Data Feed:** YFinance (Yahoo Finance API)
-   **Visualization:** Plotly, Matplotlib

## 💻 Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/nasserwahbeh/alphanatt-terminal.git
    cd alphanatt-terminal
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Run the dashboard:**
    ```bash
    streamlit run Home.py
    ```

## 📈 Strategy Logic

The EMRS strategy operates on a daily timeframe and rebalances based on a composite score of:

$$ Score = \text{Norm}(\text{Momentum} \times \text{Hurst}) $$

1.  **Regime Check:** Is BTC > 200 SMA? Is Volatility < 95th Percentile?
2.  **Asset Selection:** Rank assets by `Score`. Select Top N (e.g., 3).
3.  **Trend Confirmation:** Is Price > Adaptive Laguerre Filter?
4.  **Execution:** Allocate capital to qualifying assets; hold Cash otherwise.

## 📂 Project Structure

```
├── Home.py                 # Main entry point & Landing Page
├── anchored_walk_forward.py # Robust Walk-Forward Backtest Engine
├── daily_update_emrs.py    # Daily Signal Generation Script
├── optimization_files/     # Optuna Optimization Scripts
├── pages/                  # Streamlit Pages (EMRS Dashboard, etc.)
├── utils.py                # Helper functions & UI Styling
└── requirements.txt        # Python Dependencies
```

---

<div align="center">

**Developed by Nasser Wahbeh**

*[LinkedIn](https://www.linkedin.com/in/nasser-wahbeh-1315501b6/) • [GitHub](https://github.com/nasserwahbeh)*

</div>