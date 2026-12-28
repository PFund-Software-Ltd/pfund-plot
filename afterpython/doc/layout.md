# Layout

| | |
| --- | --- |
| [Row](#row) | `plot1 + plot2` |
| [Column](#column) | `plot1 \| plot2` |
| [Tabs](#tabs) | `plt.tabs(plot1, plot2)` |
| [Layout](#plt-layout) | `plt.layout(plot1, plot2)` |

All of them also accept [figures from other libraries](#mix-libraries), e.g. Plotly and Matplotlib.

To draw plots on top of each other in the same chart, see [Overlay](overlay.md).

`df` below is the dataframe from the [quickstart](quickstart.md).

```python
import pfund_plot as plt

candlestick = plt.ohlc(df)
line = plt.line(df, x="date", y="close")
volume = plt.bar(df, x="date", y="volume")
```

---

(row)=
## Row

```python
candlestick + line
```

```{image} ../static/layout_row.png
:alt: candlestick chart next to a line chart
:width: 700px
```

---

(column)=
## Column

```python
candlestick | volume
```

```{image} ../static/layout_column.png
:alt: candlestick chart above a volume chart
:width: 600px
```

Rows and columns can be mixed:

```python
(candlestick + line) | volume
```

---

(tabs)=
## Tabs

```python
plt.tabs(candlestick, line, volume)
```

```{image} ../static/layout_tabs.png
:alt: candlestick, line and volume charts in tabs
:width: 600px
```

Change them with `.control()`:

| Option | Description | Default |
| --- | --- | --- |
| `position` | where the tabs are: `"above"`, `"below"`, `"left"` or `"right"` | `"above"` |
| `closable` | tabs can be closed | `False` |
| `dynamic` | only load the open tab | `False` |
| `linked_axes` | zooming one plot zooms the others | `True` |

```python
plt.tabs(candlestick, line).control(position="left")
```

---

(plt-layout)=
## Layout

`plt.layout` puts the plots in a grid. They can be dragged around and resized. It opens in the browser by default, even from a notebook.

```python
plt.layout(candlestick, line, volume)
```

To choose the position and size of each plot, use `plot[rows, columns]`. The grid has 12 columns:

```python
plt.layout(
    candlestick[0, 0:12],  # top, full width
    line[1, 0:6],  # bottom left
    volume[1, 6:12],  # bottom right
)
```

```{image} ../static/layout.png
:alt: layout with a candlestick, a line and a volume chart
:width: 700px
```

Tabs can go inside a layout:

```python
plt.layout(
    plt.tabs(candlestick, line),
    volume,
)
```

Change it with `.control()`:

| Option | Description | Default |
| --- | --- | --- |
| `num_cols` | plots per row, when no positions are given | `3` |
| `allow_drag` | plots can be dragged | `True` |
| `allow_resize` | plots can be resized | `True` |
| `linked_axes` | zooming one plot zooms the others | `True` |

---

(mix-libraries)=
## Mix Libraries

Figures from Plotly, Altair, Matplotlib, Bokeh and HoloViews can be used directly, no conversion needed:

```python
import plotly.express as px

plotly_fig = px.line(df, x="date", y="close", height=400)

candlestick + plotly_fig
```

```{image} ../static/interoperability.png
:alt: candlestick chart next to a plotly chart
:width: 700px
```

It works the same everywhere:

```python
candlestick | plotly_fig
plt.tabs(candlestick, plotly_fig)
plt.layout(candlestick, plotly_fig)
```

Text works too, and is shown as Markdown:

```python
"# BTC_USDT_PERP" | candlestick
```

Wrap the figure, e.g. `plt.plotly(plotly_fig)`, when you need to:

- choose its position in `plt.layout`: `plt.plotly(plotly_fig)[0, 0:6]`
- change its size: `plt.plotly(plotly_fig, sizing_mode="stretch_width")`
- put an Altair chart first: `plt.altair(altair_fig) + candlestick`

See [Interoperability](interoperability.md) for the wrapper of each library.

```{tip} Good to Know
- Give a position to all plots in `plt.layout`, or to none.
- If dropdowns or buttons don't react in `plt.layout`, use `.control(allow_drag=False)`.
- When mixing streaming and non-streaming plots, use `.control(linked_axes=False)`, otherwise the non-streaming ones may look empty.
```
