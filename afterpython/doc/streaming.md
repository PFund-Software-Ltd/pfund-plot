# Streaming

```{warning}
Streaming is not stable yet, it may break or change.
```

Pass a [pfeed](https://github.com/PFund-Software-Ltd/pfeed) feed to the plot instead of a dataframe, and the plot updates itself with live data. It works with `plt.ohlc`, `plt.line`, `plt.area` and `plt.bar`.

```python
import pfeed as pe
import pfund_plot as plt

feed = pe.Bybit(pipeline_mode=True).market_feed  # pipeline_mode=True is required
feed.stream(product="BTC_USDT_PERP", resolution="1s")

# in a Python script
plt.ohlc(feed).show()

# in a notebook
await plt.ohlc(feed).show_async()
```

A Python script is recommended over a notebook.

---

## Options

```python
plt.ohlc(feed).control(update_interval=1000, max_data=500).show()
```

| Option | Description | Default |
| --- | --- | --- |
| `update_interval` | how often the plot is redrawn, in milliseconds | `5000` |
| `max_data` | number of data points to keep, older ones are dropped | `None` (keep all) |
| `incremental_update` | also show the current bar before it is complete | `True` |
