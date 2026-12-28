# Overview

## What is `pfund-plot`
`pfund-plot` is a financial visualization layer on top of existing plotting libraries, giving traders a simple, domain-specific interface for plotting and streaming market data.

---

## Why use `pfund-plot`
- Multi-Display Mode: support displaying plots in a *marimo notebook*, *browser* and *desktop window*
- Intuitive & Chainable API: `plt.ohlc(df).style(...).control(...).mode(...).show()`
- JavaScript Charts: use charts from the JavaScript world, e.g. TradingView's, [without leaving Python](backend.md#javascript-world)
- Combine multiple plots into a layout quickly, including figures from *Plotly*, *Altair*, *Matplotlib*, *Bokeh* and *HoloViews*
- Streaming Plots: support streaming data in real-time

---

[alphafund]: https://github.com/PFund-Software-Ltd/alphafund
[pfund]: https://github.com/PFund-Software-Ltd/pfund
[pfeed]: https://github.com/PFund-Software-Ltd/pfeed
[pytrade]: https://pytrade.org

## Related Projects
- [alphafund] - AI-Powered Personal Hedge Fund. Be Your Own Fund Manager
- [pfund] — The Algo-Trading Framework for Polars
- [pfeed] — Data engine for algo-trading, helping traders in getting real-time and historical data, and storing them in a local data lake for quantitative research.
- [pytrade] - An Educational Hub for Trading with Python. Where Python Trading Begins
