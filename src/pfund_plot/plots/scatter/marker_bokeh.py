from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from holoviews import Labels
    from holoviews.core.overlay import Overlay

import narwhals as nw

from pfund_plot.enums import PlottingBackend
from pfund_plot.plots.scatter.bokeh import (
    plot as scatter_plot,
    style as scatter_style,
)

__all__ = ["plot", "style"]


# Bokeh's scatter markers can't be shifted by a number of pixels but text can, so draw the markers as text
MARKER_SYMBOLS = {
    "circle": "●",
    "square": "■",
    "triangle_up": "▲",
    "triangle_down": "▼",
    "diamond": "◆",
    "cross": "✚",
    "x": "✖",
    "star": "★",
}
SYMBOL_SCALE = 1.3  # a symbol is smaller than its font size
GAP = 5  # px, between the candle, the marker and the text
TEXT_FONT_SIZE = 11  # px
X_PADDING = 0.1  # same as holoviews' default
FRAME_HEIGHT = (
    115  # px, roughly what the title, axis and axis label take from the figure
)


def style(title: str = "Marker", **kwargs: Any) -> dict[str, Any]:
    """Same as the style of plt.scatter, except for the default title."""
    return scatter_style(title=title, **kwargs)


def _get_y_padding(height: int, pixels: float) -> float:
    """Return the padding, as a fraction of the data range, that leaves a number of pixels above and below the data."""
    # at most a third of the plot area on each side, so that the candles stay visible in a tiny figure
    plot_height = max(height - FRAME_HEIGHT, pixels * 3)
    return pixels / (plot_height - 2 * pixels)


def _create_labels(
    df: nw.DataFrame[Any],
    x: str,
    y: str,
    text: str,
    y_offset: float,
    font_size: float,
    opacity: float,
    y_padding: float,
    hover_cols: list[str] | None = None,
    **opts: Any,
) -> Labels:
    """Draw the text column at (x, y), shifted vertically by a number of pixels.

    Args:
        y_offset: positive is downwards. Being in pixels, it is the same at every zoom level.
        y_padding: extra room above and below the data, so that the outermost labels are not cut off.
        hover_cols: columns shown in the hover tooltip, no tooltip if None.
    """
    import holoviews as hv

    from pfund_plot.utils.bokeh import create_bundled_hover_tool

    def shift(plot: Any, _element: Any) -> None:
        plot.handles["glyph"].y_offset = y_offset

    # the first value dimension is the text to draw
    vdims = list(dict.fromkeys([text, *(hover_cols or [])]))
    vdims = [col for col in vdims if col not in (x, y)]
    if hover_cols:
        opts["tools"] = [create_bundled_hover_tool(df, x, hover_cols)]
    return hv.Labels(
        {col: df[col].to_numpy() for col in [x, y, *vdims]},
        kdims=[x, y],
        vdims=vdims,
    ).opts(
        hooks=[shift],
        text_align="center",
        text_baseline="top" if y_offset > 0 else "bottom",
        text_font_size=f"{font_size}px",
        text_alpha=opacity,
        padding=(X_PADDING, y_padding),
        **opts,
    )


def plot(
    df: nw.DataFrame[Any],
    style: dict[str, Any],
    control: dict[str, Any],
    x: str,
    y: str | None = None,
    signal: str | None = None,
    text: str | None = None,
    **kwargs: Any,
) -> Overlay:
    """Draw positive signals below and negative signals above.

    If y is None, the markers are placed below the candle's low or above its high,
    otherwise they are placed at y and only their text is shifted.
    """
    import hvplot

    _ = hvplot.extension(PlottingBackend.bokeh)

    is_beside_candle = y is None
    signal_col = cast("str", signal or y)
    size = style["size"]
    if not isinstance(size, (int, float)) and (is_beside_candle or text):
        raise ValueError(
            "size must be a number when 'y' is not provided or 'text' is used"
        )

    if signal is not None:
        # 0 or empty means there is no signal, e.g. a strategy that outputs 1, 0 and -1
        value = nw.col(signal).cast(nw.Float64)
        df = df.filter((value != 0) & ~value.is_nan())

    layers: list[Any] = []
    if not is_beside_candle:
        layers.append(scatter_plot(df, style, control, x=x, y=y, **kwargs))
        if text is None:
            return layers[0]

    marker_size = size**0.5  # same as hvplot's scatter
    symbol_size = round(marker_size * SYMBOL_SCALE, 1)
    text_offset = GAP + (GAP + marker_size if is_beside_candle else marker_size / 2)
    y_padding = _get_y_padding(
        style["height"],
        pixels=GAP + (text_offset + TEXT_FONT_SIZE if text else GAP + symbol_size),
    )
    signals = [
        (df.filter(nw.col(signal_col) >= 0), "low", 1),
        (df.filter(nw.col(signal_col) < 0), "high", -1),
    ]
    for signal_df, price_col, direction in signals:
        y_col = price_col if y is None else y
        if is_beside_candle:
            hover_cols = [y_col, signal_col]
            if control["include_extra_cols"]:
                hover_cols += [c for c in df.columns if c != x and c[0] != "_"]
            symbols = signal_df.with_columns(
                nw.col("_marker")
                .replace_strict(MARKER_SYMBOLS, return_dtype=nw.String)
                .alias("_symbol")
            )
            layers.append(
                _create_labels(
                    symbols,
                    x,
                    y_col,
                    "_symbol",
                    y_offset=GAP * direction,
                    font_size=symbol_size,
                    opacity=style["opacity"],
                    y_padding=y_padding,
                    hover_cols=list(dict.fromkeys(hover_cols)),
                    text_color=_get_color(signal_df),
                )
            )
        if text is not None:
            layers.append(
                _create_labels(
                    signal_df,
                    x,
                    y_col,
                    text,
                    y_offset=text_offset * direction,
                    font_size=TEXT_FONT_SIZE,
                    opacity=1.0,
                    y_padding=y_padding,
                    text_color=_get_color(signal_df),
                    text_font_style="bold",
                )
            )

    import holoviews as hv

    return hv.Overlay(layers).opts(
        title=style["title"],
        xlabel=style["xlabel"],
        ylabel=style["ylabel"],
        height=style["height"],
        show_grid=style["grid"],
        responsive=True,
    )


def _get_color(df: nw.DataFrame[Any]) -> str:
    """Signals of the same direction have the same color."""
    return df["_color"][0] if df.shape[0] else "black"
