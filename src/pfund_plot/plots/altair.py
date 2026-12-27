from __future__ import annotations

from typing import ClassVar

from pfund_plot.enums import PlottingBackend
from pfund_plot.plots.figure import FigurePlot


class Altair(FigurePlot):
    """Wraps an Altair Chart, shown using pn.pane.Vega."""

    SUPPORTED_BACKENDS: ClassVar[list[PlottingBackend]] = [PlottingBackend.altair]
