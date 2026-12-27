from __future__ import annotations

from typing import ClassVar

from pfund_plot.enums import PlottingBackend
from pfund_plot.plots.figure import FigurePlot


class Matplotlib(FigurePlot):
    """Wraps a Matplotlib Figure, shown using pn.pane.Matplotlib."""

    SUPPORTED_BACKENDS: ClassVar[list[PlottingBackend]] = [PlottingBackend.matplotlib]
