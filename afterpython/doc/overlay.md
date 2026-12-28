# Overlay

`*` draws plots on top of each other in the same chart. The first plot is the base: its title, axis labels and height are used.

`df` below is the dataframe from the [quickstart](quickstart.md), including the `trade` and `label` columns.

```python
import polars as pl
import pfund_plot as plt
```

---

## Lines on a Candlestick

```python
df = df.with_columns(
    pl.col("close").rolling_mean(3).alias("sma_3"),
    pl.col("close").rolling_mean(8).alias("sma_8"),
)

(
    plt.ohlc(df)
    * plt.line(df, x="date", y="sma_3").style(color="orange")
    * plt.line(df, x="date", y="sma_8").style(color="steelblue")
)
```

```{image} ../static/overlay_lines.png
:alt: candlestick chart with moving averages
:width: 600px
```

---

## Buy and Sell Signals

```python
plt.ohlc(df) * plt.marker(df, x="date", signal="trade", text="label")
```

```{image} ../static/overlay.png
:alt: candlestick chart with buy and sell markers
:width: 600px
```

Where the markers go depends on `y`:

| `y` | Position |
| --- | --- |
| not set | buys below the candle's low, sells above its high |
| a column, e.g. `y="close"` | exactly at that price |

Colors and shapes can be changed with `pos_color`, `neg_color`, `pos_marker` and `neg_marker`:

```python
plt.ohlc(df) * plt.marker(
    df,
    x="date",
    signal="trade",
    pos_color="blue",
    neg_color="orange",
    pos_marker="circle",
    neg_marker="diamond",
)
```

```{image} ../static/overlay_markers.png
:alt: candlestick chart with custom markers
:width: 600px
```

---

## Text Anywhere

`plt.label` writes text at any position, e.g. to point out the highest price:

```python
top = df.filter(pl.col("high") == pl.col("high").max()).with_columns(
    pl.lit("highest").alias("note"),
    (pl.col("high") + 100).alias("note_y"),  # a bit above the candle
)

plt.ohlc(df) * plt.label(
    top, x="date", y="note_y", text="note"
).style(color="purple")
```

```{image} ../static/overlay_label.png
:alt: candlestick chart with a text label
:width: 600px
```

---

## Two Y-Axes

Prices and volumes have very different scales. Use `.opts(multi_y=True)` on the overlay to give each plot its own y-axis:

```python
volume = plt.bar(df, x="date", y="volume")
price = plt.line(df, x="date", y="close").style(color="orange")

(volume * price).opts(multi_y=True)
```

```{warning}
Don't use `multi_y` with `plt.ohlc`: the candles' bodies and wicks get separate y-axes, so they no longer line up. Put the volume [below the candlestick](layout.md#column) instead.
```

See [HoloViews Options](customization.md#advanced-customization) for more about `.opts()`.

```{tip} Good to Know
- All plots must use the same backend and mode. The `svelte` backend doesn't support overlays.
- The date range slider controls all the plots together.
- Streaming and non-streaming plots can't be mixed.
- Combine plots before showing them, a plot that is already rendered can't be used in an overlay.
```
