from __future__ import annotations

from typing import ClassVar

from pfund_plot.enums import PlottingBackend
from pfund_plot.plots.figure import FigurePlot


class Bokeh(FigurePlot):
    """Wraps a Bokeh Model, shown using pn.pane.Bokeh."""

    SUPPORTED_BACKENDS: ClassVar[list[PlottingBackend]] = [PlottingBackend.bokeh]
