# Backend

The backend is the library that draws the plot. `pfund-plot` is a layer on top of many of them: Bokeh, Plotly, Altair, Matplotlib, and even [JavaScript charts](#javascript-world). Each plot comes with a default backend, and some let you switch to another.

`df` below is the dataframe from the [quickstart](quickstart.md).

---

## Supported Backends

To see which backends a plot supports, call `.get_supported_backends()` on it, without a dataframe:

```python
import pfund_plot as plt

plt.ohlc.get_supported_backends()  # bokeh and svelte
plt.line.get_supported_backends()  # bokeh
```

---

## Set the Default Backend

`plt.ohlc` uses `bokeh` by default:

```python
plt.ohlc(df)
```

```{image} ../static/candlestick.png
:alt: candlestick chart with the default bokeh backend
:width: 600px
```

To use another backend for every new `plt.ohlc`, set it as the default:

```python
plt.ohlc.set_backend("svelte")
```

This is only for `plt.ohlc`, other plots keep their own default. Call it before `plt.ohlc.set_style()` and `plt.ohlc.set_control()`, since it resets [those defaults](customization.md#set-defaults) too.

---

## Switch the Backend

To change the backend of one plot only, use `.backend()`. Call it before [`.style()` and `.control()`](customization.md), since it resets them:

```python
plt.ohlc(df).backend("svelte")
```

```{image} ../static/candlestick_svelte.png
:alt: candlestick chart with the svelte backend
:width: 600px
```

Same data, same line of Python, but a very different chart. If it looks familiar, that's because it is TradingView's chart, and it isn't written in Python at all.

---

(javascript-world)=
## Tapping into the JavaScript World

The chart above is [Lightweight Charts](https://github.com/tradingview/lightweight-charts), TradingView's JavaScript library. Many of the best interactive charts are written in JavaScript, out of reach for most Python developers. The `svelte` backend brings them to Python.

You don't need to know JavaScript or install Node.js, the charts come pre-built with `pfund-plot`. `.style()`, `.control()`, the widgets and [layouts](layout.md) work as usual, only [overlays](overlay.md) (`*`) are not supported.

```{tip}
TradingView is only the start, any JavaScript chart can be added this way. Missing your favorite one? See [how to add it](CONTRIBUTING.md#javascript-charts).
```
