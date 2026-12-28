# `pfund-plot`: Meta-plotting library for financial charts

[![Discord](https://img.shields.io/badge/Discord-%235865F2.svg?logo=discord&logoColor=white)](https://discord.gg/vqpS94tpdp)
[![X](https://img.shields.io/twitter/follow/pfund_ai?style=social)](https://x.com/intent/follow?screen_name=pfund_ai)
[![Downloads](https://static.pepy.tech/badge/pfund-plot/month)](https://pepy.tech/project/pfund-plot)
[![PyPI](https://img.shields.io/pypi/v/pfund-plot.svg)](https://pypi.org/project/pfund-plot)
![PyPI - Support Python Versions](https://img.shields.io/pypi/pyversions/pfund-plot)
[![afterpython](https://afterpython.org/shield.svg)](https://afterpython.org)
[![View Code Wiki](https://assets.codewiki.google/readme-badge/static.svg)](https://codewiki.google/github.com/pfund-software-ltd/pfund-plot?utm_source=badge&utm_medium=github&utm_campaign=github.com/pfund-software-ltd/pfund-plot)
<!--[![Discussions](https://img.shields.io/badge/Discussions-Let's%20Chat-green)](https://github.com/PFund-Software-Ltd/pfund-plot/discussions)-->
<!--[![Jupyter Notebook](https://img.shields.io/badge/jupyter-notebook-orange?logo=jupyter)](https://jupyter.org)-->
<!--[![Marimo](https://marimo.io/shield.svg)](https://marimo.io)-->
<!--[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/PFund-Software-Ltd/pfund-plot)-->
<!-- ![PyPI downloads](https://img.shields.io/pypi/dm/pfund-plot?label=downloads&cacheSeconds=86400) -->
<!-- ![GitHub stars](https://img.shields.io/github/stars/PFund-Software-Ltd/pfund-plot?style=social) -->


## TL;DR: pfund-plot handles the plotting libraries, so traders just get charts that work

## Problem
Traders often need to quickly visualize their data without investing time in learning new tools.
For example, plotting a candlestick should be as simple as writing a single line of code.

## Solution
We created a high-level financial visualization layer that combines the best features from existing plotting libraries into an easy-to-use interface.

---
<img src="afterpython/static/candlestick.gif" alt="pfund-plot candlestick streaming example" width="450">

---

`pfund-plot` is a financial visualization layer on top of existing plotting libraries, giving traders a simple, domain-specific interface for plotting and streaming market data.

## Core Features
- [x] Multi-Display Mode: support displaying plots in a *marimo notebook*, *browser* and *desktop window*
- [x] Intuitive & Chainable API: `plt.ohlc(df).style(...).control(...).mode(...).show()`
- [x] JavaScript Charts: use charts from the JavaScript world, e.g. TradingView's, [without leaving Python](#tapping-into-the-javascript-world)
- [x] Combine multiple plots into a layout quickly, including figures from *Plotly*, *Altair*, *Matplotlib*, *Bokeh* and *HoloViews*
- [x] Streaming Plots: support streaming data in real-time


## Installation
```bash
pip install "pfund-plot[marimo]"
```

## Quickstart
### 1. Plotting in Marimo Notebook
> Each data source is an extra of [pfeed](https://github.com/PFund-Software-Ltd/pfeed), the examples below use Bybit: `pip install "pfeed[bybit]"`. For multiple data sources: `pip install "pfeed[data_source1, data_source2]"`
```python
import pfeed as pe
import pfund_plot as plt

feed = pe.Bybit().market_feed
result = feed.download(product="BTC_USDT_PERP", resolution="1h", rollback_period="1d")
df = result.data.collect()

# Notebook mode:
plt.ohlc(df)
```

### 2. Plotting in a Python Script
```python
# Browser mode:
plt.ohlc(df).mode("browser").show()

# Desktop mode:
if __name__ == "__main__":  # Required because desktop mode uses multiprocessing.
    plt.ohlc(df).mode("desktop").show()
```

### 3. Streaming a Plot
```python
# Streaming requires pipeline_mode=True.
feed = pe.Bybit(pipeline_mode=True).market_feed
feed.stream(product="BTC_USDT_PERP", resolution="1s")

# In a Python script:
# (or mode("desktop") under if __name__ == "__main__")
plt.ohlc(feed).control(update_interval=1000).mode("browser").show()

# In a notebook environment (not recommended to start streaming in a notebook unless you know what you're doing):
# await plt.ohlc(feed).control(update_interval=1000).show_async()
```

---

## Tapping into the JavaScript World
Python developers sometimes envy the JavaScript visualization ecosystem for its rich set of interactive charts and dashboards. With `pfund-plot`, they can still enjoy the benefits of the JavaScript world while keeping the same Python-first API. For example:
```python
plt.ohlc(df).backend("svelte")
```
This renders the following chart using TradingView's [Lightweight Charts](https://github.com/tradingview/lightweight-charts):

<img src="afterpython/static/tradingview.png" alt="pfund-plot TradingView Lightweight Charts example" width="450">

> This is meant as a showcase rather than a core direction: `pfund-plot` remains Python-first, and JavaScript-backed charts are supported where they fit naturally. If you want to bring more useful JavaScript visualizations into `pfund-plot`, contributions are welcome.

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
