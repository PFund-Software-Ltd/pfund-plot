# Widgets

Plots come with [built-in widgets](customization.md#control), e.g. a date range slider. You can also get more widgets without creating any: pass a parameter to the plot, and `pfund-plot` picks the widget that fits its value.

---

## Turn Parameters into Widgets

Pass a list, and you get a dropdown (called Select) with its items:

```python
import pfeed as pe
import pfund_plot as plt

def get_df(product, resolution):
    feed = pe.Bybit().market_feed
    result = feed.download(
        product=product,
        resolution=resolution,
        rollback_period="1d",
    )
    return result.data.collect()

plt.ohlc(
    get_df("BTC_USDT_PERP", "1h"),  # shown at first
    callback=get_df,
    product=["BTC_USDT_PERP", "ETH_USDT_PERP"],  # a dropdown
    resolution=["1h", "15m"],  # another dropdown
)
```

```{image} ../static/widgets.png
:alt: candlestick chart with dropdowns for the product and the resolution
:width: 600px
```

`product` and `resolution` are not special names, they are the arguments of your `callback`. When you choose another item, `get_df` is called with the new values, and the chart shows the dataframe it returns.

---

## Which Widget You Get

It depends on the type of the value:

| Value | Widget | Example |
| --- | --- | --- |
| list | Select (dropdown), starts with the first item | `product=["BTC_USDT_PERP", "ETH_USDT_PERP"]` |
| tuple `(min, max, start)` | slider, for integers or decimals | `window=(2, 10, 3)` |
| `True` or `False` | switch | `adjusted=True` |
| string | text input | `product="BTC_USDT_PERP"` |

If none of them fits, pass any [Panel widget](https://panel.holoviz.org/reference/index.html#widgets) and it is used as it is, e.g. `date=pn.widgets.DatePicker()`.

The callback can do anything, not only download data. Here, a slider changes the window of a moving average:

```python
import polars as pl

df = get_df("BTC_USDT_PERP", "1h")

def get_sma(window):
    return df.with_columns(sma=pl.col("close").rolling_mean(window))

plt.line(
    get_sma(3),
    x="date",
    y="sma",
    callback=get_sma,
    window=(2, 10, 3),
)
```

---

## Custom Widgets

The widgets above change the data. To let a widget change anything else, e.g. the colors, use [Panel](https://panel.holoviz.org) directly: write a function that draws the plot, and connect it to your widgets with `pn.bind`:

```python
import panel as pn

color = pn.widgets.ColorPicker(name="Up candles", value="#26a69a")
height = pn.widgets.IntSlider(name="Height", start=200, end=600, value=300)

def draw(color, height):
    return plt.ohlc(df).style(pos_color=color, height=height).component

pn.Column(color, height, pn.bind(draw, color, height))
```

When a widget changes, `draw` is called again and the new plot replaces the old one. [`.component`](concepts.md) is the plot as a Panel object, so you can place the widgets wherever you want.

```{tip} Good to Know
- The parameter names must match the callback's arguments, e.g. `product=` for `get_df(product, ...)`.
- The first dataframe should match the starting values of the widgets, since the callback is only called when a value changes.
- Widgets made from parameters can't be used with [live data](streaming.md).
- `.control(widgets=False)` removes the built-in widgets, but not the ones you add.
```
