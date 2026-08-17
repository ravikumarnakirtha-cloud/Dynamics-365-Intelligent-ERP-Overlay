"""Tests for Week 4 statistical forecasters."""
import pytest
import pandas as pd
import numpy as np
from forecasting.statistical import SimpleMovingAverage, ExponentialSmoothing, ARIMAForecaster


def make_series(n: int = 24):
    rng = np.random.default_rng(42)
    index = pd.date_range("2023-01-01", periods=n, freq="ME")
    return pd.Series(rng.integers(100, 500, n).astype(float), index=index)


def test_sma_forecast_length():
    s = make_series()
    r = SimpleMovingAverage(window=3).fit_predict(s, horizon=6)
    assert len(r.forecast) == 6


def test_sma_positive_forecast():
    s = make_series()
    r = SimpleMovingAverage(window=3).fit_predict(s, horizon=3)
    assert all(f >= 0 for f in r.forecast)


def test_ets_forecast():
    s = make_series()
    r = ExponentialSmoothing(alpha=0.3).fit_predict(s, horizon=4)
    assert len(r.forecast) == 4
    assert r.model.startswith("ETS")


def test_arima_fallback_on_short_series():
    s = make_series(n=5)
    r = ARIMAForecaster().fit_predict(s, horizon=3)
    # Should fall back to ETS, not raise
    assert len(r.forecast) == 3
