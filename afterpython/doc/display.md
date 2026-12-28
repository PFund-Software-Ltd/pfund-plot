# Display Modes

The same plot can be shown in three places:

| Mode | Where |
| --- | --- |
| `"notebook"` | in the notebook (Jupyter or marimo), the default there |
| `"browser"` | in a browser tab, the default in a Python script |
| `"desktop"` | in its own window |

`df` below is the dataframe from the [quickstart](quickstart.md).

```python
import pfund_plot as plt
```

---

## Notebook

The plot is shown when it is the last line of a cell:

```python
plt.ohlc(df)
```

```{warning} Using a marimo notebook in VS Code?
:class: dropdown
Interactive plots don't work in VS Code's notebooks (marimo or Jupyter), e.g. moving the date range slider doesn't update the chart. Open the notebook in the browser instead, e.g. with `marimo edit`.
```

```{tip}
Plots with live data need `await plt.ohlc(feed).show_async()` in a notebook, see [Streaming](streaming.md).
```

---

## Browser

```python
plt.ohlc(df).mode("browser").show()
```

In a Python script, `.show()` keeps running until you stop it with `Ctrl+C`.

In a notebook, it runs in the background until the notebook is closed. To stop it earlier, keep the returned thread and stop it yourself:

```python
thread = plt.ohlc(df).mode("browser").show()

# when you are done with the plot, e.g. in another cell
thread.stop()
```

---

## Desktop

```python
if __name__ == "__main__":  # needed in a Python script
    plt.ohlc(df).mode("desktop").show()
```

In a Python script, `.show()` keeps running until the window is closed.

---

## Set the Default

```python
plt.ohlc.set_mode("browser")

plt.ohlc(df)  # opens in the browser
```

This is only for `plt.ohlc`, other plots keep their own default.

---

## Web App

Browser mode is for a quick look at a plot. A web app has a fixed address, and can reload by itself while you edit the code.

1. In a Python file, end with `.servable()` instead of `.show()`:

```python
# app.py
import pandas as pd
import pfund_plot as plt

df = pd.DataFrame({
    "date": pd.date_range("2025-01-01", periods=5),
    "price": [1, 2, 3, 2, 4],
})
plt.line(df, x="date", y="price").servable()
```

2. Run the file with `plt serve` in the terminal:

```bash
plt serve app.py --show --dev
```

The plot opens at `http://localhost:5006/app`. `--show` opens the browser, and `--dev` reloads the page when you save the file. See [`plt serve`](commands.md#plt-serve) for more options.
