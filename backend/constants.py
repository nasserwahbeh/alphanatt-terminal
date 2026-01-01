"""Shared constants for the AlphaNatt backend."""

# ─────────────────────────────────────────────────────────────────────────
# Time Periods (in days)
# ─────────────────────────────────────────────────────────────────────────
DAYS_ONE_YEAR = 365
DAYS_TWO_YEARS = 730
DAYS_FIVE_YEARS = 1825
DAYS_TEN_YEARS = 3650

# ─────────────────────────────────────────────────────────────────────────
# Chart Configuration
# ─────────────────────────────────────────────────────────────────────────
CHART_MAX_POINTS = 400  # Maximum data points for chart subsampling

# ─────────────────────────────────────────────────────────────────────────
# Technical Analysis Windows
# ─────────────────────────────────────────────────────────────────────────
MA_WINDOW_SHORT = 50
MA_WINDOW_MEDIUM = 200
MA_WINDOW_LONG = 365

# ─────────────────────────────────────────────────────────────────────────
# Liquidation Heatmap
# ─────────────────────────────────────────────────────────────────────────
HEATMAP_PRICE_BUCKETS = 400     # High resolution for smooth clouds
HEATMAP_PRICE_BAND_LOW = 0.80   # Price range lower bound multiplier
HEATMAP_PRICE_BAND_HIGH = 1.20  # Price range upper bound multiplier

# ─────────────────────────────────────────────────────────────────────────
# EMRS Configuration
# ─────────────────────────────────────────────────────────────────────────
PENDING_EQUITY_THRESHOLD = 0.01  # Threshold for detecting pending states

# ─────────────────────────────────────────────────────────────────────────
# VWAP Configuration
# ─────────────────────────────────────────────────────────────────────────
VWAP_DEFAULT_PERIOD = 155
VWAP_DEFAULT_COINS = 50

# ─────────────────────────────────────────────────────────────────────────
# Cache TTL
# ─────────────────────────────────────────────────────────────────────────
CACHE_TTL_SECONDS = 300  # 5 minutes for in-memory cache
