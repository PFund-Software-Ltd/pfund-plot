# pyright: reportArgumentType=false, reportOptionalMemberAccess=false, reportOptionalSubscript=false, reportCallIssue=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from collections.abc import Callable

    from narwhals.typing import IntoFrame

    from pfund_plot.enums import PlottingBackend
    from pfund_plot.typing import Control, Style

import narwhals as nw

from pfund_plot.plots.scatter import Scatter

__all__ = ["Marker"]


class MarkerStyle:
    from pfund_plot.plots.scatter.marker_bokeh import style as bokeh_style

    bokeh = bokeh_style


class Marker(Scatter):
    """Marker plot that colors points by signal direction.

    Positive signal values get one color/marker, negative values get another.
    Rows with a signal of 0 or an empty signal are not drawn.
    Without y, positive signals are placed below the candle's low and negative ones above its high.

    Args:
        data: DataFrame with marker positions
        x: Column name for x-axis position
        y: Column name for y-axis position (e.g. 'close' price).
            If None, markers are placed below 'low' or above 'high', which must be in the data.
        signal: Column whose sign determines positive/negative styling.
            If None, defaults to the y column, where 0 is drawn as positive.
        text: Column with the text shown next to each marker, below positive and above negative ones.
        pos_color: Color for positive values (default: 'green')
        neg_color: Color for negative values (default: 'red')
        pos_marker: Marker shape for positive values (default: 'triangle_up')
        neg_marker: Marker shape for negative values (default: 'triangle_down')

    Example:
        plt.marker(df, x='date', y='pnl')
        plt.ohlc(df) * plt.marker(df, x='date', signal='trade', text='label')
    """

    # don't inherit the class-level settings from Scatter, e.g. plt.scatter.set_style() shouldn't affect markers
    _style: Style | None = None
    _control: Control | None = None
    _backend: PlottingBackend | None = None
    style = MarkerStyle

    def __init__(
        self,
        data: IntoFrame,
        x: str | None = None,
        y: str | list[str] | None = None,
        signal: str | None = None,
        pos_color: str = "green",
        neg_color: str = "red",
        pos_marker: Literal[
            "circle",
            "square",
            "triangle_up",
            "triangle_down",
            "diamond",
            "cross",
            "x",
            "star",
        ] = "triangle_up",
        neg_marker: Literal[
            "circle",
            "square",
            "triangle_up",
            "triangle_down",
            "diamond",
            "cross",
            "x",
            "star",
        ] = "triangle_down",
        name: str | None = None,
        text: str | None = None,
        **reactive_params: Any,
    ):
        self._signal = signal
        self._text = text
        self._pos_color = pos_color
        self._neg_color = neg_color
        self._pos_marker = pos_marker
        self._neg_marker = neg_marker
        super().__init__(data=data, x=x, y=y, name=name, **reactive_params)
        self._plot_kwargs.update(signal=signal, text=text)

    @property
    def _plot_func(self) -> Callable[..., Any]:
        """Runs the plot function for the current backend."""
        import importlib

        module_path = f"pfund_plot.plots.scatter.marker_{self._backend}"
        module = importlib.import_module(module_path)
        return module.plot

    def _standardize_df(self, df: IntoFrame) -> nw.DataFrame[Any]:
        df: nw.DataFrame[Any] = super()._standardize_df(df)
        if self._y is None:
            if self._signal is None:
                raise ValueError("marker requires 'signal' when 'y' is not provided")
            if not {"low", "high"} <= set(df.columns):
                raise ValueError(
                    "marker requires 'y' when the data has no 'low' and 'high' columns"
                )
        if self._text is not None and self._text not in df.columns:
            raise ValueError(f"text column '{self._text}' is not in the data")
        signal_col = self._signal if self._signal else self._y
        assert signal_col is not None, "either 'signal' or 'y' must be provided"
        is_positive = nw.col(signal_col) >= 0
        df = df.with_columns(
            nw.when(is_positive)
            .then(nw.lit(self._pos_color))
            .otherwise(nw.lit(self._neg_color))
            .alias("_color"),
            nw.when(is_positive)
            .then(nw.lit(self._pos_marker))
            .otherwise(nw.lit(self._neg_marker))
            .alias("_marker"),
        )
        return df

    def _set_style(self, style: dict[str, Any] | None = None):
        super()._set_style(style)
        if self._style is not None:
            self._style["color"] = "_color"
            self._style["marker"] = "_marker"
