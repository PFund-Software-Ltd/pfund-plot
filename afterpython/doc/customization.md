# Customization

| To change | Use |
| --- | --- |
| colors, titles, size | [`.style()`](#style) |
| amount of data shown, widgets, tooltip | [`.control()`](#control) |
| the charting library that draws the plot | [`.backend()`](quickstart.md#backend) |
| the same settings for every plot | [`plt.ohlc.set_style()`](#set-defaults) etc. |
| dark theme, look of the widgets | [`plt.configure()`](config.md#change-config) |
| anything not covered above | [Advanced Customization](#advanced-customization) |

`df` below is the dataframe from the [quickstart](quickstart.md).

---

(style)=
## Style

`.style()` changes how a plot looks:

```python
import pfund_plot as plt

plt.ohlc(df).style(
    title="BTC_USDT_PERP",
    ylabel="USDT",
    pos_color="#26a69a",
    neg_color="#ef5350",
    grid=False,
)
```

```{image} ../static/custom_style.png
:alt: candlestick chart with custom colors and title
:width: 600px
```

| Option | Description |
| --- | --- |
| `title`, `xlabel`, `ylabel` | title and axis labels |
| `pos_color`, `neg_color` | colors of the up and down candles |
| `bg_color` | background color, follows the theme by default |
| `grid` | show the grid |
| `height`, `width` | size of the chart in pixels, fills the available width by default |
| `total_height` | height of the chart and its widgets together |

Other plots have slightly different options, e.g. `plt.line` has one `color`. `.get_style()` shows the options of any plot and their current values:

```python
plt.line(df, x="date", y="close").get_style()
```

---

(control)=
## Control

`.control()` changes how a plot behaves:

```python
# start with the last 10 candles, the slider reveals the rest
plt.ohlc(df).control(num_data=10)

# no slider, only the chart
plt.ohlc(df).control(widgets=False)
```

| Option | Description |
| --- | --- |
| `num_data` | number of most recent data points shown at first |
| `widgets` | show the widgets, e.g. the date range slider |
| `slider_step` | step of the date range slider, in milliseconds |
| `datetime_precision` | dates in the tooltip: `"d"` (days), `"s"` (seconds) or `"ms"` (milliseconds) |

`.get_control()` shows all of them. The ones for live data are in [Streaming](streaming.md#options).

---

(set-defaults)=
## Set Defaults

To use the same settings for every new plot of a type, set them once:

```python
plt.ohlc.set_style({"height": 400, "grid": False})
plt.ohlc.set_control({"num_data": 50})

plt.ohlc(df)  # uses the settings above
```

Call them without arguments to go back to the original defaults:

```python
plt.ohlc.set_style()
plt.ohlc.set_control()
```

`plt.ohlc.set_backend("svelte")` changes the default backend. Call it first, since it resets the other defaults.

---

(advanced-customization)=
## Advanced Customization

If there is no option for what you need, change the figure itself. This only works with the `bokeh` backend.

### HoloViews Options

The plots are made with [HoloViews](https://holoviews.org). `.opts()` passes [any of its options](https://holoviews.org/user_guide/Customizing_Plots.html) to the plot, and the widgets keep working:

```python
plt.ohlc(df).opts(fontsize={"title": "20pt"}, yaxis="right")
```

### Bokeh Figure

For full control, get the [Bokeh](https://docs.bokeh.org) figure with `.figure`, change it, and wrap it with `plt.bokeh` to show it. It has no widgets:

```python
from bokeh.models import Span

fig = plt.ohlc(df).figure

# a horizontal line at the highest price
fig.add_layout(Span(location=df["high"].max(), line_color="blue", line_dash="dashed"))

plt.bokeh(fig)
```

```{image} ../static/custom_figure.png
:alt: candlestick chart with a horizontal line at the highest price
:width: 600px
```
