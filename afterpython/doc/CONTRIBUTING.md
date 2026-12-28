# CONTRIBUTING

`pfund-plot` is a **meta-plotting library**: one API for financial charts, on top of many plotting libraries. The most valuable way to contribute is to add a new plot.

---

## Plot Ideas

Have an idea for a plot that would be useful to the trading community?

1. Open an [issue](https://github.com/PFund-Software-Ltd/pfund-plot/issues) with `[Feat]` in the title. A sketch, a screenshot or a link to an example helps a lot.
2. If you want to build it yourself, say so in the issue, so that we can agree on it before you start.
3. Open a [pull request](https://github.com/PFund-Software-Ltd/pfund-plot/pulls) that links to the issue.

---

## Development Setup

Install [pixi](https://pixi.sh), then:

```bash
git clone https://github.com/PFund-Software-Ltd/pfund-plot.git
cd pfund-plot
pixi install
```

---

(adding-a-plot)=
## Adding a Plot

### 1. Pick a plotting backend

The backend is the library that draws the plot. Pick the one you know best, or the one that draws your plot best:

| Backend | Your code returns | Zooming, widgets and streaming |
| --- | --- | --- |
| `bokeh` | a [hvPlot](https://hvplot.holoviz.org/) or [HoloViews](https://holoviews.org/) plot | can use `pfund-plot`'s date range slider, streaming and overlays (`*`) |
| `plotly` | a Plotly figure | only what the library has built in |
| `altair` | an Altair chart | only what the library has built in |
| `matplotlib` | a Matplotlib figure | only what the library has built in |

For a chart written in JavaScript, see [JavaScript Charts](#javascript-charts).

### 2. Write the plot

As an example, let's add `plt.histogram(df, x="price")` using `plotly`. Create a folder named after the plot, with one file named after the backend:

```text
src/pfund_plot/plots/histogram/
├── __init__.py     # the plot's class
└── plotly.py       # the code that draws it
```

`plotly.py` has three functions: `style()` and `control()` define the options and their defaults, and `plot()` draws the figure:

```python
# src/pfund_plot/plots/histogram/plotly.py
def style(title: str = "Histogram", color: str = "steelblue", height: int = 280):
    return locals()


def control(bins: int = 20):
    return locals()


def plot(df, style, control, x=None, y=None, **kwargs):
    import plotly.express as px

    return px.histogram(
        df.to_native(),
        x=x,
        nbins=control["bins"],
        title=style["title"],
        height=style["height"],
        color_discrete_sequence=[style["color"]],
    )
```

`df` is a [Narwhals](https://github.com/narwhals-dev/narwhals) dataframe, so your code works with pandas, polars and dask. Use its functions to change the data, and `df.to_native()` to get a regular dataframe for your plotting library.

`__init__.py` connects these functions to the plot:

```python
# src/pfund_plot/plots/histogram/__init__.py
from pfund_plot.enums import PlottingBackend
from pfund_plot.plots.plot import BasePlot


class HistogramStyle:
    from pfund_plot.plots.histogram.plotly import style as plotly


class HistogramControl:
    from pfund_plot.plots.histogram.plotly import control as plotly


class Histogram(BasePlot):
    SUPPORTED_BACKENDS = [PlottingBackend.plotly]
    style = HistogramStyle
    control = HistogramControl
```

```{note}
The names must match: the class `Histogram` looks for its code in `plots/histogram/`, and the backend `plotly` in `plotly.py`.
```

### 3. Add it to `plt`

In `src/pfund_plot/__init__.py`, add `"histogram"` to `__all__`, and this to `__getattr__()`:

```python
    elif name == "histogram":
        from pfund_plot.plots.histogram import Histogram

        return Histogram
```

It now works like any other plot:

```python
plt.histogram(df, x="price").style(color="orange").control(bins=50).show()
```

### 4. Check it in the gallery

Add your plot to the gallery, then open it and check that all the plots look right:

```bash
pixi run plt gallery
```

For a `bokeh` example with a date range slider and streaming, see `src/pfund_plot/plots/line/`.

---

(javascript-charts)=
## JavaScript Charts

Some charts are better in JavaScript than in any Python library, e.g. TradingView's [Lightweight Charts](https://github.com/tradingview/lightweight-charts), used by `plt.ohlc(df).backend("svelte")`. They live in `js-tap/` as [Svelte](https://svelte.dev/) components, and are loaded in Python with [anywidget](https://anywidget.dev/). They are pre-built when `pfund-plot` is released, so users don't need Node.js.

You can improve the existing candlestick chart, or add a new chart by following the same steps it uses:

1. **The chart**, in `js-tap/src/`: a Svelte component that gets its data and options as props. It knows nothing about Python. See `lightweight-charts/Candlestick.svelte`.
2. **The wrapper**, in `js-tap/src/components/<name>/`: passes the data and options from Python to the chart. Every folder here with an `index.ts` is built automatically. See `components/candlestick/`.
3. **The Python side**, in `src/pfund_plot/plots/<plot>/svelte.py`: the same three functions as [any other plot](#adding-a-plot), but `plot()` returns the widget. See `plots/candlestick/svelte.py`.

Node.js and pnpm are already installed by pixi. Install the JavaScript packages once, then rebuild the charts on every save:

```bash
cd js-tap
pixi run pnpm install
pixi run js-watch
```

---

## Other Ways to Contribute

- Reporting bugs in [GitHub Issues](https://github.com/PFund-Software-Ltd/pfund-plot/issues)
- Asking questions and sharing feedback in [GitHub Discussions](https://github.com/PFund-Software-Ltd/pfund-plot/discussions)
