from __future__ import annotations

from typing import ClassVar

from pfund_plot.enums import PlottingBackend
from pfund_plot.plots.figure import FigurePlot


class Holoviews(FigurePlot):
    """Wraps a Holoviews Dimensioned object, shown using pn.pane.HoloViews."""

    SUPPORTED_BACKENDS: ClassVar[list[PlottingBackend]] = [PlottingBackend.holoviews]
