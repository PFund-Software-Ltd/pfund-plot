from __future__ import annotations

from typing import ClassVar

from pfund_plot.enums import PlottingBackend
from pfund_plot.plots.figure import FigurePlot


class Plotly(FigurePlot):
    """Wraps a Plotly Figure, shown using pn.pane.Plotly."""

    SUPPORTED_BACKENDS: ClassVar[list[PlottingBackend]] = [PlottingBackend.plotly]
