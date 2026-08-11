# Daily P&L Explain — Zero-Coupon Bond

Python pipeline for computing and decomposing (P&L attribution) the daily PnL
of a zero-coupon bond, using historical interest rate curves (US Treasury) and QuantLib.

## Contents

- `data.py` — loads the yield curve CSV (`datos.csv`) into a SQLite database
  (`yield_curve.db`) and exposes helper functions to query it:
  - `obtener_fechas_disponibles()`
  - `cargar_yield_curve(fecha_iso)`
- `daily_pnl_explain.py` — revalues a `ZeroCouponBond` day by day with QuantLib,
  computes the actual daily PnL and decomposes it into:
  - **Theta** (time decay, curve held fixed)
  - **Delta** (curve movement, date held fixed)
  - **Residual** (whatever Theta + Delta don't explain)

  It also computes the historical 1% VaR and generates plots (PnL/residual
  histograms, time evolution of Theta and Delta).
- `datos.csv` — historical yield curve data (US Treasury), `;` separator,
  columns: `date, m3, m6, y1, y2, y3, y5, y7, y10, y30`.

## Requirements

```
pip install -r requirements.txt
```

## Usage

```
python daily_pnl_explain.py
```

Running it will generate `yield_curve.db` (if it doesn't exist yet), display
the PnL/Theta/Delta plots, and finally prompt for a date index to print the
breakdown for that day.

## Notes

- `datos.csv` must be in the same directory when running `data.py`.
- The script filters out dates within 3 months of the bond's maturity to
  avoid extrapolating the curve below its first node.
