"""Tests for the constants module."""
import pytest
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from constants import (
    DAYS_ONE_YEAR,
    DAYS_TWO_YEARS,
    DAYS_FIVE_YEARS,
    DAYS_TEN_YEARS,
    CHART_MAX_POINTS,
    CACHE_TTL_SECONDS,
    VWAP_DEFAULT_PERIOD,
    VWAP_DEFAULT_COINS,
)


class TestTimeConstants:
    """Tests for time period constants."""

    def test_days_one_year(self):
        """One year is 365 days."""
        assert DAYS_ONE_YEAR == 365

    def test_days_two_years(self):
        """Two years is 730 days."""
        assert DAYS_TWO_YEARS == 730

    def test_days_five_years(self):
        """Five years is 1825 days."""
        assert DAYS_FIVE_YEARS == 1825

    def test_days_ten_years(self):
        """Ten years is 3650 days."""
        assert DAYS_TEN_YEARS == 3650

    def test_relationships(self):
        """Time constants have correct relationships."""
        assert DAYS_TWO_YEARS == DAYS_ONE_YEAR * 2
        assert DAYS_FIVE_YEARS == DAYS_ONE_YEAR * 5
        assert DAYS_TEN_YEARS == DAYS_ONE_YEAR * 10


class TestChartConstants:
    """Tests for chart configuration constants."""

    def test_chart_max_points(self):
        """Chart max points is reasonable."""
        assert CHART_MAX_POINTS > 0
        assert CHART_MAX_POINTS <= 1000


class TestCacheConstants:
    """Tests for cache configuration constants."""

    def test_cache_ttl(self):
        """Cache TTL is reasonable."""
        assert CACHE_TTL_SECONDS > 0
        assert CACHE_TTL_SECONDS <= 3600


class TestVWAPConstants:
    """Tests for VWAP configuration constants."""

    def test_vwap_period(self):
        """VWAP period is reasonable."""
        assert VWAP_DEFAULT_PERIOD > 0
        assert VWAP_DEFAULT_PERIOD < 365

    def test_vwap_coins(self):
        """VWAP coins count is reasonable."""
        assert VWAP_DEFAULT_COINS > 0
        assert VWAP_DEFAULT_COINS <= 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
