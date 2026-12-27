# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportPrivateUsage=false
from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, cast

if TYPE_CHECKING:
    import narwhals as nw
    from anywidget import AnyWidget
    from holoviews.streams import Pipe
    from panel.pane import Pane

    from pfund_plot.plots.plot import BasePlot
    from pfund_plot.typing import Figure

import panel as pn

from pfund_plot.enums import PlottingBackend


class BaseCanvas:
    """How one plotting backend shows and updates the chart of a plot.

    To add a backend, subclass it and add the subclass to CANVASES.
    """

    def __init__(self, plot: BasePlot):
        self._plot = plot

    def get_figure(self) -> Figure:
        """Return the figure object of the underlying plotting library."""
        raise ValueError(f"Unsupported backend: {self._plot._backend}")

    def create_pane(self, df: nw.DataFrame[Any] | None) -> Pane | None:
        """Create the pane that shows the chart.

        Args:
            df: the data shown initially
        """
        raise NotImplementedError

    def update(self, df: nw.DataFrame[Any]) -> None:
        """Show the new data in the existing pane."""
        raise ValueError(f"Unsupported backend: {self._plot._backend}")

    def redraw(self) -> None:
        """Draw the chart again with the same data, used when the data of an overlay has changed."""
        raise ValueError(
            "Overlay widgets require the base plot to be rendered via a HoloViews pipe."
        )


class PanelCanvas(BaseCanvas):
    """For plots that are already Panel components, e.g. GridStack, so no pane is needed."""

    def get_figure(self) -> Figure:
        raise ValueError("Panel backend does not support figure property")

    def create_pane(self, df: nw.DataFrame[Any] | None) -> None:
        return None


class FigureCanvas(BaseCanvas):
    """Shared by the bokeh, plotly, matplotlib and altair backends.

    The plot's chart is either:
    - a figure created by the user, e.g. plt.plotly(fig): shown as it is, can't be updated
    - a chart created by hvplot, e.g. plt.line(df): can be updated with new data
    """

    PaneClass: ClassVar[type[Pane]]

    def __init__(self, plot: BasePlot):
        super().__init__(plot)
        self._pipe: Pipe | None = None  # sends new data to hvplot's charts

    def get_figure(self) -> Figure:
        chart = self._plot._plot
        if self._plot._is_hvplot(chart):
            import hvplot

            # convert holoviews Overlay to the underlying plotting library's figure
            return hvplot.render(chart, backend=self._plot._backend)
        return cast("Figure", chart)

    def create_pane(self, df: nw.DataFrame[Any] | None) -> Pane:
        plot = self._plot
        if not plot._is_hvplot(plot._plot):
            return self.PaneClass(plot._plot, **plot._pane_kwargs)

        from holoviews import DynamicMap
        from holoviews.streams import Pipe

        self._pipe = Pipe(data=df)
        dmap = DynamicMap(
            lambda data: plot._build_plot(df=data),
            streams=[self._pipe],
        )
        return pn.pane.HoloViews(
            dmap, linked_axes=plot._control.get("linked_axes", True)
        )

    def update(self, df: nw.DataFrame[Any]) -> None:
        if self._pipe is None:
            return super().update(df)
        self._pipe.send(df)

    def redraw(self) -> None:
        if self._pipe is None:
            return super().redraw()
        self._pipe.send(self._pipe.data)


class BokehCanvas(FigureCanvas):
    PaneClass = pn.pane.Bokeh


class MatplotlibCanvas(FigureCanvas):
    PaneClass = pn.pane.Matplotlib


class AltairCanvas(FigureCanvas):
    PaneClass = pn.pane.Vega


class PlotlyCanvas(FigureCanvas):
    PaneClass = pn.pane.Plotly

    def get_figure(self) -> Figure:
        import plotly.graph_objects as go

        fig = super().get_figure()
        # hvplot.render() returns a dict, convert it to a plotly Figure
        return go.Figure(fig) if isinstance(fig, dict) else fig


class HoloviewsCanvas(BaseCanvas):
    """For holoviews objects created by the user, shown as they are."""

    def get_figure(self) -> Figure:
        return cast("Figure", self._plot._plot)

    def create_pane(self, df: nw.DataFrame[Any] | None) -> Pane:
        return pn.pane.HoloViews(self._plot._plot, **self._plot._pane_kwargs)


class SvelteCanvas(BaseCanvas):
    """For charts that are anywidgets built with svelte."""

    def __init__(self, plot: BasePlot):
        super().__init__(plot)
        self.anywidget: AnyWidget | None = None

    def create_pane(self, df: nw.DataFrame[Any] | None) -> Pane:
        plot = self._plot
        self.anywidget = widget = cast(
            "AnyWidget", plot._plot_func(df, plot._style, plot._control)
        )
        if plot._is_using_marimo_svelte_combo():
            from pfund_plot.utils.marimo import connect_anywidget_to_marimo

            connect_anywidget_to_marimo(widget)
        return pn.pane.IPyWidget(widget)

    def update(self, df: nw.DataFrame[Any]) -> None:
        assert self.anywidget is not None, "anywidget is not set"
        self.anywidget.update_data(df)


CANVASES: dict[PlottingBackend, type[BaseCanvas]] = {
    PlottingBackend.panel: PanelCanvas,
    PlottingBackend.holoviews: HoloviewsCanvas,
    PlottingBackend.bokeh: BokehCanvas,
    PlottingBackend.svelte: SvelteCanvas,
    PlottingBackend.plotly: PlotlyCanvas,
    PlottingBackend.altair: AltairCanvas,
    PlottingBackend.matplotlib: MatplotlibCanvas,
}
