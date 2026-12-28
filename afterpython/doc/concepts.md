# Concepts

## A Plot Is Lazy

`plt.ohlc(df)` doesn't draw anything yet. It returns a plot object that remembers your settings, so you can chain them in any order (except [`.backend()`](backend.md), which goes first):

```python
import pfund_plot as plt

plot = plt.ohlc(df).style(title="BTC_USDT_PERP").control(num_data=10)
```

It is only drawn when it is needed: when you show it, combine it with other plots, or use one of the fields below.

`df` is the dataframe from the [quickstart](quickstart.md).

---

## What's Inside a Plot

When a plot is drawn, it is built in layers, each one wrapping the one before:

```text
.component            what you see: the chart + its widgets
├── .pane             the chart, as a Panel object
│   └── .plot         the chart, as made by the plotting library
└── .widgets          the date range slider etc.
```

| Field | What it is | Use it to |
| --- | --- | --- |
| `.component` | [Panel](https://panel.holoviz.org) object of the chart and its widgets | put the plot [in your own Panel app](interoperability.md#panel-app) |
| `.figure` | [Bokeh](https://docs.bokeh.org) figure of the chart, without widgets | [change anything in the chart](customization.md#advanced-customization) |
| `.plot` | [HoloViews](https://holoviews.org) object of the chart | inspect it, use [`.opts()`](customization.md#advanced-customization) to change it |
| `.pane` | Panel object of the chart, without widgets | put only the chart in your own Panel app |
| `.df` | the dataframe you passed in | get the data back |

`.component` and `.figure` are the ones you are most likely to need.

```{tip}
The types above are for the `bokeh` backend. With `svelte`, `.plot` is an [anywidget](https://anywidget.dev) and there is no `.figure`. For a wrapped figure, e.g. `plt.plotly(fig)`, both `.plot` and `.figure` are the figure itself.
```
