"""
forecasting/statistical.py
──────────────────────────────────────────────────────────
Week 4: Statistical Forecasting Models

Implements:
  - SimpleMovingAverage
  - WeightedMovingAverage (exponential)
  - ARIMAForecaster (statsmodels)
  - ForecastResult dataclass
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from typing import Optional
import numpy as np
import pandas as pd
import logging

log = logging.getLogger(__name__)
warnings.filterwarnings("ignore", category=UserWarning)


@dataclass
class ForecastResult:
    product_id:    str
    product_name:  str
    model:         str
    horizon:       int
    forecast:      list[float]
    lower_bound:   list[float]
    upper_bound:   list[float]
    periods:       list[str]
    mae:           Optional[float] = None
    rmse:          Optional[float] = None
    mape:          Optional[float] = None
    metadata:      dict = field(default_factory=dict)


class SimpleMovingAverage:
    """Rolling average forecaster."""

    def __init__(self, window: int = 3):
        self.window = window

    def fit_predict(
        self,
        series: pd.Series,
        horizon: int,
        product_id: str = "unknown",
        product_name: str = "Unknown",
    ) -> ForecastResult:
        values = series.dropna().values.astype(float)
        if len(values) < self.window:
            raise ValueError(f"Need >= {self.window} observations, got {len(values)}")

        avg = float(np.mean(values[-self.window:]))
        std = float(np.std(values[-self.window:]))
        forecast   = [round(avg, 2)] * horizon
        lower      = [round(max(0, avg - 1.96 * std), 2)] * horizon
        upper      = [round(avg + 1.96 * std, 2)] * horizon

        # Evaluate on last window
        mae = rmse = mape = None
        if len(values) >= self.window * 2:
            actuals = values[self.window:]
            preds   = np.convolve(values, np.ones(self.window)/self.window, "valid")[:-1]
            n = min(len(actuals), len(preds))
            if n > 0:
                mae  = float(np.mean(np.abs(actuals[:n] - preds[:n])))
                rmse = float(np.sqrt(np.mean((actuals[:n] - preds[:n])**2)))
                nonzero = actuals[:n] != 0
                if nonzero.any():
                    mape = float(np.mean(np.abs((actuals[:n][nonzero] - preds[:n][nonzero]) / actuals[:n][nonzero])) * 100)

        last_period = series.index[-1] if hasattr(series.index[-1], "year") else pd.Timestamp.now()
        periods = [
            (last_period + pd.DateOffset(months=i+1)).strftime("%Y-%m")
            for i in range(horizon)
        ]

        return ForecastResult(
            product_id=product_id, product_name=product_name,
            model=f"SMA({self.window})", horizon=horizon,
            forecast=forecast, lower_bound=lower, upper_bound=upper,
            periods=periods, mae=mae, rmse=rmse, mape=mape,
        )


class ExponentialSmoothing:
    """Simple exponential smoothing (Holt-Winters)."""

    def __init__(self, alpha: float = 0.3):
        self.alpha = alpha

    def fit_predict(
        self,
        series: pd.Series,
        horizon: int,
        product_id: str = "unknown",
        product_name: str = "Unknown",
    ) -> ForecastResult:
        values = series.dropna().values.astype(float)
        if len(values) == 0:
            raise ValueError("Empty series")

        # ETS smoothing
        smoothed = [values[0]]
        for v in values[1:]:
            smoothed.append(self.alpha * v + (1 - self.alpha) * smoothed[-1])

        forecast_val = smoothed[-1]
        std = float(np.std(values[-6:]) if len(values) >= 6 else np.std(values))
        forecast   = [round(forecast_val, 2)] * horizon
        lower      = [round(max(0, forecast_val - 1.96 * std), 2)] * horizon
        upper      = [round(forecast_val + 1.96 * std, 2)] * horizon

        last_period = series.index[-1] if hasattr(series.index[-1], "year") else pd.Timestamp.now()
        periods = [
            (last_period + pd.DateOffset(months=i+1)).strftime("%Y-%m")
            for i in range(horizon)
        ]

        return ForecastResult(
            product_id=product_id, product_name=product_name,
            model=f"ETS(α={self.alpha})", horizon=horizon,
            forecast=forecast, lower_bound=lower, upper_bound=upper,
            periods=periods,
        )


class ARIMAForecaster:
    """ARIMA model via statsmodels."""

    def __init__(self, order: tuple = (1, 1, 1)):
        self.order = order

    def fit_predict(
        self,
        series: pd.Series,
        horizon: int,
        product_id: str = "unknown",
        product_name: str = "Unknown",
    ) -> ForecastResult:
        try:
            from statsmodels.tsa.arima.model import ARIMA

            values = series.dropna().values.astype(float)
            if len(values) < 10:
                raise ValueError(f"ARIMA needs >= 10 obs, got {len(values)}")

            model  = ARIMA(values, order=self.order)
            result = model.fit()
            fc     = result.forecast(steps=horizon)
            ci     = result.get_forecast(steps=horizon).conf_int(alpha=0.05)

            forecast = [round(max(0, float(v)), 2) for v in fc]
            lower    = [round(max(0, float(v)), 2) for v in ci[:, 0]]
            upper    = [round(max(0, float(v)), 2) for v in ci[:, 1]]

            last_period = series.index[-1] if hasattr(series.index[-1], "year") else pd.Timestamp.now()
            periods = [
                (last_period + pd.DateOffset(months=i+1)).strftime("%Y-%m")
                for i in range(horizon)
            ]

            # Eval metrics on fitted values
            fitted = result.fittedvalues
            n = min(len(fitted), len(values))
            mae  = float(np.mean(np.abs(values[-n:] - fitted[-n:])))
            rmse = float(np.sqrt(np.mean((values[-n:] - fitted[-n:])**2)))

            return ForecastResult(
                product_id=product_id, product_name=product_name,
                model=f"ARIMA{self.order}", horizon=horizon,
                forecast=forecast, lower_bound=lower, upper_bound=upper,
                periods=periods, mae=mae, rmse=rmse,
            )
        except Exception as e:
            log.warning(f"ARIMA failed for {product_id}: {e}. Falling back to ETS.")
            return ExponentialSmoothing().fit_predict(series, horizon, product_id, product_name)
