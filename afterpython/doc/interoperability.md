# Interoperability

Already have a favorite plotting library? Keep using it. Create the figure as usual, then:

- to put it next to other plots, use it as it is: `plt.ohlc(df) + fig`, see [Layout](layout.md#mix-libraries)
- to show it in the browser or a desktop window, or to choose its position in `plt.layout`, wrap it with `pfund-plot`

```python
import pfund_plot as plt
```

| Library | Wrapper |
| --- | --- |
| [Plotly](https://plotly.com/python) | `plt.plotly(fig)` |
| [Altair](https://altair-viz.github.io) | `plt.altair(fig)` or `plt.vega(fig)` |
| [Matplotlib](https://matplotlib.org) | `plt.matplotlib(fig)` or `plt.mpl(fig)` |
| [Bokeh](https://bokeh.org) | `plt.bokeh(fig)` |
| [HoloViews](https://holoviews.org) | `plt.holoviews(fig)` or `plt.hv(fig)` |
| [Panel](https://panel.holoviz.org) | `plt.panel(component)` |

`df` below is the dataframe from the [quickstart](quickstart.md).

---

## Show It Anywhere

A wrapped figure has the same [display modes](display.md) as other plots:

```python
import plotly.express as px

plotly_fig = px.line(df, x="date", y="close", height=400)

plt.plotly(plotly_fig).mode("browser").show()
plt.plotly(plotly_fig).mode("desktop").show()
```

---

(panel-app)=
## Use in a Panel App

`.component` gives you the plot with its widgets as a [Panel](https://panel.holoviz.org) object, to put in your own Panel app. Figures from other libraries go in as they are:

```python
import panel as pn

pn.Column(
    "# My Dashboard",
    pn.Row(plt.ohlc(df).component, plotly_fig),
)
```

---

## Examples

### Plotly

```python
import plotly.express as px

plotly_fig = px.line(df, x="date", y="close")
plt.plotly(plotly_fig)
```

```{image} ../static/plotly.png
:alt: Plotly chart
:width: 600px
```

### Altair

```python
import altair as alt

altair_fig = alt.Chart(df).mark_line().encode(
    x="date:T",
    y=alt.Y("close:Q").scale(zero=False),
).properties(width=600)
plt.altair(altair_fig)
```

```{image} ../static/altair.png
:alt: Altair chart
:width: 600px
```

### Matplotlib

```python
import matplotlib.pyplot as mpl

mpl_fig, ax = mpl.subplots(figsize=(8, 4))
ax.plot(df["date"], df["close"])
plt.matplotlib(mpl_fig, width=700)
```

```{image} ../static/matplotlib.png
:alt: Matplotlib chart
:width: 600px
```

### Bokeh

```python
from bokeh.plotting import figure

bokeh_fig = figure(x_axis_type="datetime", width=700, height=350)
bokeh_fig.line(df["date"], df["close"])
plt.bokeh(bokeh_fig)
```

```{image} ../static/bokeh.png
:alt: Bokeh chart
:width: 600px
```

### HoloViews

```python
import holoviews as hv

hv_fig = hv.Curve(df, "date", "close").opts(width=700, height=350)
plt.holoviews(hv_fig)
```

```{image} ../static/holoviews.png
:alt: HoloViews chart
:width: 600px
```

```{tip} Good to Know
- The figure is shown as it is: `.style()` and `.control()` have no effect, style it with its own library.
- Wrapped figures can't be used in an [overlay](overlay.md) (`*`).
- Extra arguments are passed to the [Panel pane](https://panel.holoviz.org/reference/index.html#panes) showing the figure, e.g. `width`, `height` and `sizing_mode`.
```
