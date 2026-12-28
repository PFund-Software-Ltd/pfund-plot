# pyright: reportUnknownMemberType=false, reportAttributeAccessIssue=false
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal, cast

if TYPE_CHECKING:
    from narwhals.typing import IntoFrame
    from panel.io.server import Server
    from panel.io.threads import StoppableThread
    from panel.pane import Pane
    from pfeed.market.feed import MarketFeed

    from pfund_plot.enums import DisplayMode, PlottingBackend
    from pfund_plot.plots.plot import BasePlot
    from pfund_plot.typing import (
        Component,
        Control,
        Figure,
        Plot,
        RenderedResult,
        Style,
    )
    from pfund_plot.widgets.base import BaseWidget

import panel as pn
from panel.viewable import Viewable

# Panel components are transparent but their text color assumes the background of Panel's theme,
# e.g. tab names and widget labels are dark text on a dark page in marimo's dark mode.
# So draw the background too, looked up in the same order as Panel looks up its text color:
# VS Code's theme, JupyterLab's theme, then Panel's own theme.
BACKGROUND_STYLES = {
    "background-color": "var(--vscode-notebook-editorBackground, var(--jp-layout-color0, var(--panel-background-color)))"
}

# Plots stretch to fill the available height, with a minimum height computed by Panel. It only counts
# children with a known height (the figure, not the widgets), so without spare height, e.g. in a notebook,
# the widgets overflow and are covered by the plot below. So never let a plot be shorter than its content.
# ":host" is the plot itself: in notebooks, the Material UI design wraps it in a container that ignores its content.
FIT_CONTENT_STYLESHEET = """
:host,
:host > .bk-Row,
:host > .bk-Column,
:host > .bk-panel-models-layout-Column {
  min-height: max-content !important;
}
"""


class LazyRow(pn.Row):
    """A pn.Row subclass that supports + and | operators for chaining."""

    def __init__(self, *objects: Any, **params: Any):
        params.setdefault("styles", BACKGROUND_STYLES)
        params.setdefault("stylesheets", [FIT_CONTENT_STYLESHEET])
        super().__init__(*objects, **params)

    # NOTE: Panel's __add__ joins the objects of two layouts, but here "+" places other beside this row
    def __add__(self, other: Any) -> Any:
        right = other.component if isinstance(other, LazyPlot) else other
        return LazyRow(*self.objects, right)

    def __or__(self, other: LazyPlot | Viewable) -> LazyColumn:
        right = other.component if isinstance(other, LazyPlot) else other
        return LazyColumn(self, right)


class LazyColumn(pn.Column):
    """A pn.Column subclass that supports + and | operators for chaining."""

    def __init__(self, *objects: Any, **params: Any):
        params.setdefault("styles", BACKGROUND_STYLES)
        params.setdefault("stylesheets", [FIT_CONTENT_STYLESHEET])
        super().__init__(*objects, **params)

    # NOTE: Panel's __add__ joins the objects of two layouts, but here "+" places other beside this column
    def __add__(self, other: Any) -> Any:
        right = other.component if isinstance(other, LazyPlot) else other
        return LazyRow(self, right)

    def __or__(self, other: LazyPlot | Viewable) -> LazyColumn:
        right = other.component if isinstance(other, LazyPlot) else other
        return LazyColumn(*self.objects, right)


class LazyPlot:
    """Lazy plot builder that defers rendering until display.

    Enables method chaining for configuring plots:
        plt.ohlc(df).style(height=600, width=800).control(num_data=100)

    Auto-renders when displayed in notebooks or at end of scripts.
    """

    def __init__(self, plot_instance: BasePlot):
        self._plot = plot_instance
        self._grid_spec: tuple[slice, slice] | None = None

    def __getitem__(self, key: tuple[int | slice, int | slice]) -> LazyPlot:
        """Set grid position for use with plt.layout (GridStack).

        Args:
            key: A tuple of two elements (row, col) specifying the grid position.
                 Each element can be an int (single position) or slice (range).
                 Examples: [1, 3], [1:2, 3:4], [1, 3:5]

        Returns:
            Self for method chaining

        Example:
            plt.ohlc(df)[0, 0]         # single cell at row 0, col 0
            plt.ohlc(df)[0:2, 0:6]     # spans rows 0-1, cols 0-5
            plt.ohlc(df)[1, 0:3]       # row 1, cols 0-2
            plt.layout(plot1[0:1, 0:2], plot2[0:1, 2:4])
        """
        if not isinstance(key, tuple) or len(key) != 2:
            raise TypeError(
                "Grid spec must be a tuple of two elements, e.g., [1, 3] or [1:2, 3:4]"
            )
        row_spec, col_spec = key
        if not isinstance(row_spec, (int, slice)) or not isinstance(
            col_spec, (int, slice)
        ):
            raise TypeError(
                "Grid spec elements must be int or slice, e.g., [1, 3] or [1:2, 3:4]"
            )

        # Convert ints to slices for consistency
        row_slice = (
            slice(row_spec, row_spec + 1) if isinstance(row_spec, int) else row_spec
        )
        col_slice = (
            slice(col_spec, col_spec + 1) if isinstance(col_spec, int) else col_spec
        )

        self._grid_spec = (row_slice, col_slice)
        return self

    @property
    def name(self) -> str:
        return self._plot.name

    @property
    def figure(self) -> Figure:
        return self._plot.figure

    @property
    def plot(self) -> Plot | None:
        # None if there is no plot, e.g. plt.tabs() and plt.layout()
        if self._plot._plot is None:
            self._plot._create_plot()
        return self._plot._plot

    @property
    def is_streaming(self) -> bool:
        return self._plot.is_streaming()

    @property
    def widgets(self) -> Any:
        toolbox = self._plot._toolbox
        if not toolbox.widgets:
            toolbox.create_widgets()
        return toolbox.widgets

    @property
    def streaming_widgets(self) -> Any:
        toolbox = self._plot._toolbox
        if self._plot.is_streaming() and not toolbox.streaming_widgets:
            toolbox.create_widgets()
        return toolbox.streaming_widgets

    @property
    def reactive_widgets(self) -> Any:
        toolbox = self._plot._toolbox
        toolbox.create_reactive_widgets()
        return toolbox.reactive_widgets

    def opts(self, *args: Any, **kwargs: Any) -> LazyPlot:
        """Pass holoviews opts to the underlying plot.

        Example:
            candlestick.opts(multi_y=True)
            (candlestick * volume).opts(multi_y=True)
        """
        self._plot._add_opts(args, kwargs)
        return self

    @property
    def pane(self) -> Pane | None:
        # None if there is no pane, e.g. plt.tabs() and plt.layout()
        if self._plot._pane is None:
            self._plot._create_pane()
        return self._plot._pane

    @property
    def component(self) -> Component:
        self._plot._create()  # create pane+widgets+component
        return cast("Component", self._plot._component)

    @property
    def df(self) -> IntoFrame | None:
        if self._plot._df is None:
            return None
        return self._plot._df.to_native()

    @property
    def feed(self) -> MarketFeed | None:
        stream = self._plot._stream
        return stream.feed if stream is not None else None

    def style(self, **kwargs) -> LazyPlot:
        """Configure style options.

        Args:
            **kwargs: Style parameters (e.g., height, width, colors, etc.)

        Returns:
            Self for method chaining

        Example:
            plt.ohlc(df).style(height=600, width=800)
        """
        self._plot._set_style(kwargs)
        return self

    def get_style(self) -> Style | None:
        return self._plot._style

    def control(self, **kwargs) -> LazyPlot:
        """Configure control options.

        Args:
            **kwargs: Control parameters (e.g., num_data, etc.)

        Returns:
            Self for method chaining

        Example:
            plt.ohlc(df).control(num_data=100)
        """
        self._plot._set_control(kwargs)
        return self

    def get_control(self) -> Control | None:
        return self._plot._control

    def backend(self, backend: PlottingBackend | str) -> LazyPlot:
        """Override backend for this plot only.

        Args:
            backend: Backend to use ('bokeh' or 'svelte')

        Returns:
            Self for method chaining

        Example:
            plt.ohlc(df).backend('svelte').show()
        """
        self._plot._set_backend(backend)
        return self

    def get_backend(self) -> PlottingBackend:
        assert self._plot._backend is not None, "backend is not set"
        return self._plot._backend

    def mode(
        self, mode: DisplayMode | Literal["notebook", "browser", "desktop"]
    ) -> LazyPlot:
        """Override display mode for this plot only.

        Args:
            mode: Display mode ('notebook', 'browser', or 'desktop')

        Returns:
            Self for method chaining

        Example:
            plt.ohlc(df).mode('browser').show()
        """
        self._plot._set_mode(mode)
        return self

    def get_mode(self) -> DisplayMode:
        assert self._plot._mode is not None, "mode is not set"
        return self._plot._mode

    def remove_widgets(self, *WidgetClasses: type[BaseWidget]) -> LazyPlot:
        """Remove widgets from the plot.

        Args:
            *WidgetClasses: The widget classes to remove.

        Returns:
            Self for method chaining
        """
        self._plot._toolbox.remove(*WidgetClasses)
        return self

    def _get_existing_server(self) -> StoppableThread | Server | None:
        renderer = self._plot._renderer
        server = renderer.server
        # server is already running, return it
        # happens when in notebook envs, somehow _repr_mimebundle_ and _repr_html_ are called multiple times automatically
        # e.g. plt.ohlc(df).mode('browser')
        if server is not None:
            return server
        return None

    def show(self) -> Server | RenderedResult:
        """Explicitly render and display the plot.

        Returns:
            The rendered plot output
        """
        if self._plot.is_streaming() and self._plot.is_in_notebook_mode():
            raise RuntimeError(
                "Cannot render streaming plot in synchronous mode, use show_async() instead."
            )
        if server := self._get_existing_server():
            return server
        return self._plot._render_sync()

    async def show_async(self) -> Server | RenderedResult:
        if server := self._get_existing_server():
            return server
        return await self._plot._render_async()

    def servable(self, title: str | None = None) -> Component:
        """Mark the plot as servable for use with `panel serve` CLI.

        Use this when running with: panel serve myfile.py --show --autoreload

        Args:
            title: Optional title for the browser tab

        Returns:
            The servable component

        Example:
            fig = plt.ohlc(df).backend('bokeh')
            fig.servable()
        """
        component = self.component
        if not isinstance(component, Viewable):
            raise TypeError(
                f"{type(component).__name__} can't be served by Panel, only Panel components can"
            )
        return component.servable(title=title)

    def _repr_mimebundle_(self, include=None, exclude=None) -> dict[str, Any]:
        """Auto-render in Jupyter/IPython notebooks.

        This magic method is called when the object is the last expression
        in a notebook cell, enabling auto-display without explicit render().
        """
        result = self.show()
        repr_mimebundle = getattr(result, "_repr_mimebundle_", None)
        if repr_mimebundle is not None:
            return repr_mimebundle(include, exclude)
        return {}

    def _repr_html_(self) -> str | None:
        """Fallback HTML representation for notebooks."""
        result = self.show()
        repr_html = getattr(result, "_repr_html_", None)
        if repr_html is not None:
            return repr_html()
        return None

    def __add__(self, other: LazyPlot | Viewable) -> LazyRow:
        """Combine plots horizontally using + operator.

        Args:
            other: Another LazyPlot, Panel component, or any Panel-compatible object

        Returns:
            LazyRow containing the combined components

        Example:
            plot1 + plot2  # Side by side
            plot1 + plot2 + plot3  # Three plots in a row
            plot1 + some_widget  # LazyPlot with a widget
        """
        left = self.component
        right = other.component if isinstance(other, LazyPlot) else other
        return LazyRow(left, right)

    def __radd__(self, other: Viewable) -> LazyRow:
        """Support reverse addition (when left operand doesn't support +)."""
        return LazyRow(other, self.component)

    def __mul__(self, other: LazyPlot) -> LazyPlot:
        """Overlay another plot or overlay layer onto this plot using * operator.

        Returns a new LazyPlot with the overlay appended, leaving the original unchanged.
        This allows reuse: plot * marker1 and plot * marker2 are independent.

        Args:
            other: A LazyPlot to composite onto this plot

        Returns:
            A new LazyPlot with the overlay added

        Example:
            candlestick * markers      # overlay markers on candlestick
            candlestick * volume_bars  # overlay volume on candlestick
        """
        from copy import deepcopy

        if not isinstance(other, LazyPlot):
            raise TypeError(f"Cannot overlay {type(other).__name__} onto a plot.")

        other_plot = other._plot
        current_plot = self._plot
        if other_plot.is_streaming() != current_plot.is_streaming():
            raise RuntimeError(
                "Cannot overlay a streaming plot with a non-streaming plot."
            )
        if other_plot._backend != current_plot._backend:
            raise RuntimeError("Cannot overlay plots with different backends.")
        if other_plot._mode != current_plot._mode:
            raise RuntimeError("Cannot overlay plots with different modes.")
        # NOTE: deepcopy both plots so the originals are not mutated —
        # conceptually the result is a new plot instance that carries its own _overlays list.
        # The overlay must also be cloned so that _parent_plot doesn't get shared
        # when the same overlay is reused across multiple compositions.
        try:
            cloned_plot = deepcopy(self._plot)
            cloned_plot._add_overlay(deepcopy(other._plot))
        except (RuntimeError, AttributeError, TypeError) as e:
            raise RuntimeError(
                "Cannot overlay a plot that has already been rendered. "
                + "Bokeh objects cannot be copied after rendering. "
                + "Create fresh plots for the overlay instead, e.g. plt.ohlc(df) * plt.label(df, ...)"
            ) from e
        return LazyPlot(cloned_plot)

    def __or__(self, other: LazyPlot | Viewable) -> LazyColumn:
        """Stack plots vertically using | operator.

        Args:
            other: Another LazyPlot, Panel component, or any Panel-compatible object

        Returns:
            LazyColumn containing the stacked components

        Example:
            plot1 | plot2  # Vertically stacked
            plot1 | plot2 | plot3  # Three plots stacked
            plot1 | "Some text label"  # LazyPlot with text below
        """
        top = self.component
        bottom = other.component if isinstance(other, LazyPlot) else other
        return LazyColumn(top, bottom)

    def __ror__(self, other: Viewable) -> LazyColumn:
        """Support reverse or (when left operand doesn't support |)."""
        return LazyColumn(other, self.component)
