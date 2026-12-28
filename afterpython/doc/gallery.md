# Gallery

`df` is the dataframe from the [quickstart](quickstart.md), including the `trade` and `label` columns.

```python
import pfund_plot as plt
```

---

## Candlestick

```python
plt.ohlc(df)
```

```{image} ../static/candlestick.png
:alt: Candlestick chart
:width: 600px
```

---

## Candlestick (svelte)

```python
plt.ohlc(df).backend("svelte")
```

```{image} ../static/candlestick_svelte.png
:alt: Candlestick (svelte) chart
:width: 600px
```

---

## Line

```python
plt.line(df, x="date", y="close")
```

```{image} ../static/line.png
:alt: Line chart
:width: 600px
```

---

## Area

```python
plt.area(df, x="date", y="volume")
```

```{image} ../static/area.png
:alt: Area chart
:width: 600px
```

---

## Bar

```python
plt.bar(df, x="date", y="volume")
```

```{image} ../static/bar.png
:alt: Bar chart
:width: 600px
```

---

## Scatter

```python
plt.scatter(df, x="open", y="close")
```

```{image} ../static/scatter.png
:alt: Scatter chart
:width: 600px
```

---

## Marker

```python
plt.marker(df, x="date", y="close", signal="trade")
```

```{image} ../static/marker.png
:alt: Marker chart
:width: 600px
```

---

## Label

```python
plt.label(df, x="date", y="close", text="label")
```

```{image} ../static/label.png
:alt: Label chart
:width: 600px
```

---

## Overlay

```python
plt.ohlc(df) * plt.marker(df, x="date", signal="trade", text="label")
```

```{image} ../static/overlay.png
:alt: Overlay chart
:width: 600px
```

```{tip}
Charts made with plotly, altair and others work too, see [Interoperability](interoperability.md).
```
