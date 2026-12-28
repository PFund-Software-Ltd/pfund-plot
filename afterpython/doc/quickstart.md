# Quickstart

```{note}
The examples get their data from Bybit using [pfeed](https://github.com/PFund-Software-Ltd/pfeed): `pip install "pfeed[bybit]"`.
Any pandas, polars or dask dataframe works too.
```

```python
import pfeed as pe
import pfund_plot as plt

feed = pe.Bybit().market_feed
result = feed.download(
    product="BTC_USDT_PERP",
    resolution="1h",
    rollback_period="1d",
)
df = result.data.collect()
```

---

## Line

```python
# in a notebook
plt.line(df, x="date", y="close")

# in a Python script, opens in the browser
plt.line(df, x="date", y="close").show()
```

```{image} ../static/line.png
:alt: line chart
:width: 600px
```

---

## Candlestick

The dataframe needs the columns `date`, `open`, `high`, `low` and `close` (`volume` is optional).

```python
plt.ohlc(df)
```

```{image} ../static/candlestick.png
:alt: candlestick chart
:width: 600px
```

(backend)=
### Backend

The backend is the library that draws the plot. All plots use `bokeh`, and `plt.ohlc` can also use `svelte`, which looks like TradingView:

```python
plt.ohlc(df).backend("svelte")
```

```{image} ../static/candlestick_svelte.png
:alt: candlestick chart with the svelte backend
:width: 600px
```

When [customizing](customization.md) the plot, call `.backend()` first, since it resets the style and control:

```python
plt.ohlc(df).backend("svelte").style(title="BTC_USDT_PERP")
```

---

## Marker and Label

To show trades, add a column with the signals (`1` is buy, `-1` is sell, `0` is no trade) and a column with the text:

```python
import polars as pl

trades = {4: 1, 11: -1, 13: 1, 20: -1}  # row number: signal

df = df.with_columns(
    pl.Series("trade", [trades.get(i, 0) for i in range(len(df))])
)
df = df.with_columns(
    label=pl.col("trade").replace_strict({1: "buy", -1: "sell", 0: ""})
)
```

`plt.marker` draws the signals:

```python
plt.marker(df, x="date", y="close", signal="trade")
```

```{image} ../static/marker.png
:alt: marker chart
:width: 600px
```

`plt.label` writes the text:

```python
plt.label(df, x="date", y="close", text="label")
```

```{image} ../static/label.png
:alt: label chart
:width: 600px
```

---

## Overlay

Use `*` to draw them on top of the candlestick. Without `y`, buys are placed below the candle and sells above it, and `text` adds the labels:

```python
plt.ohlc(df) * plt.marker(df, x="date", signal="trade", text="label")
```

```{image} ../static/overlay.png
:alt: candlestick chart with buy and sell markers
:width: 600px
```

```{tip}
See [Overlay](overlay.md) for more ways to combine plots.
```

```{note}
See the [Gallery](gallery.md) for all plots.
```
