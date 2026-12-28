# Customization

| To change | Use |
| --- | --- |
| colors, titles, size | [`.style()`](#style) |
| built-in widgets, tooltip | [`.control()`](#control) |
| more widgets, e.g. a dropdown | [Widgets](widgets.md) |
| the charting library that draws the plot | [`.backend()`](backend.md) |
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

Each plot can come with built-in widgets to explore its data. `.control()` sets the options of these widgets, and other options that control the plot, e.g. what its tooltip shows.

### Built-in Widgets

Which widgets a plot has depends on the plot. The most common one is the date range slider, which chooses the period to show:

```python
# start with the last 10 candles, move the slider to see the rest
plt.ohlc(df).control(num_data=10)
```

| Option | Description | Default |
| --- | --- | --- |
| `widgets` | show the built-in widgets | `True` |
| `num_data` | date range slider: number of most recent data points shown at first | `150` for `plt.ohlc`, all for other plots |
| `slider_step` | date range slider: how far it moves in one step, in milliseconds | 5 data points |

To remove all built-in widgets and only show the chart:

```python
plt.ohlc(df).control(widgets=False)
```

To get more widgets, e.g. a dropdown to choose the product, just pass a list, see [Widgets](widgets.md).

### Other Options

```python
# show only the day in the tooltip, not the time
plt.ohlc(df).control(datetime_precision="d")
```

| Option | Description | Default |
| --- | --- | --- |
| `datetime_precision` | dates in the tooltip: `"d"` (days), `"s"` (seconds) or `"ms"` (milliseconds) | `"s"` |
| `linked_axes` | zooming one plot also zooms the plots shown with it | `True` |

The options for live data, e.g. how often the chart is redrawn, are in [Streaming](streaming.md#options).

Not every plot has every option, `.get_control()` shows the ones it has and their current values:

```python
plt.line(df, x="date", y="close").get_control()
```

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

If there is no option for what you need, change the figure itself. HoloViews options and the Bokeh figure only work with the `bokeh` backend.

### HoloViews Options

The plots are made with [HoloViews](https://holoviews.org). `.opts()` passes [any of its options](https://holoviews.org/user_guide/Customizing_Plots.html) to the plot, and the widgets keep working:

```python
plt.ohlc(df).opts(fontsize={"title": "20pt"}, yaxis="right")
```

For example, to rotate the dates of a line chart and make the line dashed:

```python
plt.line(df, x="date", y="close").opts(xrotation=45, line_dash="dashed")
```

To list all the options, show a plot first (this loads them), then look up its HoloViews element, e.g. `Curve` for `plt.line` and `Overlay` for `plt.ohlc`:

```python
import holoviews as hv

help(hv.opts.Curve)
```

If you misspell an option, the error suggests similar ones.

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

### CSS

To style the area around the chart, set CSS on the plot's [`.component`](concepts.md), which holds the chart and its widgets:

```python
plot = plt.ohlc(df)
plot.component.styles = {"background": "lightgray", "border-radius": "8px"}

plot
```

This doesn't change the chart itself, use `.style(bg_color=...)` for its background.
